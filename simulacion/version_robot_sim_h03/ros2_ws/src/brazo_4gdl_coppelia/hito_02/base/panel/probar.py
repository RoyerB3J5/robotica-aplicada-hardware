#!/usr/bin/env python3
import os, sys, time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5 import QtCore, QtWidgets, QtTest
import rclpy
from std_msgs.msg import String
from sensor_msgs.msg import JointState
sys.path.insert(0, os.path.join(os.environ["COPPELIASIM_DIR"], "programming/zmqRemoteApi/clients/python/src"))
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
from panel import Panel, Ros

def wait_until(predicate, duration=4):
    end=time.monotonic()+duration
    while time.monotonic()<end:
        app.processEvents(); time.sleep(.01)
        if predicate(): return True
    return False

def pause(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end: app.processEvents(); time.sleep(.01)

def check(value, message):
    if not value: raise RuntimeError(message)
    print('OK:',message,flush=True)

rclpy.init(); app=QtWidgets.QApplication([]); ros=Ros(); p=Panel(ros,sys.argv[1]); p.show(); p.activateWindow()
received=[]
ros.create_subscription(JointState,'/ra_sim/joint_states',lambda m:received.extend(m.name),10)
try:
    check(wait_until(ros.fresh,90),'datos frescos de odometría, ruedas y cintura')
    check(wait_until(lambda: 'q1_cintura' in received and 'giro_rueda_del_izq' in received,8),'JointState real de cintura y ruedas')
    check(wait_until(ros.stopped,5),'base inicialmente detenida')
    p.qspin.setValue(.35); p.request_q1()
    check(wait_until(lambda: abs(ros.q1[2]-.35)<.005 and abs(ros.q1[0]-.35)<.05,5),'cintura sigue consigna +0,35 rad')
    print('cintura medida y consigna:',ros.q1,flush=True)
    check(wait_until(lambda: ros.stopped() and ros.arm_settled() and p.pending is None,8),
          'base detenida y brazo estabilizado tras cintura')
    p.qspin.setValue(0); p.request_q1()
    check(wait_until(lambda: abs(ros.q1[2])<.005 and abs(ros.q1[0])<.03,5),'cintura retorna a cero')
    check(wait_until(lambda: abs(ros.q1[1])<.05,3),'cintura estabilizada')
    b=p.buttons['avance']; QtTest.QTest.mousePress(b,QtCore.Qt.LeftButton)
    check(wait_until(lambda: ros.odom.twist.twist.linear.x>.035,4),'avance sostenido')
    check(not p.qbutton.isEnabled(),'cintura deshabilitada durante avance')
    msg=String(); msg.data='0.7'; ros.qpub.publish(msg); pause(.5)
    check(abs(ros.q1[2])<.005,'Coppelia rechaza cintura con base en movimiento')
    QtTest.QTest.mouseRelease(b,QtCore.Qt.LeftButton)
    check(wait_until(ros.stopped,4),'parada al soltar avance')
    b=p.buttons['retroceso']; QtTest.QTest.mousePress(b,QtCore.Qt.LeftButton)
    check(wait_until(lambda: ros.odom.twist.twist.linear.x<-.035,4),'retroceso sostenido')
    QtTest.QTest.mouseRelease(b,QtCore.Qt.LeftButton)
    check(wait_until(ros.stopped,4),'parada al soltar retroceso')
    b=p.buttons['avance']; QtTest.QTest.mousePress(b,QtCore.Qt.LeftButton)
    check(wait_until(lambda: ros.odom.twist.twist.linear.x>.035,4),'avance antes de pérdida de foco')
    QtWidgets.QApplication.sendEvent(p,QtCore.QEvent(QtCore.QEvent.WindowDeactivate))
    check(wait_until(ros.stopped,4),'parada al perder foco')
    b=p.buttons['avance']; QtTest.QTest.mousePress(b,QtCore.Qt.LeftButton)
    check(wait_until(lambda: ros.odom.twist.twist.linear.x>.035,4),'avance antes de desconexión')
    sim=RemoteAPIClient().require('sim'); sim.pauseSimulation()
    check(wait_until(lambda:not ros.fresh(),4),'pérdida de telemetría detectada')
    check(wait_until(lambda:p.active is None,1.),'mando cancelado al perder conexión')
    sim.startSimulation()
    check(wait_until(ros.fresh,8),'telemetría restaurada')
    pause(1.)
    check(ros.stopped() and p.active is None,'no reanuda movimiento tras reconexión')
finally:
    p.close(); ros.destroy_node(); rclpy.shutdown()
