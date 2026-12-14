#!/usr/bin/env python3
import sqlite3,sys
from rclpy.serialization import deserialize_message
from std_msgs.msg import String
con=sqlite3.connect(sys.argv[1]); ids={name:i for i,name in con.execute('select id,name from topics')}
for topic in ['/ra_sim/sim_time','/ra_sim/tubo_pose']:
 print('TOPICO',topic)
 rows=[(n,deserialize_message(data,String).data) for n,data in con.execute('select timestamp,data from messages where topic_id=? order by timestamp',(ids[topic],))]
 for (a,av),(b,bv) in zip(rows,rows[1:]):
  if b-a>.7e9:
   print('  RECORDER_GAP_S',round((b-a)/1e9,3),'ANTES',a,av,'DESPUES',b,bv)
