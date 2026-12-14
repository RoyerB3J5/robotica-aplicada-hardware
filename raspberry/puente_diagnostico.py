"""Puente ROS 2 de diagnóstico USB para el firmware 0.2.0."""

import binascii
import json
import secrets
import struct
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
import serial
from std_msgs.msg import String


VERSION = 1
HELLO, READY, STATUS, BASE, ARM = range(1, 6)
CABECERA = struct.Struct("<BBIIB")
CARGAS = {
    READY: struct.Struct("<BBBI"),
    STATUS: struct.Struct("<IBHH"),
    BASE: struct.Struct("<IBiiiih"),
    ARM: struct.Struct("<IBHHHH"),
}
MAX_CODIFICADA = 38
LATIDO = 0.25
VIGENCIA = 1.5
RUEDAS = ("DI", "TI", "DD", "TD")


def codificar(tipo, sesion, secuencia, carga=b""):
    cruda = CABECERA.pack(VERSION, tipo, sesion, secuencia, len(carga)) + carga
    cruda += struct.pack("<H", binascii.crc_hqx(cruda, 0xFFFF))
    salida = bytearray()
    for bloque in cruda.split(b"\0"):
        salida.append(len(bloque) + 1)
        salida.extend(bloque)
    return salida + b"\0"


def decodificar(datos):
    cruda = bytearray()
    pos = 0
    while pos < len(datos):
        codigo = datos[pos]
        final = pos + codigo
        if codigo in (0, 255) or final > len(datos):
            return None
        cruda.extend(datos[pos + 1:final])
        if final < len(datos):
            cruda.append(0)
        pos = final
    if len(cruda) < CABECERA.size + 2:
        return None
    version, tipo, sesion, secuencia, longitud = CABECERA.unpack_from(cruda)
    carga = CARGAS.get(tipo)
    if (version != VERSION or carga is None or longitud != carga.size
            or len(cruda) != CABECERA.size + longitud + 2
            or struct.unpack_from("<H", cruda, len(cruda) - 2)[0]
            != binascii.crc_hqx(cruda[:-2], 0xFFFF)):
        return None
    return tipo, sesion, secuencia, carga.unpack_from(cruda, CABECERA.size)


def mascara_canales(texto, nombres):
    canales = [canal.strip() for canal in texto.split(",")] if texto else []
    if len(canales) != len(set(canales)) or any(canal not in nombres for canal in canales):
        raise ValueError(f"Canales inválidos: {texto!r}. Admitidos: {', '.join(nombres)}")
    return sum(1 << nombres.index(canal) for canal in canales)


class Puente(Node):
    def __init__(self):
        super().__init__("esp32_diagnostico")
        self.puerto = self.declare_parameter("puerto", "").value
        if not self.puerto:
            raise ValueError("Indica el puerto del ESP32 con -p puerto:=/dev/...")
        ruedas = mascara_canales(self.declare_parameter("encoders", "").value, RUEDAS)
        pots = mascara_canales(self.declare_parameter("potenciometros", "").value,
                               ("q1", "q2", "q3", "q4"))
        extras = (int(self.declare_parameter("bat", False).value)
                  | (int(self.declare_parameter("pe", False).value) << 1)
                  | (int(self.declare_parameter("imu", False).value) << 2))
        self.perfil = bytes((ruedas, pots, extras))
        self.estado = self.create_publisher(String, "/esp32_diag/estado", 10)
        self.base = self.create_publisher(String, "/esp32_diag/base", 10)
        self.brazo = self.create_publisher(String, "/esp32_diag/brazo", 10)
        self.serie = None
        self.reintento = 0.0
        self.sesion = 0
        self.n_hello = self.n_ready = self.n_rx = 0
        self.entrada = bytearray()
        self.descartar = False
        self.enlace = "buscando"
        self.version = None
        self.reloj = Clock(clock_type=ClockType.STEADY_TIME)
        self.create_timer(0.02, self.ciclo, clock=self.reloj)

    @staticmethod
    def publicar(publicador, **datos):
        publicador.publish(String(data=json.dumps(datos)))

    def publicar_estado(self, **datos):
        self.publicar(self.estado, enlace=self.enlace, firmware=self.version,
                      movimiento_habilitado=False, automatico_habilitado=False, **datos)

    def cerrar(self):
        if self.serie is not None:
            self.serie.close()
            self.serie = None

    def perder(self, motivo):
        self.cerrar()
        self.reintento = time.monotonic() + 0.5
        if self.enlace != "perdido":
            self.get_logger().warning(f"Enlace perdido: {motivo}")
        self.enlace = "perdido"
        self.version = None
        self.publicar_estado(motivo=motivo, bat_adc=None, pe_adc=None)
        self.publicar(self.base, muestras_disponibles=False,
                      cuentas={rueda: None for rueda in RUEDAS}, gyro_z_raw=None)
        self.publicar(self.brazo, muestras_disponibles=False, pot_adc=[None] * 4)

    def ciclo(self):
        ahora = time.monotonic()
        try:
            if self.serie is None:
                if ahora < self.reintento:
                    return
                self.serie = serial.Serial(self.puerto, 115200, timeout=0,
                                           write_timeout=0.05, exclusive=True)
                self.serie.reset_input_buffer()
                self.sesion = secrets.randbelow(2**32 - 1) + 1
                self.n_hello = self.n_ready = self.n_rx = 0
                self.entrada.clear()
                self.descartar = False
                self.proximo_hello = ahora
                self.plazo = ahora + 4.0
                self.enlace = "identificando"
                self.publicar_estado()

            if ahora >= self.plazo or self.n_hello == 0xFFFFFFFF:
                self.perder("sin_respuesta")
                return
            for byte in self.serie.read(512):
                if byte == 0:
                    if not self.descartar:
                        self.procesar(decodificar(self.entrada), ahora)
                    self.entrada.clear()
                    self.descartar = False
                elif not self.descartar:
                    if len(self.entrada) == MAX_CODIFICADA:
                        self.descartar = True
                    else:
                        self.entrada.append(byte)

            if ahora >= self.proximo_hello:
                self.n_hello += 1
                datos = codificar(HELLO, self.sesion, self.n_hello, self.perfil)
                if self.serie.write(datos) != len(datos):
                    raise serial.SerialException("escritura incompleta")
                self.proximo_hello = ahora + LATIDO
        except OSError:
            self.perder("error_puerto")

    def procesar(self, trama, ahora):
        if trama is None:
            return
        tipo, sesion, secuencia, carga = trama
        if sesion != self.sesion or secuencia <= self.n_rx:
            return
        if tipo == READY:
            mayor, menor, parche, eco = carga
            if not self.n_ready < eco <= self.n_hello:
                return
            self.n_rx, self.n_ready = secuencia, eco
            self.plazo = ahora + VIGENCIA
            self.version = f"{mayor}.{menor}.{parche}"
            if self.enlace != "conectado":
                self.enlace = "conectado"
                self.get_logger().info(f"ESP32 conectado, firmware {self.version}")
                self.publicar_estado()
            return
        if self.enlace != "conectado":
            return
        self.n_rx = secuencia
        tiempo, mascara, *valores = carga
        if tipo == STATUS:
            self.publicar_estado(t_esp_ms=tiempo, bat_adc=valores[0] if mascara & 1 else None,
                                 pe_adc=valores[1] if mascara & 2 else None)
        elif tipo == BASE:
            cuentas = {rueda: valores[i] if mascara & (1 << i) else None
                       for i, rueda in enumerate(RUEDAS)}
            self.publicar(self.base, t_esp_ms=tiempo, cuentas=cuentas,
                          gyro_z_raw=valores[4] if mascara & 16 else None)
        elif tipo == ARM:
            self.publicar(self.brazo, t_esp_ms=tiempo,
                          pot_adc=[v if mascara & (1 << i) else None for i, v in enumerate(valores)])


def main():
    rclpy.init()
    nodo = None
    try:
        nodo = Puente()
        rclpy.spin(nodo)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if nodo is not None:
            nodo.cerrar()
            nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
