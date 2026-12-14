"""Panel de diagnóstico para el banco de hardware."""

import json
import math
import os
from pathlib import Path
import sys
import time

from PyQt5 import QtCore, QtGui, QtWidgets
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from requisitos_prueba import pendientes


PLAZO_SCAN = 1.0
PLAZO_ESP32 = 1.5
ESTADOS_ESP32 = {
    "buscando": "Buscando puerto",
    "identificando": "Identificando",
    "conectado": "Conectado",
    "perdido": "Enlace perdido",
}


class Diagnostico(Node):
    def __init__(self):
        super().__init__("panel_hardware")
        self.protocolo = os.environ.get("RA_PANEL_PROTOCOLO", "RA1")
        if self.protocolo not in ("RA1", "DIAG"):
            raise ValueError("RA_PANEL_PROTOCOLO debe ser RA1 o DIAG")
        self.scan = None
        self.t_scan = None
        self.esp32 = None
        self.t_esp32 = None
        self.base = self.brazo = None
        self.t_base = self.t_brazo = None
        self.create_subscription(LaserScan, "/scan", self.recibir_scan, qos_profile_sensor_data)
        tema = "/esp32_diag/estado" if self.protocolo == "DIAG" else "/esp32_banco/estado"
        self.create_subscription(String, tema, self.recibir_esp32, 10)
        if self.protocolo == "DIAG":
            self.create_subscription(String, "/esp32_diag/base", self.recibir_base, 10)
            self.create_subscription(String, "/esp32_diag/brazo", self.recibir_brazo, 10)

    def recibir_base(self, mensaje):
        try:
            datos = json.loads(mensaje.data)
        except (ValueError, TypeError):
            return
        if isinstance(datos, dict) and isinstance(datos.get("cuentas"), dict):
            self.base, self.t_base = datos, time.monotonic()

    def recibir_brazo(self, mensaje):
        try:
            datos = json.loads(mensaje.data)
        except (ValueError, TypeError):
            return
        if (isinstance(datos, dict) and isinstance(datos.get("pot_adc"), list)
                and len(datos["pot_adc"]) == 4):
            self.brazo, self.t_brazo = datos, time.monotonic()

    def recibir_scan(self, mensaje):
        puntos = []
        distancias = []
        if math.isfinite(mensaje.angle_min) and math.isfinite(mensaje.angle_increment):
            for i, distancia in enumerate(mensaje.ranges):
                if not math.isfinite(distancia) or not mensaje.range_min <= distancia <= mensaje.range_max:
                    continue
                angulo = mensaje.angle_min + i * mensaje.angle_increment
                puntos.append((distancia * math.cos(angulo), distancia * math.sin(angulo)))
                distancias.append(distancia)
        self.scan = (mensaje.header.frame_id, puntos, min(distancias, default=None))
        self.t_scan = time.monotonic()

    def recibir_esp32(self, mensaje):
        try:
            estado = json.loads(mensaje.data)
        except ValueError:
            return
        if (isinstance(estado, dict) and isinstance(estado.get("enlace"), str)
                and estado["enlace"] in ESTADOS_ESP32
                and (self.protocolo == "DIAG" or estado.get("protocolo") == "RA1")):
            anterior = self.esp32.get("enlace") if self.esp32 else None
            if estado["enlace"] != "conectado" or anterior != "conectado":
                self.base = self.brazo = None
                self.t_base = self.t_brazo = None
            self.esp32 = estado
            self.t_esp32 = time.monotonic()


class VistaScan(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.puntos = []
        self.setMinimumSize(360, 360)

    def paintEvent(self, _):
        pintor = QtGui.QPainter(self)
        pintor.fillRect(self.rect(), QtGui.QColor("#101c29"))
        origen = self.rect().center()
        escala = (min(self.width(), self.height()) - 44) / 8
        pintor.setPen(QtGui.QColor("#355065"))
        for radio in (1, 2, 3, 4):
            pintor.drawEllipse(QtCore.QPointF(origen), escala * radio, escala * radio)
        pintor.setPen(QtGui.QColor("#b6cedd"))
        pintor.drawText(12, 22, "4 m · +X arriba · +Y izquierda")
        pintor.setPen(QtGui.QPen(QtGui.QColor("#72e3cb"), 3))
        puntos = [
            QtCore.QPointF(origen.x() - y * escala, origen.y() - x * escala)
            for x, y in self.puntos if math.hypot(x, y) <= 4.0
        ]
        if puntos:
            pintor.drawPoints(QtGui.QPolygonF(puntos))


class PanelHardware(QtWidgets.QWidget):
    def __init__(self, nodo):
        super().__init__()
        self.nodo = nodo
        self.setWindowTitle("Robótica aplicada | Hardware")
        self.resize(600, 650)
        layout = QtWidgets.QVBoxLayout(self)
        titulo = QtWidgets.QLabel("Banco de hardware")
        fuente = titulo.font()
        fuente.setPointSize(17)
        fuente.setBold(True)
        titulo.setFont(fuente)
        layout.addWidget(titulo)
        layout.addWidget(QtWidgets.QLabel("Movimiento y automático deshabilitados"))
        self.estado_esp32 = QtWidgets.QLabel()
        self.estado_scan = QtWidgets.QLabel()
        self.estado_scan.setWordWrap(True)
        self.estado_scan.setTextFormat(QtCore.Qt.PlainText)
        self.estado_esp32.setTextFormat(QtCore.Qt.PlainText)
        layout.addWidget(self.estado_esp32)
        layout.addWidget(self.estado_scan)
        self.vista = VistaScan()
        pestanas = QtWidgets.QTabWidget()
        vista = QtWidgets.QWidget()
        vista_layout = QtWidgets.QVBoxLayout(vista)
        vista_layout.addWidget(self.vista, 1)
        pestanas.addTab(vista, "LiDAR")
        diagnostico = QtWidgets.QWidget()
        diag_layout = QtWidgets.QVBoxLayout(diagnostico)
        self.telemetria = QtWidgets.QLabel()
        self.telemetria.setWordWrap(True)
        self.telemetria.setTextFormat(QtCore.Qt.PlainText)
        diag_layout.addWidget(self.telemetria)
        diag_layout.addStretch()
        pestanas.addTab(diagnostico, "Sensores")
        pruebas = QtWidgets.QWidget()
        pruebas_layout = QtWidgets.QVBoxLayout(pruebas)
        pruebas_layout.addWidget(QtWidgets.QLabel("Prueba individual de sensores"))
        self.selector_prueba = QtWidgets.QComboBox()
        for texto, clave in (("LiDAR D500", "scan"), ("Encoder delantera izquierda", "DI"),
                             ("Encoder trasera izquierda", "TI"), ("Encoder delantera derecha", "DD"),
                             ("Encoder trasera derecha", "TD"), ("IMU giroscopio Z", "imu"),
                             ("Batería ADC", "bat"), ("Parada PE ADC", "pe"),
                             ("Potenciómetro q1 (si existe)", "q1"), ("Potenciómetro q2 (si existe)", "q2"),
                             ("Potenciómetro q3 (si existe)", "q3"), ("Potenciómetro q4 (si existe)", "q4")):
            self.selector_prueba.addItem(texto, clave)
        pruebas_layout.addWidget(self.selector_prueba)
        self.resultado_prueba = QtWidgets.QLabel()
        self.resultado_prueba.setWordWrap(True)
        self.resultado_prueba.setTextFormat(QtCore.Qt.PlainText)
        pruebas_layout.addWidget(self.resultado_prueba)
        self.instruccion_prueba = QtWidgets.QLabel()
        self.instruccion_prueba.setWordWrap(True)
        self.instruccion_prueba.setTextFormat(QtCore.Qt.PlainText)
        pruebas_layout.addWidget(self.instruccion_prueba)
        pruebas_layout.addWidget(QtWidgets.QLabel("Prueba individual de actuadores"))
        self.selector_actuador = QtWidgets.QComboBox()
        self.selector_actuador.addItems(["Rueda DI", "Rueda TI", "Rueda DD", "Rueda TD",
                                         "Servo q1", "Servo q2", "Servo q3", "Servo q4", "Garra"])
        pruebas_layout.addWidget(self.selector_actuador)
        self.boton_actuador = QtWidgets.QPushButton("Probar actuador — no disponible")
        self.boton_actuador.setEnabled(False)
        pruebas_layout.addWidget(self.boton_actuador)
        self.estado_requisitos = QtWidgets.QLabel()
        self.estado_requisitos.setWordWrap(True)
        self.estado_requisitos.setTextFormat(QtCore.Qt.PlainText)
        pruebas_layout.addWidget(self.estado_requisitos)
        recargar = QtWidgets.QPushButton("Actualizar datos pendientes")
        recargar.clicked.connect(self.actualizar_requisitos)
        self.selector_actuador.currentIndexChanged.connect(self.actualizar_requisitos)
        pruebas_layout.addWidget(recargar)
        nota = QtWidgets.QLabel("Pendiente: firmware de actuación, parada, límites y calibración verificados. Este panel no envía órdenes de movimiento.")
        nota.setWordWrap(True)
        pruebas_layout.addWidget(nota)
        pruebas_layout.addStretch()
        desplazamiento = QtWidgets.QScrollArea()
        desplazamiento.setWidgetResizable(True)
        desplazamiento.setWidget(pruebas)
        pestanas.addTab(desplazamiento, "Pruebas individuales")
        mision = QtWidgets.QWidget()
        mision_layout = QtWidgets.QVBoxLayout(mision)
        mision_layout.addWidget(QtWidgets.QLabel("Misión y control manual pendientes de integración física."))
        for nombre in ("Iniciar misión", "Control manual", "Brazo y garra"):
            boton = QtWidgets.QPushButton(nombre)
            boton.setEnabled(False)
            mision_layout.addWidget(boton)
        mision_layout.addStretch()
        pestanas.addTab(mision, "Misión")
        layout.addWidget(pestanas, 1)

        self.reloj = QtCore.QTimer(self)
        self.reloj.timeout.connect(self.actualizar)
        self.reloj.start(100)
        self.actualizar()
        self.actualizar_requisitos()

    def actualizar_requisitos(self, *_):
        archivo = Path(__file__).resolve().parents[2] / "documentacion/configuracion_robot/levantamiento.json"
        try:
            with archivo.open(encoding="utf-8") as f:
                datos = json.load(f)
        except (OSError, ValueError):
            datos = None
        lista = pendientes(self.selector_actuador.currentText(), datos)
        self.estado_requisitos.setText("Pendiente para " + self.selector_actuador.currentText() + ":\n• " + "\n• ".join(lista))

    def actualizar(self):
        nodo = self.nodo
        ahora = time.monotonic()
        if nodo.t_esp32 is None:
            enlace = "Esperando estado"
        elif ahora - nodo.t_esp32 >= PLAZO_ESP32:
            enlace = "Sin estado reciente"
        else:
            enlace = ESTADOS_ESP32[nodo.esp32["enlace"]]
            chip = nodo.esp32.get("chip")
            if isinstance(chip, str) and chip:
                enlace += f" · {chip}"
            firmware = nodo.esp32.get("firmware")
            if nodo.protocolo == "DIAG" and isinstance(firmware, str) and firmware:
                enlace += f" · Firmware {firmware}"
        self.estado_esp32.setText(f"ESP32 · {enlace}")

        def mostrar(valor):
            return str(valor) if isinstance(valor, int) and not isinstance(valor, bool) else "Sin medición"

        enlace_valido = (nodo.t_esp32 is not None and ahora - nodo.t_esp32 < PLAZO_ESP32
                         and nodo.esp32["enlace"] == "conectado")
        if nodo.protocolo == "DIAG" and enlace_valido and nodo.t_base is not None and ahora - nodo.t_base < PLAZO_ESP32:
            cuentas = nodo.base["cuentas"]
            ruedas = " · ".join(f"{r}: {mostrar(cuentas.get(r))}" for r in ("DI", "TI", "DD", "TD"))
            imu = mostrar(nodo.base.get("gyro_z_raw"))
        else:
            ruedas, imu = "Sin medición", "Sin medición"
        if nodo.protocolo == "DIAG" and enlace_valido and nodo.t_brazo is not None and ahora - nodo.t_brazo < PLAZO_ESP32:
            pots = " · ".join(f"q{i+1}: {mostrar(v)}" for i, v in enumerate(nodo.brazo["pot_adc"]))
        else:
            pots = "Sin medición"
        bat = mostrar(nodo.esp32.get("bat_adc")) if enlace_valido and nodo.protocolo == "DIAG" else "Sin medición"
        pe = mostrar(nodo.esp32.get("pe_adc")) if enlace_valido and nodo.protocolo == "DIAG" else "Sin medición"
        self.telemetria.setText(f"Encoders (cuentas brutas): {ruedas}\nGiroscopio Z (bruto): {imu}"
                               f"\nPotenciómetros (ADC bruto): {pots}\nBatería ADC: {bat} · PE ADC: {pe}"
                               "\nOdometría y posición articular: Sin medición"
                               "\nLectura ADC no verifica conexión ni calibración.")

        puntos = []
        if nodo.t_scan is None:
            scan = "Esperando /scan"
        elif ahora - nodo.t_scan >= PLAZO_SCAN:
            scan = "Sin escaneo reciente"
        else:
            marco, puntos, minima = nodo.scan
            scan = f"En vivo · {marco} · {len(puntos)} retornos válidos"
            if minima is not None:
                scan += f" · Distancia mínima {minima:.2f} m"
        self.estado_scan.setText(f"LiDAR D500 · {scan}")
        self.vista.puntos = puntos
        self.vista.update()
        self.actualizar_prueba(ahora, enlace_valido)

    def actualizar_prueba(self, ahora, enlace_valido):
        nodo = self.nodo
        clave = self.selector_prueba.currentData()
        valor = None
        perfil = ""
        if clave == "scan":
            if nodo.t_scan is not None and ahora - nodo.t_scan < PLAZO_SCAN:
                marco, puntos, minima = nodo.scan
                valor = f"{len(puntos)} retornos válidos · marco {marco}"
                if minima is not None:
                    valor += f" · mínimo {minima:.2f} m"
            instruccion = "Comprueba que el escaneo cambia al modificar el entorno. La sola recepción no valida precisión."
        elif clave in ("DI", "TI", "DD", "TD", "imu"):
            if (enlace_valido and nodo.protocolo == "DIAG" and nodo.t_base is not None
                    and ahora - nodo.t_base < PLAZO_ESP32):
                valor = nodo.base.get("gyro_z_raw") if clave == "imu" else nodo.base["cuentas"].get(clave)
            perfil = "-p imu:=true" if clave == "imu" else f"-p encoders:={clave}"
            instruccion = ("Gira la IMU suavemente y observa si cambia el valor bruto." if clave == "imu" else
                           "Con potencia de motores desconectada, gira la rueda a mano y comprueba que el conteo cambie en ambos sentidos.")
        elif clave in ("bat", "pe"):
            if enlace_valido and nodo.protocolo == "DIAG":
                valor = nodo.esp32.get("bat_adc" if clave == "bat" else "pe_adc")
            perfil = f"-p {clave}:=true"
            instruccion = "Comprobar cableado y tensión de entrada antes de seleccionar este canal; el ADC bruto no equivale a voltios ni verifica la parada."
        else:
            if (enlace_valido and nodo.protocolo == "DIAG" and nodo.t_brazo is not None
                    and ahora - nodo.t_brazo < PLAZO_ESP32):
                valor = nodo.brazo["pot_adc"][int(clave[1]) - 1]
            perfil = f"-p potenciometros:={clave}"
            instruccion = "Solo si existe y está conectado: observa el ADC bruto. Una lectura no confirma conexión ni calibración."
        if not isinstance(valor, (str, int)) or isinstance(valor, bool):
            valor = None
        self.resultado_prueba.setText(f"Lectura: {valor if valor is not None else 'Sin medición reciente o canal no seleccionado'}")
        self.instruccion_prueba.setText(instruccion + (f"\nSeleccionar al arrancar el puente: {perfil}" if perfil else ""))


def main():
    rclpy.init()
    nodo = Diagnostico()
    try:
        app = QtWidgets.QApplication(sys.argv)
        panel = PanelHardware(nodo)
        panel.show()
        ros = QtCore.QTimer()

        def recibir_ros():
            if rclpy.ok():
                rclpy.spin_once(nodo, timeout_sec=0)
            else:
                app.quit()

        ros.timeout.connect(recibir_ros)
        ros.start(10)
        return app.exec_()
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    sys.exit(main())
