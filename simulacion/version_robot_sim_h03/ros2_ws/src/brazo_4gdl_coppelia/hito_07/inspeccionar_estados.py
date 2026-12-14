#!/usr/bin/env python3
"""Muestra cambios de estados de misión y navegación en un bag."""
import sys
import rosbag2_py
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
reader=rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
last={}
while reader.has_next():
    topic,data,t=reader.read_next()
    if topic not in ('/ra_sim/navegacion_estado','/ra_sim/mision_estado','/ra_sim/modo_estado'): continue
    value=deserialize_message(data,String).data
    key=','.join(value.split(',')[:3] if topic!='/ra_sim/modo_estado' else value.split(',')[:2])
    if last.get(topic)!=key:
        print(round(t/1e9,3),topic,value if topic=='/ra_sim/navegacion_estado' and value.startswith('error,') else key,flush=True); last[topic]=key
