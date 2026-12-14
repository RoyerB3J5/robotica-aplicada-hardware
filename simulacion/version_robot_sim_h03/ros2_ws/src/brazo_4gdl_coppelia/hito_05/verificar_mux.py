#!/usr/bin/env python3
"""Comprobación corta del arbitraje con telemetría simulada."""
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from mux import Mux

class Probe(Node):
    def __init__(self):
        super().__init__('ra_prueba_mux')
        self.received=[]; self.mode=''
        self.clock=self.create_publisher(String,'/ra_sim/sim_time',10)
        self.odom=self.create_publisher(Odometry,'/ra_sim/odom',10)
        self.hb=self.create_publisher(String,'/ra_sim/auto/heartbeat',10)
        self.vel=self.create_publisher(Twist,'/ra_sim/auto/cmd_vel',10)
        self.select=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.manual=self.create_publisher(String,'/ra_sim/manual/q1_cmd',10)
        self.auto=self.create_publisher(String,'/ra_sim/auto/q1_cmd',10)
        self.create_subscription(String,'/ra_sim/autorizado/q1_cmd',lambda m:self.received.append(m.data),10)
        self.create_subscription(String,'/ra_sim/modo_estado',lambda m:setattr(self,'mode',m.data),10)
        self.timer=self.create_timer(.05,self.feed)
        self.i=0
    def feed(self):
        self.i+=1; self.clock.publish(String(data=str(self.i*.05)))
        self.odom.publish(Odometry()); self.hb.publish(String(data='vivo')); self.vel.publish(Twist())

rclpy.init(); mux=Mux(); probe=Probe()
executor=rclpy.executors.SingleThreadedExecutor(); executor.add_node(mux); executor.add_node(probe)
def spin(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end: executor.spin_once(timeout_sec=.03)
try:
    spin(1.5); probe.select.publish(String(data='AUTO')); spin(.4)
    assert probe.mode.startswith('AUTO,'), probe.mode
    probe.manual.publish(String(data='0.4')); probe.auto.publish(String(data='0.2')); spin(.4)
    assert probe.received==['0.2'], probe.received
    probe.select.publish(String(data='MANUAL')); spin(.2)
    assert probe.mode.startswith('AUTO,cambio_requiere_parada'), probe.mode
    probe.select.publish(String(data='PARAR')); spin(.3)
    probe.auto.publish(String(data='0.3')); spin(.4)
    assert probe.mode.startswith('DETENIDO,') and probe.received==['0.2'], (probe.mode,probe.received)
    print('OK exclusividad de fuente, cambio de modo y parada enclavada',flush=True)
finally:
    executor.remove_node(mux); executor.remove_node(probe)
    mux.destroy_node(); probe.destroy_node(); rclpy.shutdown()
