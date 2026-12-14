#!/usr/bin/env python3
"""Comprueba lectura y muestras periódicas, sin exigir eventos opcionales."""
import sys
from collections import Counter
import rosbag2_py

reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=sys.argv[1], storage_id='sqlite3'), rosbag2_py.ConverterOptions('', ''))
counts = Counter()
while reader.has_next():
    topic, _, _ = reader.read_next()
    counts[topic] += 1
for topic, count in sorted(counts.items()):
    print(topic, count)
required = {'/ra_sim/odom', '/ra_sim/scan', '/ra_sim/tubo_pose', '/ra_sim/garra_estado', '/ra_sim/modo_estado', '/ra_sim/mision_estado', '/ra_sim/sim_time', '/ra_sim/navegacion_estado', '/ra_sim/autorizado/cmd_vel', '/ra_sim/q1_estado', '/ra_sim/q2_estado', '/ra_sim/q3_estado', '/ra_sim/q4_estado', '/ra_sim/toma_estado', '/ra_sim/tubo_movimiento_estado'}
missing = required - counts.keys()
if missing:
    raise RuntimeError('Bag sin señales periódicas: ' + ', '.join(sorted(missing)))
print('OK bag cerrado y legible')
