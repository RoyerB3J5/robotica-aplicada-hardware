#!/usr/bin/env python3
"""Muestra mediciones periódicas mientras no se solicita movimiento."""
import sys
import rosbag2_py
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
from nav_msgs.msg import Odometry
reader=rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
odom=None; wheels=None; last=0
while reader.has_next():
    topic,data,t=reader.read_next()
    if topic=='/ra_sim/odom':
        m=deserialize_message(data,Odometry); p=m.pose.pose.position; v=m.twist.twist
        odom=(p.x,p.y,v.linear.x,v.angular.z)
    elif topic=='/ra_sim/wheels_raw':
        wheels=deserialize_message(data,String).data
    if odom is not None and wheels is not None and t-last>=20_000_000_000:
        print(round(t/1e9,2),'odom',tuple(round(v,6) for v in odom),'ruedas',wheels)
        last=t
