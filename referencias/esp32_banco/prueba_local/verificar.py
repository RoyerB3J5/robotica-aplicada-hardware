"""Prueba aislada del sketch y del nodo Humble. Usa un bag histórico para /scan."""

from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import pty
import signal
import subprocess
import sys
import tempfile
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
import serial
from std_msgs.msg import String

BANCO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BANCO))

from puente import leer_trama, trama


@contextmanager
def proceso(args, **kwargs):
    hijo = subprocess.Popen(args, **kwargs)
    try:
        yield hijo
    finally:
        if hijo.poll() is None:
            hijo.terminate()
            try:
                hijo.wait(2)
            except subprocess.TimeoutExpired:
                hijo.kill()
                hijo.wait()


@contextmanager
def placa_virtual(binario):
    maestro, esclavo = pty.openpty()
    try:
        with proceso([binario, str(maestro)], pass_fds=(maestro,)) as placa:
            # Solo el emulador conserva el extremo maestro.
            os.close(maestro)
            maestro = None
            yield placa, os.ttyname(esclavo)
    finally:
        os.close(esclavo)
        if maestro is not None:
            os.close(maestro)


def probar_firmware(binario):
    with placa_virtual(binario) as (_, puerto), serial.Serial(
        puerto, 115200, timeout=0.35
    ) as enlace:
        sesion = "1234567890abcdef"

        def consultar(tipo, secuencia, dato="-"):
            enlace.write(trama(tipo, sesion, secuencia, dato))
            respuesta = enlace.readline()
            return leer_trama(respuesta.rstrip(b"\n")) if respuesta else None

        assert consultar("HELLO", 0) == ["READY", sesion, "0", "EMU-ESP32"]
        assert consultar("SET", 1, 42) is None  # HELLO solo no habilita consignas.
        assert consultar("PING", 1) == ["PONG", sesion, "1", "0"]

        corrupta = trama("SET", sesion, 2, 42).replace(b",42,", b",43,")
        enlace.write(corrupta)
        assert enlace.readline() == b""
        assert consultar("SET", 2, -100) == ["ACK", sesion, "2", "-100"]
        assert consultar("SET", 2, -100) is None
        assert consultar("PING", 3) == ["PONG", sesion, "3", "2"]

        time.sleep(1.05)
        assert consultar("PING", 4) == ["PONG", sesion, "4", "0"]
        assert consultar("SET", 5, 100) == ["ACK", sesion, "5", "100"]
        time.sleep(1.55)
        assert consultar("PING", 6) is None
        assert consultar("HELLO", 0) == ["READY", sesion, "0", "EMU-ESP32"]
        assert consultar("PING", 1) == ["PONG", sesion, "1", "0"]
    print("Sketch: CRC, duplicado, ACK, TTL de consigna y watchdog de latido OK", flush=True)


def probar_ros(binario, carpeta):
    rclpy.init()
    nodo = rclpy.create_node("verificar_esp32_banco")
    eventos = []
    estampas = set()

    def recibir(mensaje):
        datos = json.loads(mensaje.data)
        assert datos["automatico_habilitado"] is False
        assert datos["movimiento_habilitado"] is False
        assert datos["sensores"] == "no_disponibles"
        if "evento" in datos:
            print(json.dumps(datos, ensure_ascii=False), flush=True)
        eventos.append(datos)

    def guardar_scan(mensaje):
        sello = mensaje.header.stamp
        estampas.add((sello.sec, sello.nanosec))

    estado_sub = nodo.create_subscription(String, "/esp32_banco/estado", recibir, 50)
    scan_sub = nodo.create_subscription(LaserScan, "/scan", guardar_scan, qos_profile_sensor_data)
    consigna = nodo.create_publisher(String, "/esp32_banco/consigna", 1)

    def esperar(predicado, desde=0, segundos=8):
        limite = time.monotonic() + segundos
        while time.monotonic() < limite:
            rclpy.spin_once(nodo, timeout_sec=0.05)
            for estado in eventos[desde:]:
                if predicado(estado):
                    return estado
        raise AssertionError(f"No llegó el estado esperado. Últimos: {eventos[-3:]}")

    def enviar(sesion, valor):
        consigna.publish(String(data=json.dumps({"sesion": sesion, "valor": valor})))

    def es_evento(tipo):
        return lambda e: e.get("evento") == tipo

    puerto = carpeta / "esp32-virtual"
    bag = BANCO.parent / "estacion" / "esquina_vista_parcial"
    try:
        with ExitStack() as recursos:
            placa, terminal = recursos.enter_context(placa_virtual(binario))
            puerto.symlink_to(terminal)
            recursos.enter_context(proceso([
                sys.executable, BANCO / "puente.py", "--ros-args", "-p", f"puerto:={puerto}",
                "--log-level", "warn",
            ]))
            recursos.enter_context(proceso(["ros2", "bag", "play", bag, "--topics", "/scan"]))
            conectado = esperar(es_evento("enlace_confirmado"))
            esperar(lambda _: consigna.get_subscription_count() > 0 and len(estampas) >= 3)
            enviar(conectado["sesion"], 42)
            ack = esperar(es_evento("ack"))
            secuencia = ack["consigna_confirmada"]["secuencia"]
            assert ack["consigna_confirmada"]["valor"] == 42
            esperar(lambda e: e["secuencia_activa"] == secuencia)
            inicio = len(eventos)
            esperar(lambda e: e["enlace"] == "conectado" and e["secuencia_activa"] == 0, inicio)

            inicio = len(eventos)
            placa.send_signal(signal.SIGSTOP)
            try:
                esperar(lambda e: e.get("evento") == "enlace_perdido" and e["motivo"] == "sin_latido", inicio)
            finally:
                placa.send_signal(signal.SIGCONT)
            reanudado = esperar(es_evento("enlace_confirmado"), inicio)
            assert reanudado["sesion"] != conectado["sesion"]
            assert reanudado["secuencia_activa"] == 0 and reanudado["consigna_confirmada"] is None

            # Cortar el PTY con una consigna vigente y crear un dispositivo nuevo.
            inicio = len(eventos)
            enviar(reanudado["sesion"], 17)
            vigente = esperar(es_evento("ack"), inicio)
            assert vigente["consigna_confirmada"]["valor"] == 17
            inicio = len(eventos)
            antes_del_corte = len(estampas)
            placa.terminate()
            placa.wait(2)
            puerto.unlink()
            perdido = esperar(es_evento("enlace_perdido"), inicio)
            assert perdido["motivo"] == "error_puerto"
            assert perdido["consigna_confirmada"] is None
            _, terminal = recursos.enter_context(placa_virtual(binario))
            puerto.symlink_to(terminal)
            reconectado = esperar(es_evento("enlace_confirmado"), inicio)
            assert reconectado["sesion"] != reanudado["sesion"]
            assert reconectado["secuencia_activa"] == 0 and reconectado["consigna_confirmada"] is None

            inicio = len(eventos)
            enviar(reanudado["sesion"], 17)
            esperar(es_evento("consigna_rechazada_sesion_o_enlace"), inicio)
            esperar(lambda e: e["secuencia_activa"] == 0 and len(estampas) > antes_del_corte, inicio)
            assert not any(e.get("evento") == "ack" for e in eventos[inicio:])
            inicio = len(eventos)
            enviar(reconectado["sesion"], -42)
            ack = esperar(es_evento("ack"), inicio)
            assert ack["consigna_confirmada"]["valor"] == -42
            secuencia = ack["consigna_confirmada"]["secuencia"]
            esperar(lambda e: e["secuencia_activa"] == secuencia, inicio)
            inicio = len(eventos)
            esperar(lambda e: e["enlace"] == "conectado" and e["secuencia_activa"] == 0, inicio)
            print(f"ROS: prueba OK con {len(estampas)} sellos /scan distintos del bag histórico", flush=True)
    finally:
        nodo.destroy_subscription(scan_sub)
        nodo.destroy_subscription(estado_sub)
        nodo.destroy_node()
        rclpy.shutdown()


def main():
    with tempfile.TemporaryDirectory(prefix="esp32-banco-") as ruta:
        carpeta = Path(ruta)
        binario = carpeta / "esp32_virtual"
        shim = Path(__file__).resolve().parent
        sketch = BANCO / "firmware" / "esp32_banco" / "esp32_banco.ino"
        subprocess.run([
            "g++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-I", shim,
            "-x", "c++", sketch, shim / "serial_virtual.cpp", "-o", binario,
        ], check=True)
        probar_firmware(binario)
        probar_ros(binario, carpeta)


if __name__ == "__main__":
    if os.environ.get("ROS_LOCALHOST_ONLY") != "1" or not os.environ.get("ROS_DOMAIN_ID"):
        raise SystemExit("Para aislar la prueba configura ROS_LOCALHOST_ONLY=1 y un ROS_DOMAIN_ID libre.")
    main()
