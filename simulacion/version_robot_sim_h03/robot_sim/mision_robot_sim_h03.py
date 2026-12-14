#!/usr/bin/env python3
"""Coordinador experimental H03. Los avances dependen de estados medidos."""
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String

TRAVEL=tuple(map(math.radians, (-23.940936923, -41.560792816, -0.775382986, 42.336173899)))
class Mission(Node):
    def __init__(self):
        super().__init__('ra_mision_h03')
        self.phase='INACTIVO'; self.subphase='espera'; self.reason='ninguna'; self.mode='DETENIDO'
        self.data={}; self.times={}; self.stable=0; self.joint_stable=[0]*4; self.deadline=0.; self.sent=False; self.nav_seen=False; self.observed=False; self.issued=0.
        self.pubs={c:self.create_publisher(String,'/ra_sim/auto/'+c,10) for c in ('garra_cmd','toma_cmd','tubo_movimiento_cmd','q1_cmd','q2_cmd','q3_cmd','q4_cmd')}
        self.nav=self.create_publisher(String,'/ra_sim/navegacion_cmd',10)
        self.modepub=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.heartbeat=self.create_publisher(String,'/ra_sim/auto/heartbeat',10)
        self.status=self.create_publisher(String,'/ra_sim/mision_estado',10)
        self.create_subscription(String,'/ra_sim/mision_cmd',self.command,10)
        for topic in ('modo_estado','garra_estado','toma_estado','tubo_movimiento_estado','navegacion_estado','sim_time'):
            self.create_subscription(String,'/ra_sim/'+topic,lambda m,t=topic:self.receive(t,m),10)
        for i in range(4): self.create_subscription(String,f'/ra_sim/q{i+1}_estado',lambda m,k=i:self.joint(k,m),10)
        self.create_subscription(Odometry,'/ra_sim/odom',self.odom,10)
        self.create_timer(.1,self.tick)
    def receive(self, topic, msg):
        self.data[topic]=msg.data.split(','); self.times[topic]=time.monotonic()
        if topic=='modo_estado': self.mode=self.data[topic][0]
    def joint(self, k, msg):
        try:
            v=list(map(float,msg.data.split(',')))
            if len(v)!=5 or not all(math.isfinite(x) for x in v): return
            self.data[f'q{k}']=v[2:]; self.times[f'q{k}']=time.monotonic()
            self.joint_stable[k] = (self.joint_stable[k]+1 if abs(v[2]-v[4])<.03 and abs(v[3])<.05 else 0)
        except ValueError: pass
    def odom(self,msg):
        t=msg.twist.twist; vals=(t.linear.x,t.linear.y,t.angular.z)
        if not all(math.isfinite(x) for x in vals): return
        self.stable=self.stable+1 if math.hypot(*vals[:2])<.015 and abs(vals[2])<.05 else 0
        self.times['odom']=time.monotonic()
    def fresh(self):
        now=time.monotonic()
        return all(now-self.times.get(t,0)<.6 for t in ('sim_time','odom','garra_estado','toma_estado','tubo_movimiento_estado','q0','q1','q2','q3','navegacion_estado','modo_estado'))
    def send(self, pub, value): pub.publish(String(data=value))
    def enter(self,phase,sub,timeout=40):
        self.phase=phase; self.subphase=sub; self.deadline=time.monotonic()+timeout; self.sent=False; self.nav_seen=False; self.observed=False; self.issued=0.
    def stop(self, reason, phase='FALLO'):
        self.phase=phase; self.subphase='bloqueado'; self.reason=reason
        self.send(self.nav,'PARAR'); self.send(self.modepub,'PARAR')
    def command(self,msg):
        cmd=msg.data.strip().upper()
        if cmd=='PARAR':
            if self.phase=='FALLO':
                self.send(self.nav,'PARAR'); self.send(self.modepub,'PARAR')
            else: self.stop('operador','DETENIDO')
            return
        if cmd=='INICIAR':
            if self.phase!='INACTIVO' or self.mode!='AUTO' or not self.fresh() or self.stable<5:
                if self.phase!='FALLO': self.reason='inicio_requiere_inactivo_auto_y_telemetria'
                return
            g=self.data['garra_estado']
            if len(g)<6 or g[4]!='libre': self.reason='tubo_no_libre'; return
            self.reason='ninguna'; self.enter('PREPARACION','abrir')
        elif cmd=='REINICIO':
            # La escena se restaura fuera de este proceso, con simulación reiniciada.
            self.reason='reinicie_escena_y_proceso_coordinador'
    def issue(self,channel,value):
        if not self.sent:
            self.issued=time.monotonic(); self.send(self.pubs[channel],value); self.sent=True
    def arm_travel(self):
        if not self.sent:
            self.issued=time.monotonic()
            for i,v in enumerate(TRAVEL): self.send(self.pubs[f'q{i+1}_cmd'],str(v))
            self.sent=True
        return all(self.times[f'q{i}']>self.issued and self.joint_stable[i]>=5 and abs(self.data[f'q{i}'][0]-v)<.03 and abs(self.data[f'q{i}'][1])<.05 for i,v in enumerate(TRAVEL))
    def tick(self):
        self.send(self.heartbeat,'vivo')
        active=self.phase not in ('INACTIVO','DETENIDO','FALLO','FINALIZADO')
        if active:
            if self.mode!='AUTO': self.stop('modo_perdido')
            elif not self.fresh(): self.stop('telemetria_ausente')
            elif time.monotonic()>self.deadline: self.stop('timeout_'+self.subphase)
            else: self.advance()
        self.send(self.status,','.join((self.phase,self.subphase,self.reason)))
    def advance(self):
        g=self.data['garra_estado']; take=self.data['toma_estado']; tube=self.data['tubo_movimiento_estado']; nav=self.data['navegacion_estado']
        if len(g)<6 or len(take)<4 or len(tube)<4 or len(nav)<3: self.stop('estado_invalido'); return
        if g[4]=='fallo' or take[2]=='error' or tube[2]=='error': self.stop('fallo_'+','.join((g[5],take[3],tube[3]))); return
        if self.phase=='PREPARACION':
            if self.stable<5: return
            if self.subphase=='abrir':
                self.issue('garra_cmd','abrir')
                if self.times['garra_estado']>self.issued and g[3]=='abierta' and g[4]=='libre': self.enter('PREPARACION','viaje')
            elif self.arm_travel(): self.enter('VIAJE_A','navegar',130)
        elif self.phase in ('VIAJE_A','VIAJE_B'):
            dest='A' if self.phase=='VIAJE_A' else 'B'
            if not self.sent: self.issued=time.monotonic(); self.send(self.nav,dest); self.sent=True; return
            if self.times['navegacion_estado']<=self.issued: return
            if nav[2]==dest and nav[0] in ('corregir_inicio','despejar','alinear_trayecto','avanzar','ajustar_pose','llegado'): self.nav_seen=True
            if nav[0] in ('error','detenido') and nav[2]==dest: self.stop('navegacion_'+nav[1]); return
            if self.nav_seen and nav[0]=='llegado' and nav[2]==dest and self.stable>=5:
                self.enter('TOMA','aproximar') if dest=='A' else self.enter('ENTREGA','bajar')
        elif self.phase=='TOMA':
            if self.subphase=='aproximar':
                self.issue('toma_cmd','preparar')
                if self.times['toma_estado']>self.issued and take[2] in ('aproximando','descendiendo'): self.observed=True
                if self.observed and take[2]=='listo': self.enter('TOMA','cerrar')
            elif self.subphase=='cerrar':
                self.issue('garra_cmd','cerrar')
                if self.times['garra_estado']>self.issued and g[3]=='cerrada' and g[4]=='sujeto': self.enter('TOMA','retirar')
            elif self.subphase=='retirar':
                if g[4]!='sujeto': self.stop('objeto_no_sujeto'); return
                self.issue('tubo_movimiento_cmd','elevar')
                if self.times['tubo_movimiento_estado']>self.issued and tube[2]=='elevando': self.observed=True
                if self.observed and tube[2]=='viaje': self.enter('VIAJE_B','navegar',130)
        elif self.phase=='ENTREGA':
            if self.subphase=='bajar':
                if g[4]!='sujeto': self.stop('objeto_no_sujeto'); return
                self.issue('tubo_movimiento_cmd','bajar')
                if self.times['tubo_movimiento_estado']>self.issued and tube[2]=='bajando': self.observed=True
                if self.observed and tube[2]=='toma': self.enter('ENTREGA','abrir')
            elif self.subphase=='abrir':
                self.issue('garra_cmd','abrir')
                if self.times['garra_estado']>self.issued and g[3]=='abierta' and g[4]=='entregado': self.enter('ENTREGA','retirar')
            elif self.subphase=='retirar':
                self.issue('tubo_movimiento_cmd','retirar')
                if self.times['tubo_movimiento_estado']>self.issued and tube[2]=='elevando': self.observed=True
                if self.observed and tube[2]=='viaje':
                    self.phase='FINALIZADO'; self.subphase='entregado'; self.reason='ninguna'; self.send(self.modepub,'PARAR')

def main():
    rclpy.init(); node=Mission()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        if rclpy.ok(): node.stop('cierre_coordinador')
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
if __name__=='__main__': main()
