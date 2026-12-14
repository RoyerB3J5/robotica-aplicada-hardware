#!/usr/bin/env python3
"""Contrasta JointState con las cuatro muestras de la planta y una junta en movimiento."""
import math,time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
from std_msgs.msg import String

class Probe(Node):
    def __init__(self):
        super().__init__('verificar_joint_states_robot_sim')
        self.joints={}; self.parts={}; self.mode=''; self.odom=False
        self.create_subscription(JointState,'/joint_states',self.joint,10)
        for i in range(4):
            self.create_subscription(String,f'/ra_sim/q{i+1}_estado',lambda m,k=i:self.part(k,m),10)
        self.create_subscription(String,'/ra_sim/modo_estado',lambda m:setattr(self,'mode',m.data),10)
        self.create_subscription(Odometry,'/ra_sim/odom',lambda m:setattr(self,'odom',True),10)
        self.vel=self.create_publisher(Twist,'/ra_sim/manual/cmd_vel',10)
        self.hb=self.create_publisher(String,'/ra_sim/manual/heartbeat',10)
        self.modecmd=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.qcmd=self.create_publisher(String,'/ra_sim/manual/q1_cmd',10)
    def joint(self,m):
        assert m.name==[f'robot_sim_q{i}' for i in range(1,5)],m.name
        assert len(m.position)==len(m.velocity)==4 and not m.effort
        assert all(math.isfinite(x) for x in list(m.position)+list(m.velocity))
        assert m.header.stamp.sec>0 and 0<=m.header.stamp.nanosec<1_000_000_000
        self.joints[(m.header.stamp.sec,m.header.stamp.nanosec)]=m
    def part(self,i,m):
        a=m.data.split(','); assert len(a)==5
        self.parts.setdefault((int(a[0]),int(a[1])),{})[i]=(float(a[2]),float(a[3]))
    def pairs(self):
        for stamp,m in self.joints.items():
            q=self.parts.get(stamp,{})
            if len(q)==4 and all(abs(m.position[i]-q[i][0])<1e-8 and abs(m.velocity[i]-q[i][1])<1e-8 for i in range(4)):
                yield m
    def pulse(self): self.hb.publish(String(data='vivo')); self.vel.publish(Twist())
    def wait(self,pred,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            self.pulse(); rclpy.spin_once(self,timeout_sec=.03)
            if pred(): return True
        return False
rclpy.init(); p=Probe()
try:
    assert p.wait(lambda:p.odom and bool(list(p.pairs())),40), 'sin muestra coincidente'
    for _ in range(20):
        p.modecmd.publish(String(data='MANUAL'))
        if p.wait(lambda:p.mode.startswith('MANUAL,'),.5): break
    assert p.mode.startswith('MANUAL,'), 'modo rechazado '+p.mode
    # Solicitar un cambio acotado de q1 con base parada y detectar velocidad medida.
    p.wait(lambda:False,.4)
    initial=list(p.pairs())[-1].position[0]
    p.qcmd.publish(String(data=str(initial+0.25)))
    assert p.wait(lambda:any(abs(m.velocity[0])>0.01 for m in p.pairs()),8), 'sin muestra de q1 en movimiento'
    assert p.wait(lambda:any(abs(m.position[0]-initial)>0.1 for m in p.pairs()),8), 'sin cambio medido en q1'
    print('OK: JointState coincide con q1-q4 en sello, posicion y velocidad; q1 en movimiento; esfuerzo vacio',flush=True)
finally:
    p.modecmd.publish(String(data='PARAR')); p.destroy_node(); rclpy.shutdown()
