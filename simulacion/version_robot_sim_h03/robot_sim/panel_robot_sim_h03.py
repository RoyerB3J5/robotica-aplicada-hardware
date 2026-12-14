#!/usr/bin/env python3
"""Abre el panel H03 existente y guarda su CSV en el ensayo seleccionado."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel'))
import rclpy
from PyQt5 import QtWidgets
from panel import Panel,Ros
rclpy.init(); app=QtWidgets.QApplication(sys.argv); ros=Ros()
panel=Panel(ros, str(Path(os.environ['RA_ROBOT_SIM_SALIDA'])/'panel.csv')); panel.show()
try: result=app.exec_()
finally:
    ros.send(); ros.destroy_node()
    if rclpy.ok(): rclpy.shutdown()
sys.exit(result)
