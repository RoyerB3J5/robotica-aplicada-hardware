"""Prueba sin hardware de la presentación de datos y su caducidad."""
import json
import os
import time
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["RA_PANEL_PROTOCOLO"] = "DIAG"
from PyQt5 import QtWidgets
import rclpy
from std_msgs.msg import String
from panel import Diagnostico, PanelHardware, PLAZO_ESP32


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def test_datos_y_caducidad(self):
        nodo = Diagnostico()
        panel = PanelHardware(nodo)
        try:
            def msg(obj):
                return String(data=json.dumps(obj))
            nodo.recibir_esp32(msg({"enlace": "conectado", "firmware": "0.2.0", "bat_adc": None}))
            nodo.recibir_base(msg({"cuentas": {"DI": 15}, "gyro_z_raw": 3}))
            nodo.recibir_brazo(msg({"pot_adc": [None, None, None, None]}))
            panel.actualizar()
            self.assertIn("DI: 15", panel.telemetria.text())
            panel.selector_prueba.setCurrentIndex(panel.selector_prueba.findData("DI"))
            panel.actualizar()
            self.assertIn("Lectura: 15", panel.resultado_prueba.text())
            self.assertIn("-p encoders:=DI", panel.instruccion_prueba.text())
            self.assertFalse(panel.boton_actuador.isEnabled())
            self.assertIn("firmware de actuación", panel.estado_requisitos.text())
            panel.selector_actuador.setCurrentText("Servo q1")
            self.assertIn("PCA9685", panel.estado_requisitos.text())
            self.assertFalse(panel.boton_actuador.isEnabled())
            self.assertIn("Giroscopio Z (bruto): 3", panel.telemetria.text())
            self.assertIn("q1: Sin medición", panel.telemetria.text())
            nodo.t_base = time.monotonic() - PLAZO_ESP32 - 1
            panel.actualizar()
            self.assertNotIn("DI: 15", panel.telemetria.text())
            self.assertIn("Sin medición", panel.resultado_prueba.text())
            nodo.recibir_base(msg({"cuentas": {"DI": 25}, "gyro_z_raw": 4}))
            nodo.recibir_esp32(msg({"enlace": "perdido"}))
            panel.actualizar()
            self.assertNotIn("DI: 25", panel.telemetria.text())
            self.assertIn("Enlace perdido", panel.estado_esp32.text())
            nodo.recibir_esp32(msg({"enlace": "conectado", "firmware": "0.2.0"}))
            panel.actualizar()
            self.assertNotIn("DI: 25", panel.telemetria.text())
        finally:
            panel.close()
            nodo.destroy_node()


if __name__ == "__main__":
    unittest.main()
