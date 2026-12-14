#!/usr/bin/env python3
"""Intervalos y cambios de estado: rosbag2 sqlite, mensajes String."""
import sqlite3,sys
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
con=sqlite3.connect(sys.argv[1]); topics={i:n for i,n in con.execute('select id,name from topics')}
seleccion={'/ra_sim/modo_estado','/ra_sim/navegacion_estado','/ra_sim/mision_estado','/ra_sim/sim_time'}
ult={}; maxgap={}; cambios=[]
for tid,ns,data in con.execute('select topic_id,timestamp,data from messages order by timestamp'):
    name=topics[tid]
    if name not in seleccion: continue
    value=deserialize_message(data,String).data
    old=ult.get(name)
    if old:
        delta=(ns-old[0])/1e9
        if delta>maxgap.get(name,(0,None,None))[0]: maxgap[name]=(delta,old[0],ns)
        if name!='/ra_sim/sim_time' and value!=old[1]: cambios.append((ns,name,value))
    ult[name]=(ns,value)
for name,(gap,a,b) in sorted(maxgap.items()): print(f'MAX_GAP {name} {gap:.3f}s {a} {b}')
for ns,name,value in cambios[-35:]: print(f'CAMBIO {ns} {name} {value}')
