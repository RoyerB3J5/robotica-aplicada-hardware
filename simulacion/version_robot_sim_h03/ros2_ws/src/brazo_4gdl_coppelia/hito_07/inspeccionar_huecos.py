#!/usr/bin/env python3
"""Identifica huecos de mensajes registrados por tópico."""
import sys
from collections import defaultdict
import rosbag2_py
reader=rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1],storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
topics={'/ra_sim/odom','/ra_sim/sim_time','/ra_sim/q2_estado','/ra_sim/modo_estado',
        '/ra_sim/mision_estado','/ra_sim/auto/cmd_vel','/ra_sim/autorizado/cmd_vel'}
last={}; gaps=defaultdict(list)
while reader.has_next():
    topic,_,stamp=reader.read_next()
    if topic not in topics: continue
    if topic in last and (stamp-last[topic])>500_000_000:
        gaps[topic].append((round(last[topic]/1e9,3),round(stamp/1e9,3),round((stamp-last[topic])/1e9,3)))
    last[topic]=stamp
for topic in sorted(topics): print(topic, gaps[topic])
