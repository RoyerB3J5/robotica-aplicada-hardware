import math, os, sys, time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist

class Check(Node):
 def __init__(self):
  super().__init__('ra_pinza_test')
  self.arm=[None]*4; self.g=None; self.o=None; self.transfer=None; self.pose=None; self.take=None; self.objective=None; self.take_phases=set(); self.drive=0.0
  self.gpub=self.create_publisher(String,'/ra_sim/garra_cmd',10)
  self.zero=self.create_publisher(Twist,'/ra_sim/cmd_vel',10)
  self.create_timer(.1,self.publish_velocity)
  self.tpub=self.create_publisher(String,'/ra_sim/tubo_movimiento_cmd',10)
  self.takepub=self.create_publisher(String,'/ra_sim/toma_cmd',10)
  self.create_subscription(String,'/ra_sim/tubo_movimiento_estado',self.transfercb,10)
  self.create_subscription(String,'/ra_sim/tubo_pose',self.posecb,10)
  self.create_subscription(String,'/ra_sim/toma_estado',self.takecb,10)
  self.create_subscription(String,'/ra_sim/toma_objetivo',self.objectivecb,10)
  self.qpub=[self.create_publisher(String,f'/ra_sim/q{i}_cmd',10) for i in range(1,5)]
  self.subs=[self.create_subscription(String,f'/ra_sim/q{i}_estado',lambda m,j=i-1:self.qcb(j,m),10) for i in range(1,5)]
  self.create_subscription(String,'/ra_sim/garra_estado',lambda m:setattr(self,'g',m.data.split(',')),10)
  self.create_subscription(Odometry,'/ra_sim/odom',lambda m:setattr(self,'o',m),10)
 def qcb(self,i,m):
  try: self.arm[i]=list(map(float,m.data.split(',')))[2:]
  except ValueError: pass
 def posecb(self,m):
  try: self.pose=list(map(float,m.data.split(',')))[2:]
  except ValueError: pass
 def transfercb(self,m):
  values=m.data.split(',')
  if self.transfer is None or values[2:] != self.transfer[2:]: print('ESTADO',','.join(values[2:]),flush=True)
  self.transfer=values
 def takecb(self,m):
  values=m.data.split(',')
  if len(values)>=4:
   if self.take is None or values[2:] != self.take[2:]:
    print('TOMA',','.join(values[2:]),flush=True)
   self.take=values; self.take_phases.add(values[2])
 def objectivecb(self,m):
  try:
   values=m.data.split(',')
   if len(values)==10: self.objective=list(map(float,values[2:]))
  except ValueError: pass
 def publish_velocity(self):
  msg=Twist(); msg.linear.x=self.drive; self.zero.publish(msg)
 def pump(self, cond, secs, msg, send=None):
  t=time.monotonic(); last=0
  while time.monotonic()-t<secs:
   rclpy.spin_once(self,timeout_sec=.05)
   if cond(): print('OK',msg,flush=True); return
   if send and time.monotonic()-last>.4: send(); last=time.monotonic()
  raise RuntimeError(f'{msg}; garra={self.g}; toma={self.take}; transferencia={self.transfer}; tubo={self.pose}; juntas={self.arm}')
 def pub(self,pub,value): m=String(); m.data=str(value); pub.publish(m)

def main():
 rclpy.init(); n=Check()
 try:
  n.pump(lambda:n.g is not None and n.o is not None and n.take is not None and all(q is not None for q in n.arm),65,'telemetría completa')
  n.pump(lambda:n.g[3]=='abierta' and n.g[4]=='libre',15,'apertura',lambda:n.pub(n.gpub,'abrir'))
  n.pump(lambda:n.g[4]=='fallo' and n.g[5]=='fuera_rango',8,'rechazo de toma fuera de rango',lambda:n.pub(n.gpub,'cerrar'))
  n.pump(lambda:n.g[3]=='abierta' and n.g[4]=='libre',8,'reapertura tras toma fallida',lambda:n.pub(n.gpub,'abrir'))
  n.pump(lambda:n.take is not None and n.take[2] in ('listo','error'),40,'respuesta de preparación de toma',lambda:n.pub(n.takepub,'preparar'))
  if n.take[2]!='listo': raise RuntimeError(f"preparación rechazada: {n.take[3]}; juntas={n.arm}; objetivo={n.objective}")
  if not {'aproximando','descendiendo'}.issubset(n.take_phases): raise RuntimeError(f'faltan fases de preparación: {n.take_phases}')
  if n.objective is None or len(n.objective)!=8 or not all(math.isfinite(q) and abs(q)<=1.5708 for q in n.objective):
   raise RuntimeError(f'objetivos IK ausentes o fuera de límites: {n.objective}')
  for i in range(4):
   if abs(n.arm[i][0]-n.objective[i+4])>.035 or abs(n.arm[i][1])>.05:
    raise RuntimeError(f'junta {i+1} no alcanzó la pose calculada: {n.arm[i]} vs {n.objective[i+4]}')
  print('OK aproximación y descenso IK alcanzados; objetivo dentro de límites',flush=True)
  n.pump(lambda:n.g[3]=='cerrada' and n.g[4]=='sujeto',20,'toma confirmada',lambda:n.pub(n.gpub,'cerrar'))
  n.pump(lambda:n.transfer is not None and n.pose is not None,5,'estado y posición del tubo disponibles')
  start_z=n.pose[2]
  n.pub(n.tpub,'elevar')
  n.pump(lambda:n.transfer[2]=='viaje',25,'elevación coordinada')
  assert .010 < n.pose[2]-start_z < .030 and n.pose[3] > math.cos(math.radians(8)), f'elevación o verticalidad incorrecta {n.pose}'
  start_x=n.o.pose.pose.position.x; tube_x=n.pose[0]; n.drive=.04
  n.pump(lambda:n.o.pose.pose.position.x-start_x>.015,8,'avance con tubo sujeto')
  n.drive=0.
  n.pump(lambda:abs(n.o.twist.twist.linear.x)<.015,5,'parada después del avance')
  assert n.pose[0]-tube_x>.01 and n.pose[3]>math.cos(math.radians(8)), f'tubo no acompaña o está inclinado {n.pose}'
  print('OK tubo acompaña a la base y sigue vertical',flush=True)
  if os.environ.get('RA_PINZA_INICIO_B')=='1':
   n.pub(n.tpub,'bajar')
   n.pump(lambda:n.transfer[2]=='toma',25,'descenso coordinado')
   n.pump(lambda:n.g[3]=='abierta' and n.g[4]=='entregado' and n.g[5]=='ninguna',20,'entrega en B confirmada',lambda:n.pub(n.gpub,'abrir'))
  else:
   n.pump(lambda:n.g[3]=='abierta' and n.g[4]=='fallo' and n.g[5]=='fuera_zona',20,'liberación fuera de zona reportada',lambda:n.pub(n.gpub,'abrir'))
 finally:
  n.destroy_node(); rclpy.shutdown()
if __name__=='__main__': main()
