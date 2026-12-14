#!/usr/bin/env python3
"""Mide huecos observados por rosbag en todos los canales periodicos."""
import sqlite3,sys
from collections import defaultdict
con=sqlite3.connect(sys.argv[1]); topics=dict(con.execute('select id,name from topics')); series=defaultdict(list)
for tid,ns in con.execute('select topic_id,timestamp from messages order by timestamp'):
 series[topics[tid]].append(ns)
for name,times in sorted(series.items()):
 if len(times)<30: continue
 gaps=sorted(((b-a,a,b) for a,b in zip(times,times[1:])),reverse=True)
 print(f'{name} n={len(times)} ' + ' '.join(f'{d/1e9:.3f}s@{a/1e9:.3f}' for d,a,b in gaps[:3]))
