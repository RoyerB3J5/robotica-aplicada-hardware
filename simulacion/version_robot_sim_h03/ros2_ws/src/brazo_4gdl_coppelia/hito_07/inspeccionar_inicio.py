#!/usr/bin/env python3
"""Resume pose y consignas no nulas de un registro de misión."""
import sys
import rosbag2_py
from rclpy.serialization import deserialize_message
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
reader=rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
last_odom=0; previous={}
while reader.has_next():
    topic,data,t=reader.read_next()
    if topic=='/ra_sim/odom' and t-last_odom>=10_000_000_000:
        m=deserialize_message(data,Odometry); p=m.pose.pose.position
        print(round(t/1e9,1),'odom',round(p.x,4),round(p.y,4)); last_odom=t
    elif topic in ('/ra_sim/manual/cmd_vel','/ra_sim/auto/cmd_vel','/ra_sim/autorizado/cmd_vel'):
        m=deserialize_message(data,Twist); value=(round(m.linear.x,3),round(m.angular.z,3))
        if previous.get(topic)!=value and (value!=(0.,0.) or previous.get(topic)!=(0.,0.)):
            print(round(t/1e9,1),topic,value); previous[topic]=value
