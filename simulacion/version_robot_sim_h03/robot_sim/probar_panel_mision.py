#!/usr/bin/env python3
"""Ciclo pedido desde el panel real, frente a mux y coordinador de robot_sim."""
import os,sys,time
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM='offscreen',RA_MISION_H03='1',RA_PINZA_H03='1')
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel'))
import rclpy
from PyQt5 import QtWidgets
from panel import Panel,Ros
rclpy.init(); app=QtWidgets.QApplication([]); ros=Ros(); panel=Panel(ros,os.environ['RA_TEST_SALIDA']+'panel.csv'); panel.timer.stop()
last=None
def pump():
    global last
    panel.update_cycle(); app.processEvents(); time.sleep(.025)
    if ros.mission and ros.mission!=last:
        last=ros.mission; print('FASE',','.join(last),flush=True)
def wait(pred,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        pump()
        if pred(): return True
    return False
try:
    assert wait(lambda:ros.fresh() and ros.state_fresh('mission'),25), 'sin telemetria'
    for _ in range(20):
        panel.select_mode('AUTO')
        if wait(lambda:ros.mode and ros.mode[0]=='AUTO',.5): break
    assert ros.mode and ros.mode[0]=='AUTO', f'modo rechazado: {ros.mode}'
    panel.start_mission()
    assert wait(lambda:ros.mission and ros.mission[0] in ('PREPARACION','FALLO'),10), f'inicio rechazado: {ros.mission}'
    assert wait(lambda:ros.mission and ros.mission[0] in ('FINALIZADO','FALLO','DETENIDO'),190), f'timeout: {ros.mission}'
    assert ros.mission[:2]==('FINALIZADO','entregado'),f'fallo: {ros.mission}'
    print('OK: ciclo solicitado desde panel real con entrega informada')
finally:
    panel.close(); ros.destroy_node(); rclpy.shutdown(); app.quit()
