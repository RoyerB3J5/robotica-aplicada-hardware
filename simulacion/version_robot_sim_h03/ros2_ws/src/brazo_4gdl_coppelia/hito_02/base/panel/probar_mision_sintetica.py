#!/usr/bin/env python3
"""Prueba aislada del panel de misión; requiere PyQt5 y ROS 2, sin simulador."""
import os
import tempfile
import time
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['RA_MISION_H03'] = '1'

import rclpy
from PyQt5 import QtWidgets
from std_msgs.msg import String
from panel import Panel, Ros


class Capture:
    def __init__(self):
        self.messages = []

    def publish(self, message):
        self.messages.append(message)


def main():
    rclpy.init()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    ros = Ros()
    ros.mode_pub = Capture()
    ros.mission_pub = Capture()
    ros.cmd = Capture()
    # La prueba controla explícitamente las entradas y no necesita descubrimiento DDS.
    spin_once = rclpy.spin_once
    rclpy.spin_once = lambda *args, **kwargs: None
    try:
        with tempfile.TemporaryDirectory() as directory:
            panel = Panel(ros, str(Path(directory) / 'registro.csv'))
            try:
                assert 'sin datos' in panel.mode_status.text()
                assert 'sin datos' in panel.mission_status.text()
                ros.on_mode(String(data='MANUAL,ninguna'))
                ros.on_mission(String(data='INACTIVO,espera,ninguna'))
                panel.update_cycle()
                assert 'MANUAL' in panel.mode_status.text() and 'reciente' in panel.mode_status.text()
                assert 'INACTIVO' in panel.mission_status.text() and 'reciente' in panel.mission_status.text()
                assert ros.manual_allowed()
                ros.times['mission'] = time.monotonic() - 2
                panel.update_cycle()
                assert 'obsoleto' in panel.mission_status.text()
                assert not ros.manual_allowed() and not panel.buttons['avance'].isEnabled()
                panel.start_move('avance')
                assert panel.active is None
                ros.on_mission(String(data='INACTIVO,espera,ninguna'))
                ros.on_mode(String(data='AUTO,ninguna'))
                panel.update_cycle()
                assert not ros.manual_allowed() and not panel.buttons['avance'].isEnabled()
                ros.times['mode'] = time.monotonic() - 2
                panel.update_cycle()
                assert 'obsoleto' in panel.mode_status.text()
                panel.select_mode('MANUAL')
                panel.select_mode('AUTO')
                panel.start_mission()
                panel.stop_all()
                assert [m.data for m in ros.mode_pub.messages] == ['MANUAL', 'AUTO', 'PARAR']
                assert [m.data for m in ros.mission_pub.messages] == ['INICIAR', 'PARAR']
                panel.reset_mission()
                assert ros.mission_pub.messages[-1].data == 'REINICIO'
                assert 'reiniciar la escena' in panel.info.text()
                assert ros.cmd.messages and ros.cmd.messages[-1].linear.x == 0
                print('OK: estados, frescura, bloqueo, órdenes y parada doble')
            finally:
                panel.close()
    finally:
        rclpy.spin_once = spin_once
        ros.destroy_node()
        rclpy.shutdown()
        app.quit()


if __name__ == '__main__':
    main()
