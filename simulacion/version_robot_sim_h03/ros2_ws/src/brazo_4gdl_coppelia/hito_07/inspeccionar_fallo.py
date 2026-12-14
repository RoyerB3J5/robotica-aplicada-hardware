#!/usr/bin/env python3
"""Resume mensajes cercanos al fallo de navegación de un bag."""
import sys
from collections import deque
import rosbag2_py
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
reader=rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
recent=deque(maxlen=30)
while reader.has_next():
    topic,data,t=reader.read_next()
    if topic in ('/ra_sim/q2_estado','/ra_sim/navegacion_estado','/ra_sim/tubo_movimiento_estado'):
        value=deserialize_message(data,String).data
        recent.append((t,topic,value))
        if topic=='/ra_sim/navegacion_estado' and value.startswith('error,'):
            for ts,name,msg in recent: print(ts,name,msg)
            break
