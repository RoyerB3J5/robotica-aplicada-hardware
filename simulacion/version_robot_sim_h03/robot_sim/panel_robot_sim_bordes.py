#!/usr/bin/env python3
"""Panel de la prueba visual de bordes, con cierre explícito de Qt y ROS."""
import os
import signal
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel'))

import rclpy
from PyQt5 import QtWidgets
from panel_paso5 import PanelPaso5, RosPaso5


def main():
    rclpy.init()
    app = QtWidgets.QApplication(sys.argv)
    ros = RosPaso5()
    send = ros.send

    def send_if_active(*args, **kwargs):
        # closeEvent y la pérdida de foco pueden ocurrir después de un cierre
        # externo de ROS; no publicar con un contexto ya invalidado.
        if rclpy.ok():
            try:
                return send(*args, **kwargs)
            except Exception:
                if rclpy.ok():
                    raise

    ros.send = send_if_active
    panel = PanelPaso5(ros, str(Path(os.environ['RA_ROBOT_SIM_SALIDA'])/'panel.csv'),
                       os.environ.get('RA_PANEL_POSES_FILE', str(here/'poses_panel_sim.json')))

    def request_close(_signum, _frame):
        # La señal pide salir del bucle gráfico; el cleanup del lanzador detiene
        # la planta y el resto de nodos. No se considera una parada de hardware.
        app.quit()

    signal.signal(signal.SIGINT, request_close)
    signal.signal(signal.SIGTERM, request_close)
    panel.show()
    try:
        return app.exec_()
    finally:
        if panel.isVisible():
            panel.close()
        ros.send()
        ros.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
