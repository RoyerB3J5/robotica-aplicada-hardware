#!/usr/bin/env python3
"""Adaptador de articulaciones y prueba opcional del puente de base."""
import csv, math, sys, time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState, LaserScan
from std_msgs.msg import String
from tf2_ros import TransformBroadcaster

class Bridge(Node):
    def __init__(self, output):
        super().__init__('ra_base_adapter')
        self.output = output
        # El adaptador visual solo transforma telemetría; reserva cmd_vel para
        # el publicador de prueba temporizada cuando se solicita un CSV.
        self.cmd = self.create_publisher(Twist, '/ra_sim/cmd_vel', 10) if output else None
        self.joint = self.create_publisher(JointState, '/ra_sim/joint_states', 10)
        self.create_subscription(String, '/ra_sim/wheels_raw', self.on_wheels, 10)
        for i in range(4):
            self.create_subscription(String, f'/ra_sim/q{i + 1}_estado',
                                     lambda msg, index=i: self.on_joint(msg, index), 10)
        self.create_subscription(Odometry, '/ra_sim/odom', self.on_odom, 10)
        self.create_subscription(LaserScan, '/ra_sim/scan', self.on_scan, 10)
        self.create_subscription(String, '/ra_sim/lidar_control', self.on_probe, 10)
        self.wheels = None; self.odom = None; self.scan = None; self.sensor_pos = None; self.probe = None
        self.tf = TransformBroadcaster(self)
        self.start = None; self.file = None; self.done = False
        if output:
            self.file = open(output, 'w', newline='')
            self.scanfile = open(str(Path(output).with_suffix('')) + '_scan.csv', 'w', newline='')
            self.scanwriter = csv.writer(self.scanfile)
            self.scanwriter.writerow(['ros_sec','ros_nanosec','angle_min','angle_increment'] + [f'range_{i}' for i in range(61)])
            self.writer = csv.writer(self.file)
            self.writer.writerow(['t','phase','cmd_v','cmd_w','x','y','z','vertical','yaw','v','w','wheel_di','wheel_dd','wheel_ti','wheel_td','scan_front','scan_min','scan_angle','scan_behind'])
            self.create_timer(0.1, self.tick)
    def on_wheels(self, msg):
        try: vals = [float(x) for x in msg.data.split(',')]
        except ValueError: return
        if len(vals) != 13 or not all(math.isfinite(v) for v in vals): return
        self.wheels = vals[2:10]; self.sensor_pos = vals[10:13]
        j = JointState(); j.header.stamp.sec = int(vals[0]); j.header.stamp.nanosec = int(vals[1])
        j.name = ['giro_rueda_del_izq','giro_rueda_del_der','giro_rueda_tras_izq','giro_rueda_tras_der']
        j.position = self.wheels[::2]; j.velocity = self.wheels[1::2]; self.joint.publish(j)
    def on_joint(self, msg, index):
        try: vals = [float(x) for x in msg.data.split(',')]
        except ValueError: return
        if len(vals) != 5 or not all(math.isfinite(v) for v in vals): return
        j=JointState(); j.header.stamp.sec=int(vals[0]); j.header.stamp.nanosec=int(vals[1])
        j.name=[['q1_cintura', 'q2_hombro', 'q3_codo', 'q4_muneca'][index]]
        j.position=[vals[2]]; j.velocity=[vals[3]]
        self.joint.publish(j)
    def on_odom(self, msg):
        self.odom = msg
        if self.sensor_pos is None: return
        base=TransformStamped(); base.header=msg.header; base.child_frame_id='base_link'
        base.transform.translation.x=msg.pose.pose.position.x
        base.transform.translation.y=msg.pose.pose.position.y
        base.transform.translation.z=msg.pose.pose.position.z
        base.transform.rotation=msg.pose.pose.orientation
        laser=TransformStamped(); laser.header.stamp=msg.header.stamp; laser.header.frame_id='base_link'; laser.child_frame_id='ra_laser'
        laser.transform.translation.x,laser.transform.translation.y,laser.transform.translation.z=self.sensor_pos
        laser.transform.rotation.w=1.0
        self.tf.sendTransform([base,laser])
    def on_probe(self, msg):
        try: self.probe = [float(x) for x in msg.data.split(',')]
        except ValueError: pass
    def on_scan(self, msg):
        self.scan = msg
        if self.output:
            self.scanwriter.writerow([msg.header.stamp.sec,msg.header.stamp.nanosec,msg.angle_min,msg.angle_increment,*msg.ranges])
    def tick(self):
        if not (self.wheels and self.odom and self.scan and self.probe): return
        if self.start is None: self.start = time.monotonic()
        t = time.monotonic() - self.start
        if t < 1: phase, v, w = 'reposo', 0., 0.
        elif t < 3: phase, v, w = 'avance', 0.08, 0.
        elif t < 5: phase, v, w = 'retroceso', -0.08, 0.
        elif t < 7: phase, v, w = 'giro', 0., 0.7
        elif t < 8: phase, v, w = 'parada', 0., 0.
        elif t < 9: phase, v, w = 'saturacion', 1.0, 0.
        elif t < 11: phase, v, w = 'silencio', 0., 0.
        else: self.done = True; return
        if phase != 'silencio':
            m=Twist(); m.linear.x=v; m.angular.z=w; self.cmd.publish(m)
        o=self.odom; p=o.pose.pose.position; q=o.pose.pose.orientation
        yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
        ranges=self.scan.ranges; finite=[(r,i) for i,r in enumerate(ranges) if math.isfinite(r)]
        nearest, index=min(finite) if finite else (float('inf'),0)
        self.writer.writerow([t,phase,v,w,p.x,p.y,p.z,1-2*(q.x*q.x+q.y*q.y),yaw,o.twist.twist.linear.x,o.twist.twist.angular.z,*self.wheels[1::2],ranges[len(ranges)//2],nearest,self.scan.angle_min+index*self.scan.angle_increment,self.probe[1]]); self.file.flush()

def main():
    output = sys.argv[1] if len(sys.argv)>1 else None
    rclpy.init(); node=Bridge(output)
    deadline=time.monotonic()+35 if output else math.inf
    try:
        while rclpy.ok() and not node.done and time.monotonic()<deadline: rclpy.spin_once(node, timeout_sec=0.1)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node.file: node.file.close(); node.scanfile.close()
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
    if output and not node.start: raise SystemExit('FALLO: no llegaron datos ROS')
if __name__ == '__main__': main()
