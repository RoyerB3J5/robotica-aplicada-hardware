#!/usr/bin/env python3
"""Comprobación ROS/Qt del panel frente al árbitro, sin simulador."""
import os
from pathlib import Path
import sys
import tempfile
import time
os.environ.update(QT_QPA_PLATFORM='offscreen', RA_MISION_H03='1', RA_PINZA_H03='1')
pkg=Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pkg/'hito_02/base/panel'))
sys.path.insert(0, str(pkg/'hito_05'))
import rclpy
from rclpy.node import Node
from PyQt5 import QtWidgets
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from mux import Mux
from panel import Panel, Ros

class Probe(Node):
    def __init__(self):
        super().__init__('ra_verificar_panel_ros')
        self.i=0; self.vel=[]
        self.clock=self.create_publisher(String,'/ra_sim/sim_time',10)
        self.odom=self.create_publisher(Odometry,'/ra_sim/odom',10)
        self.hb=self.create_publisher(String,'/ra_sim/auto/heartbeat',10)
        self.auto=self.create_publisher(Twist,'/ra_sim/auto/cmd_vel',10)
        self.state=self.create_publisher(String,'/ra_sim/mision_estado',10)
        self.create_subscription(Twist,'/ra_sim/autorizado/cmd_vel',lambda m:self.vel.append(m.linear.x),10)
        self.create_timer(.05,self.feed)
    def feed(self):
        self.i+=1; self.clock.publish(String(data=str(self.i*.05)))
        self.odom.publish(Odometry()); self.hb.publish(String(data='vivo'))
        msg=Twist(); msg.linear.x=.04; self.auto.publish(msg)
        self.state.publish(String(data='INACTIVO,espera,ninguna'))

rclpy.init(); app=QtWidgets.QApplication([]); mux=Mux(); probe=Probe(); ros=Ros()
executor=rclpy.executors.SingleThreadedExecutor(); executor.add_node(mux); executor.add_node(probe)
with tempfile.TemporaryDirectory() as d:
    panel=Panel(ros, str(Path(d)/'panel.csv')); panel.timer.stop()
    def pump(sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            executor.spin_once(timeout_sec=.01); panel.update_cycle(); app.processEvents()
    try:
        pump(2); panel.select_mode('AUTO'); pump(1)
        assert ros.mode and ros.mode[0]=='AUTO', ros.mode
        assert not ros.manual_allowed() and any(abs(v-.04)<1e-5 for v in probe.vel), (ros.mode,probe.vel[-10:])
        panel.stop_all(); pump(.6)
        assert ros.mode and ros.mode[0]=='DETENIDO' and abs(probe.vel[-1])<1e-6, (ros.mode,probe.vel[-5:])
        print('OK panel y mux ROS: AUTO sin interferencia manual y parada prioritaria',flush=True)
    finally:
        panel.close(); executor.remove_node(mux); executor.remove_node(probe)
        mux.destroy_node(); probe.destroy_node(); ros.destroy_node(); rclpy.shutdown(); app.quit()
