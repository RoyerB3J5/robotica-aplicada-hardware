#!/usr/bin/env python3
"""Correlaciona poses unicas de tubo entre bag (reloj del sistema) y CSV (monotono)."""
import csv,sqlite3,sys,statistics
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
con=sqlite3.connect(sys.argv[1]); topic=con.execute("select id from topics where name='/ra_sim/tubo_pose'").fetchone()[0]
poses={}
for ns,data in con.execute('select timestamp,data from messages where topic_id=? order by timestamp',(topic,)):
 p=deserialize_message(data,String).data.split(','); key=tuple(round(float(x),6) for x in p[2:5]); poses.setdefault(key,[]).append(ns/1e9)
matched=[]
for row in csv.DictReader(open(sys.argv[2],encoding='utf-8')):
 try: key=tuple(round(float(row[k]),6) for k in ('tubo_x_m','tubo_y_m','tubo_z_m')); mono=float(row['monotono'])
 except ValueError: continue
 times=poses.get(key,[])
 if len(times)==1: matched.append((times[0],mono,times[0]-mono))
for s in sorted({int(x[0]//10)*10 for x in matched}):
 samples=[x[2] for x in matched if s<=x[0]<s+10]
 print(s,'n=',len(samples),'diferencia_reloj_mediana=',round(statistics.median(samples),3),'intervalo=',round(min(samples),3),round(max(samples),3))
