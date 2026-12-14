#!/usr/bin/env python3
"""Mide deriva de reposo y luego una orden breve en una escena H03 aislada."""
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String

class Probe(Node):
    def __init__(self):
        super().__init__('ra_deriva_h03'); self.clock=None; self.odom=None; self.wheels=None; self.v=0.
        self.pub=self.create_publisher(Twist,'/ra_sim/cmd_vel',10)
        self.create_subscription(String,'/ra_sim/sim_time',self.on_clock,10)
        self.create_subscription(String,'/ra_sim/wheels_raw',lambda m:setattr(self,'wheels',m.data),10)
        self.create_subscription(Odometry,'/ra_sim/odom',lambda m:setattr(self,'odom',m),10)
        self.create_timer(.05,self.send)
    def on_clock(self,m):
        try:self.clock=float(m.data)
        except ValueError:pass
    def send(self):
        m=Twist(); m.linear.x=self.v; self.pub.publish(m)
    def pump(self, predicate, seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            rclpy.spin_once(self,timeout_sec=.05)
            if predicate():return True
        return False
    def pos(self):
        p=self.odom.pose.pose.position
        return p.x,p.y

rclpy.init(); n=Probe()
try:
    if not n.pump(lambda:n.odom is not None and n.clock is not None and n.wheels is not None,60):raise RuntimeError('sin telemetría')
    start=n.pos(); t0=n.clock; wheel0=n.wheels
    if not n.pump(lambda:n.clock>=t0+150,130):raise RuntimeError('no avanzó el reloj')
    end=n.pos(); delta=math.dist(start,end)
    print('reposo_sim_s=',round(n.clock-t0,2),'inicio=',start,'final=',end,'deriva_m=',round(delta,6),flush=True)
    print('ruedas_inicio=',wheel0,'ruedas_final=',n.wheels,flush=True)
    n.v=.04; t1=n.clock; p1=n.pos()
    if not n.pump(lambda:n.clock>=t1+1.5,15):raise RuntimeError('sin avance de reloj')
    n.v=0.; p2=n.pos(); t2=n.clock
    if not n.pump(lambda:n.clock>=t2+2,15):raise RuntimeError('sin reloj para detener')
    print('avance_m=',round(math.dist(p1,p2),6),'velocidad_final=',round(n.odom.twist.twist.linear.x,6),flush=True)
finally:
    n.v=0.; n.send(); n.destroy_node(); rclpy.shutdown()
