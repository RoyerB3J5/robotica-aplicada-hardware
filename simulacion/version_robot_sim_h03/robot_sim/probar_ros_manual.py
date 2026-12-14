#!/usr/bin/env python3
"""Ensayo de banco: fuente manual -> mux -> planta ROS parcial."""
import math
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan

class Test(Node):
    def __init__(self):
        super().__init__('prueba_fuente_manual')
        self.mode=''; self.mode_detail=''; self.q=[None]*4; self.x=None; self.toma=''; self.grip=''; self.scan=None
        self.create_subscription(String,'/ra_sim/modo_estado',self.mode_update,10)
        for i in range(4):
            self.create_subscription(String,f'/ra_sim/q{i+1}_estado',lambda m,k=i:self.joint_update(k,m),10)
        self.create_subscription(String,'/ra_sim/garra_estado',lambda m:setattr(self,'grip',m.data),10)
        self.create_subscription(String,'/ra_sim/toma_estado',lambda m:setattr(self,'toma',m.data),10)
        self.create_subscription(LaserScan,'/ra_sim/scan',lambda m:setattr(self,'scan',m),10)
        self.create_subscription(Odometry,'/ra_sim/odom',lambda m:setattr(self,'x',m.pose.pose.position.x),10)
        self.vel=self.create_publisher(Twist,'/ra_sim/manual/cmd_vel',10)
        self.heart=self.create_publisher(String,'/ra_sim/manual/heartbeat',10)
        self.modecmd=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.joint=[self.create_publisher(String,f'/ra_sim/manual/q{i+1}_cmd',10) for i in range(4)]
        self.gripcmd=self.create_publisher(String,'/ra_sim/manual/garra_cmd',10)
    def joint_update(self,k,m): self.q[k]=float(m.data.split(',')[2])
    def mode_update(self,m):
        self.mode_detail=m.data; self.mode=m.data.split(',')[0]
    def pulse(self,v=0):
        self.heart.publish(String(data='vivo')); msg=Twist(); msg.linear.x=float(v); self.vel.publish(msg)
    def wait(self, condition, seconds, v=0):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            self.pulse(v); rclpy.spin_once(self,timeout_sec=.05)
            if condition(): return True
        return False

def main():
    rclpy.init(); n=Test()
    try:
        assert n.wait(lambda:all(q is not None for q in n.q) and n.x is not None,20), 'sin telemetria planta'
        assert n.wait(lambda:'error,no_implementada' in n.toma,5), 'falta estado de toma no implementada'
        assert n.wait(lambda:n.scan is not None and len(n.scan.ranges)==450 and any(math.isfinite(v) for v in n.scan.ranges),5), 'scan ausente o vacio'
        for _ in range(20): n.pulse(); rclpy.spin_once(n,timeout_sec=.05)
        for _ in range(10):
            n.modecmd.publish(String(data='MANUAL'))
            if n.wait(lambda:n.mode=='MANUAL',0.5): break
        assert n.mode=='MANUAL', 'mux no habilito MANUAL: '+n.mode_detail
        for _ in range(20): n.pulse(); rclpy.spin_once(n,timeout_sec=.05)
        for i in range(4):
            target=n.q[i]+0.15; n.joint[i].publish(String(data=str(target)))
            assert n.wait(lambda:abs(n.q[i]-target)<0.01,5), f'q{i+1} no respondio via mux'
            n.wait(lambda:False,0.3)
        n.gripcmd.publish(String(data='abrir'))
        assert n.wait(lambda:',abierta,libre,' in n.grip,5), 'pinza no abrio'
        n.gripcmd.publish(String(data='cerrar'))
        assert n.wait(lambda:',cerrada,libre,' in n.grip,5), 'pinza no cerro'
        for _ in range(20): n.pulse(); rclpy.spin_once(n,timeout_sec=.05)
        x0=n.x
        assert n.wait(lambda:n.x-x0>0.01,5,v=0.05), 'base no respondio via mux'
        n.modecmd.publish(String(data='PARAR'))
        assert n.wait(lambda:n.mode=='DETENIDO',5), 'parada no enclavada'
        n.wait(lambda:False,0.7); x1=n.x
        n.wait(lambda:False,0.7,v=0.05)
        assert abs(n.x-x1)<0.002, 'base se movio detenida'
        # Rearmar, avanzar y dejar de enviar cualquier fuente: el mux debe parar.
        for _ in range(10):
            n.modecmd.publish(String(data='MANUAL'))
            if n.wait(lambda:n.mode=='MANUAL',0.5): break
        assert n.mode=='MANUAL', 'no rearmo manual'
        x0=n.x; assert n.wait(lambda:n.x-x0>0.01,5,v=0.05), 'base no avanzo antes de perdida'
        deadline=time.monotonic()+4
        while time.monotonic()<deadline and n.mode!='DETENIDO': rclpy.spin_once(n,timeout_sec=.05)
        assert n.mode=='DETENIDO', 'mux no paro al perder fuente'
        for _ in range(20): rclpy.spin_once(n,timeout_sec=.05)
        x1=n.x
        for _ in range(20): rclpy.spin_once(n,timeout_sec=.05)
        assert abs(n.x-x1)<0.002, 'base no quedo detenida ante perdida'
        print('OK: MANUAL, q1-q4, pinza libre, base, scan, parada y perdida de fuente; toma no implementada')
    finally:
        n.destroy_node(); rclpy.shutdown()
if __name__=='__main__': main()
