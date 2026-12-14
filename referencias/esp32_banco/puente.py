"""Puente ROS 2 para el protocolo provisional RA1 de banco."""

import binascii
import json
import re
import secrets
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
import serial
from std_msgs.msg import String


MAX_LINEA = 127  # Bytes anteriores a LF.
LATIDO = 0.25
CADUCIDAD = 1.5
REINTENTO = 0.5
MAX_SECUENCIA = 2**31 - 1


def trama(tipo, sesion, secuencia, dato):
    cuerpo = f"RA1,{tipo},{sesion},{secuencia},{dato}".encode("ascii")
    return cuerpo + f",{binascii.crc_hqx(cuerpo, 0xFFFF):04X}\n".encode("ascii")


def leer_trama(linea):
    cuerpo, _, crc = linea.rpartition(b",")
    if crc != f"{binascii.crc_hqx(cuerpo, 0xFFFF):04X}".encode("ascii"):
        return None
    campos = cuerpo.decode("ascii", errors="replace").split(",")
    if len(campos) != 5 or campos[0] != "RA1":
        return None
    return campos[1:]


class PuenteBanco(Node):
    def __init__(self):
        super().__init__("esp32_banco")
        self.puerto = self.declare_parameter("puerto", "").value
        if not self.puerto:
            raise ValueError("Indica el puerto identificado del ESP32 con -p puerto:=/dev/...")
        self.serie = None
        self.proximo_intento = 0.0
        self.linea = bytearray()
        self.descartar_linea = False
        self.sesion = ""
        self.secuencia = 0
        self.chip = None
        self.plazo = 0.0
        self.proximo_envio = 0.0
        self.ping = None
        self.pendiente = None
        self.confirmada = None
        self.activa = None
        self.enlace = "buscando"
        self.motivo = "inicio"
        self.estado = self.create_publisher(String, "/esp32_banco/estado", 10)
        if self.declare_parameter("aceptar_consignas", True).value:
            self.create_subscription(
                String, "/esp32_banco/consigna", self.enviar_consigna, 1
            )
        self.reloj = Clock(clock_type=ClockType.STEADY_TIME)
        self.create_timer(0.05, self.ciclo, clock=self.reloj)
        self.create_timer(0.5, self.publicar, clock=self.reloj)

    def publicar(self, evento=None):
        datos = {
            "enlace": self.enlace,
            "motivo": self.motivo,
            "puerto": self.puerto,
            "protocolo": "RA1",
            "sesion": self.sesion or None,
            "chip": self.chip,
            "automatico_habilitado": False,
            "movimiento_habilitado": False,
            "sensores": "no_disponibles",
            "consigna_confirmada": self.confirmada,
            "secuencia_activa": self.activa,
        }
        if evento:
            datos["evento"] = evento
        mensaje = String(data=json.dumps(datos, ensure_ascii=False))
        self.estado.publish(mensaje)
        if evento:
            self.get_logger().info(mensaje.data)

    def perder(self, motivo):
        self.cerrar()
        self.proximo_intento = time.monotonic() + REINTENTO
        self.sesion = ""
        self.chip = None
        self.pendiente = self.confirmada = self.activa = self.ping = None
        if (self.enlace, self.motivo) != ("perdido", motivo):
            self.enlace, self.motivo = "perdido", motivo
            self.publicar("enlace_perdido")

    def cerrar(self):
        if self.serie is not None:
            self.serie.close()
            self.serie = None

    def escribir(self, tipo, secuencia, dato="-"):
        datos = trama(tipo, self.sesion, secuencia, dato)
        if self.serie.write(datos) != len(datos):
            raise serial.SerialException("escritura_incompleta")

    def nueva_secuencia(self):
        self.secuencia += 1
        return self.secuencia

    def ciclo(self):
        ahora = time.monotonic()
        try:
            if self.serie is None:
                if ahora < self.proximo_intento:
                    return
                self.serie = serial.Serial(
                    self.puerto, 115200, timeout=0, write_timeout=0.05, exclusive=True
                )
                self.serie.reset_input_buffer()
                self.linea.clear()
                self.descartar_linea = False
                self.sesion = secrets.token_hex(8)
                self.secuencia = 0
                self.plazo = ahora + 4.0  # Arranque de la placa tras abrir el puerto.
                self.proximo_envio = ahora
                self.enlace, self.motivo = "identificando", "puerto_abierto"
                self.publicar("puerto_abierto")

            if ahora >= self.plazo or self.secuencia >= MAX_SECUENCIA:
                self.perder("sin_latido" if self.chip else "sin_identificacion")
                return

            if self.pendiente and ahora >= self.pendiente[2]:
                secuencia, valor, _ = self.pendiente
                self.pendiente = None
                self.publicar({"tipo": "sin_ack", "secuencia": secuencia, "valor": valor})

            self.recibir(self.serie.read(512), ahora)
            if ahora >= self.proximo_envio:
                if self.chip is None:
                    self.escribir("HELLO", 0)
                elif self.ping is None:
                    self.ping = self.nueva_secuencia()
                    self.escribir("PING", self.ping)
                self.proximo_envio = ahora + LATIDO
        except (OSError, serial.SerialException):
            self.perder("error_puerto")

    def recibir(self, datos, ahora):
        for byte in datos:
            if byte == 10:
                if not self.descartar_linea:
                    campos = leer_trama(bytes(self.linea))
                    if campos:
                        self.procesar(campos, ahora)
                self.linea.clear()
                self.descartar_linea = False
            elif not self.descartar_linea:
                if len(self.linea) == MAX_LINEA or not 32 <= byte <= 126:
                    self.descartar_linea = True
                else:
                    self.linea.append(byte)

    def procesar(self, campos, ahora):
        tipo, sesion, secuencia, dato = campos
        if sesion != self.sesion:
            return
        if tipo == "READY" and self.chip is None and secuencia == "0":
            if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", dato):
                self.chip = dato
                self.plazo = ahora + CADUCIDAD
                self.proximo_envio = ahora
            return
        if tipo == "PONG" and self.ping is not None and secuencia == str(self.ping):
            if not re.fullmatch(r"0|[1-9][0-9]{0,9}", dato) or int(dato) >= self.ping:
                return
            self.ping = None
            self.plazo = ahora + CADUCIDAD
            anterior = self.activa
            self.activa = int(dato)
            if self.enlace != "conectado":
                self.enlace, self.motivo = "conectado", "latido_confirmado"
                self.publicar("enlace_confirmado")
            elif anterior != self.activa:
                self.publicar("cambio_consigna_activa")
        if tipo == "ACK" and self.pendiente:
            esperada, valor, _ = self.pendiente
            if secuencia == str(esperada) and dato == str(valor):
                self.pendiente = None
                self.confirmada = {"secuencia": esperada, "valor": valor}
                self.publicar("ack")

    def enviar_consigna(self, mensaje):
        try:
            datos = json.loads(mensaje.data)
        except ValueError:
            datos = None
        if not isinstance(datos, dict) or set(datos) != {"sesion", "valor"}:
            self.publicar("formato_consigna_invalido")
            return
        valor = datos["valor"]
        if type(valor) is not int or not -100 <= valor <= 100:
            self.publicar("valor_invalido")
            return
        ahora = time.monotonic()
        if (
            self.enlace != "conectado" or ahora >= self.plazo
            or datos["sesion"] != self.sesion or self.secuencia >= MAX_SECUENCIA
        ):
            self.publicar("consigna_rechazada_sesion_o_enlace")
            return
        if self.pendiente:
            self.publicar("consigna_rechazada_ack_pendiente")
            return
        secuencia = self.nueva_secuencia()
        try:
            self.escribir("SET", secuencia, valor)
            self.pendiente = (secuencia, valor, ahora + CADUCIDAD)
            self.publicar({"tipo": "envio", "secuencia": secuencia, "valor": valor})
        except (OSError, serial.SerialException):
            self.perder("error_puerto")


def main():
    rclpy.init()
    nodo = None
    try:
        nodo = PuenteBanco()
        rclpy.spin(nodo)
    except (ExternalShutdownException, KeyboardInterrupt):
        pass
    finally:
        if nodo is not None:
            nodo.cerrar()
            nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
