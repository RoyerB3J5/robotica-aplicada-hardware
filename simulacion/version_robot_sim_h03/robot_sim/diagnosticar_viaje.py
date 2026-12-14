#!/usr/bin/env python3
import sqlite3,sys
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
from geometry_msgs.msg import Twist
con=sqlite3.connect(sys.argv[1]); topics=dict(con.execute('select id,name from topics'))
keep={'/ra_sim/auto/cmd_vel','/ra_sim/autorizado/cmd_vel','/ra_sim/mision_estado','/ra_sim/navegacion_estado','/ra_sim/modo_estado','/ra_sim/tubo_movimiento_estado','/ra_sim/tubo_pose','/ra_sim/garra_estado','/ra_sim/sim_time'}
last={};active=False;start=None;buckets={}
for tid,ns,data in con.execute('select topic_id,timestamp,data from messages order by timestamp'):
 name=topics[tid]
 if name not in keep: continue
 v=deserialize_message(data,Twist if name.endswith('cmd_vel') else String)
 val=(v.linear.x,v.angular.z) if name.endswith('cmd_vel') else v.data
 if name=='/ra_sim/mision_estado' and val.startswith('VIAJE_B,') and not active: active=True;start=ns;print('INICIO',ns)
 if active:
  last[name]=val
  sec=int((ns-start)/1e9)
  if sec not in buckets or name=='/ra_sim/mision_estado' and val.startswith('FALLO'):
   buckets[sec]=dict(last)
  if name=='/ra_sim/mision_estado' and val.startswith('FALLO'): break
for k,v in buckets.items():
 if k%5==0 or k==max(buckets):
  print(k, 'auto',v.get('/ra_sim/auto/cmd_vel'), 'mux',v.get('/ra_sim/autorizado/cmd_vel'), 'nav',v.get('/ra_sim/navegacion_estado'), 'modo',v.get('/ra_sim/modo_estado'), 'tubo',v.get('/ra_sim/tubo_movimiento_estado'), 'pose',v.get('/ra_sim/tubo_pose'),'t',v.get('/ra_sim/sim_time'))
