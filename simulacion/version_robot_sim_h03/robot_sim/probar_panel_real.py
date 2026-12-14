#!/usr/bin/env python3
"""Panel real con planta y coordinador reales; Qt se muestra fuera de pantalla."""
import os, sys, time
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM='offscreen', RA_MISION_H03='1', RA_PINZA_H03='1')
here=Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel'))
import rclpy
from PyQt5 import QtWidgets
from panel import Panel, Ros
rclpy.init(); app=QtWidgets.QApplication([]); ros=Ros(); panel=Panel(ros,os.environ['RA_TEST_SALIDA']+'panel.csv'); panel.timer.stop()
def pump(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        panel.update_cycle(); app.processEvents(); time.sleep(.025)
def wait(predicate,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        pump(.08)
        if predicate(): return True
    return False
try:
    assert wait(lambda:ros.fresh() and ros.state_fresh('mission'),20), 'panel sin telemetria o mision'
    for _ in range(8):
        panel.select_mode('MANUAL'); pump(.5)
        if ros.manual_allowed(): break
    assert ros.manual_allowed(), f'modo manual rechazado: {ros.mode}'
    pump(.5)
    assert ros.stopped() and ros.arm_settled(), 'banco no estable'
    for i in range(4):
        target=round(ros.arm[i][0]+0.1,2); panel.qspins[i].setValue(target); panel.request_joint(i)
        assert wait(lambda:abs(ros.arm[i][0]-target)<0.02,5), f'panel q{i+1} sin respuesta: {panel.info.text()}'
        pump(.3)
    panel.request_gripper('abrir')
    assert wait(lambda:ros.gripper and ros.gripper[0]=='abierta',5), 'panel sin apertura'
    pump(.3); panel.request_gripper('cerrar')
    assert wait(lambda:ros.gripper and ros.gripper[0]=='cerrada',5), 'panel sin cierre'
    pump(.3); x=ros.odom.pose.pose.position.x; panel.start_move('avance')
    assert wait(lambda:ros.odom.pose.pose.position.x-x>0.01,5), 'panel sin avance'
    panel.stop_all(); assert wait(lambda:ros.mode and ros.mode[0]=='DETENIDO',5), 'panel no paro'
    print('OK: panel real, MANUAL, cuatro juntas, pinza libre, avance y PARAR; toma no ensayada')
finally:
    panel.close(); ros.destroy_node(); rclpy.shutdown(); app.quit()
