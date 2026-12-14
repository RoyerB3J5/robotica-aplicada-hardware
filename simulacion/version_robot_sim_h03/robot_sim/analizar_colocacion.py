#!/usr/bin/env python3
"""Inspeccion de posicion de tubo y estados en el fallo de colocacion."""
import sqlite3,sys,math
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
con=sqlite3.connect(sys.argv[1]); names=dict(con.execute('select id,name from topics'))
keep={'/ra_sim/tubo_pose','/ra_sim/garra_estado','/ra_sim/tubo_movimiento_estado','/ra_sim/mision_estado','/ra_sim/autorizado/garra_cmd','/ra_sim/sim_time'}
last={}; selected=[]
for tid,ns,data in con.execute('select topic_id,timestamp,data from messages order by timestamp'):
    topic=names[tid]
    if topic not in keep: continue
    val=deserialize_message(data,String).data
    if topic in ('/ra_sim/mision_estado','/ra_sim/garra_estado','/ra_sim/tubo_movimiento_estado','/ra_sim/autorizado/garra_cmd'):
        parts=val.split(','); key=','.join(parts[2:]) if topic in ('/ra_sim/garra_estado','/ra_sim/tubo_movimiento_estado') else val
        if key != last.get(topic+'_key'):
            selected.append((ns,topic,val,last.get('/ra_sim/tubo_pose'),last.get('/ra_sim/sim_time')));last[topic+'_key']=key
    last[topic]=val
for ns,topic,value,tube,simtime in selected:
    if 'ENTREGA' in value or 'colocacion' in value or (topic=='/ra_sim/autorizado/garra_cmd' and value=='abrir'):
        print(ns,topic,value,'sim_time=',simtime,'tubo=',tube)
        if tube:
            x,y,z,c=map(float,tube.split(',')[2:]); print(f'  error_xy={1000*math.hypot(x-.8,y-.765):.4f} mm dz={1000*(z-.07):+.4f} mm inclinacion={math.degrees(math.acos(max(-1,min(1,c)))):.4f} deg')
