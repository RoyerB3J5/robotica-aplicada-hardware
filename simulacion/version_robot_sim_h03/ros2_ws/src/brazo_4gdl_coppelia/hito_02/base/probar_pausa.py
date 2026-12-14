#!/usr/bin/env python3
"""Comprueba que mensajes sin sello no reactivan la base tras una pausa."""
import csv, os, sys, time
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['COPPELIASIM_DIR'], 'programming/zmqRemoteApi/clients/python/src'))
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

class Check(Node):
    def __init__(self):
        super().__init__('ra_pausa_test'); self.last=None; self.samples=[]
        self.pub=self.create_publisher(Twist,'/ra_sim/cmd_vel',10)
        self.create_subscription(Odometry,'/ra_sim/odom',self.on_odom,10)
        self.create_subscription(JointState,'/ra_sim/joint_states',self.on_joint,10)
        self.create_subscription(String,'/ra_sim/wheels_raw',self.on_raw,10)
        self.create_subscription(TFMessage,'/tf',self.on_tf,10)
        self.joint_stamps=set(); self.raw_stamps=set(); self.frames=set()
    def on_odom(self,m): self.last=m
    def on_joint(self,m): self.joint_stamps.add((m.header.stamp.sec,m.header.stamp.nanosec))
    def on_raw(self,m):
        try:
            t=m.data.split(','); self.raw_stamps.add((int(t[0]),int(t[1])))
        except (ValueError, IndexError): pass
    def on_tf(self,m):
        for t in m.transforms: self.frames.add((t.header.frame_id,t.child_frame_id))
    def run_phase(self, label, duration, command=None):
        end=time.monotonic()+duration; rows=[]; sent=0
        while time.monotonic()<end:
            if command is not None and time.monotonic()-sent>0.1:
                msg=Twist(); msg.linear.x=command; self.pub.publish(msg); sent=time.monotonic()
            rclpy.spin_once(self, timeout_sec=0.03)
            if self.last is not None:
                o=self.last; v=o.twist.twist.linear.x; x=o.pose.pose.position.x
                rows.append((label,time.monotonic(),x,v)); self.samples.append(rows[-1])
        return rows

def main():
    rclpy.init(); n=Check(); sim=RemoteAPIClient().require('sim')
    try:
        deadline=time.monotonic()+30
        while n.last is None and time.monotonic()<deadline: rclpy.spin_once(n,timeout_sec=0.1)
        if n.last is None: raise RuntimeError('sin odometría')
        n.run_phase('cero_inicial',.5,0.)
        before=n.run_phase('avance',1.5,.08)
        sim.pauseSimulation()
        deadline=time.monotonic()+5
        while sim.getSimulationState()!=sim.simulation_paused and time.monotonic()<deadline: time.sleep(.05)
        if sim.getSimulationState()!=sim.simulation_paused: raise RuntimeError('no se pudo pausar')
        n.run_phase('mensaje_durante_pausa',.8,.08)
        sim.startSimulation()
        n.run_phase('sin_mando',.8,None)
        rejected=n.run_phase('no_cero_sin_rearme',1.2,.08)
        n.run_phase('rearme_cero',.5,0.)
        after=n.run_phase('mando_nuevo',1.5,.08)
        with open(sys.argv[1],'w',newline='') as f:
            w=csv.writer(f); w.writerow(['fase','tiempo_monotono','x','v']); w.writerows(n.samples)
        def vmax(rows): return max(abs(r[3]) for r in rows)
        vbefore=sum(r[3] for r in before[-8:])/8; vreject=vmax(rejected[-8:]); vafter=sum(r[3] for r in after[-8:])/8
        print('avance antes=',vbefore,'máximo sin rearme=',vreject,'avance tras rearme=',vafter)
        print('TF=', sorted(n.frames), 'sellos ruedas coincidentes=',len(n.joint_stamps & n.raw_stamps))
        if not {('odom','base_link'),('base_link','ra_laser')} <= n.frames or not n.joint_stamps & n.raw_stamps:
            raise RuntimeError('TF o sello de medición de ruedas ausente')
        if vbefore<.04 or vreject>.04 or vafter<.04: raise RuntimeError('control de pausa falló')
    finally:
        n.destroy_node(); rclpy.shutdown()
if __name__=='__main__': main()
