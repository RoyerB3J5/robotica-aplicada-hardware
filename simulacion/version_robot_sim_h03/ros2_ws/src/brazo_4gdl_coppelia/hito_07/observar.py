#!/usr/bin/env python3
"""Ensayo sobre procesos reales; cada invocación requiere escena nueva."""
import os
import math
import signal
import sys
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String

scenario, sim_pid = sys.argv[1], int(sys.argv[2])

class Check(Node):
    def __init__(self):
        super().__init__('ra_cierre_h03')
        self.values = {}; self.seen = {}; self.started = time.monotonic()
        self.mode = self.create_publisher(String, '/ra_sim/modo_cmd', 10)
        self.command = self.create_publisher(String, '/ra_sim/mision_cmd', 10)
        for topic in ('modo_estado', 'mision_estado', 'garra_estado', 'tubo_pose', 'sim_time', 'navegacion_estado', 'toma_estado', 'tubo_movimiento_estado'):
            self.create_subscription(String, '/ra_sim/' + topic, lambda msg, t=topic: self.receive(t, msg.data), 10)
        for i in range(1,5):
            self.create_subscription(String, f'/ra_sim/q{i}_estado', lambda msg,t=f'q{i}': self.receive(t,msg.data), 10)
        self.create_subscription(Odometry, '/ra_sim/odom', self.odom, 10)
        self.create_subscription(Twist, '/ra_sim/autorizado/cmd_vel', self.vel, 10)
    def receive(self, name, value):
        shown=','.join(value.split(',')[2:]) if name=='garra_estado' else value
        if name in ('modo_estado', 'mision_estado', 'garra_estado') and self.values.get('_shown_'+name)!=shown:
            print(f'{time.monotonic()-self.started:.2f} {name}={shown}', flush=True)
            self.values['_shown_'+name]=shown
        self.values[name] = value; self.seen[name] = time.monotonic()
    def odom(self, msg):
        p=msg.pose.pose.position; t=msg.twist.twist
        self.receive('odom', (p.x,p.y,p.z,t.linear.x,t.linear.y,t.angular.z))
    def vel(self, msg):
        self.receive('vel', (msg.linear.x,msg.linear.y,msg.angular.z))
    def wait(self, predicate, seconds):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            rclpy.spin_once(self, timeout_sec=.1)
            if predicate(): return True
        return False
    def send(self, pub, value): pub.publish(String(data=value))
    def phase(self): return self.values.get('mision_estado','').split(',')[0]
    def dump(self, label):
        print(f'{label}: tiempo={time.monotonic()-self.started:.2f} odom={self.values.get("odom")} tubo={self.values.get("tubo_pose")} garra={self.values.get("garra_estado")} mision={self.values.get("mision_estado")} modo={self.values.get("modo_estado")}', flush=True)

rclpy.init(); node=Check(); paused=False
try:
    needed=('modo_estado','mision_estado','garra_estado','tubo_pose','sim_time','odom')
    if not node.wait(lambda: all(k in node.values for k in needed), 35): raise RuntimeError('faltan estados iniciales')
    if node.phase() != 'INACTIVO' or node.values['garra_estado'].split(',')[4] != 'libre': raise RuntimeError('escena inicial inválida')
    initial=[float(x) for x in node.values['tubo_pose'].split(',')[2:]]
    if (len(initial)!=4 or abs(initial[0]-.19)>.01 or abs(initial[1]+.0095)>.01
            or abs(initial[2]-.1245)>.01 or initial[3]<math.cos(math.radians(8))
            or abs(node.values['odom'][0])>.02 or abs(node.values['odom'][1])>.02):
        raise RuntimeError('posición inicial de base/tubo fuera de la referencia')
    node.dump('INICIO')
    if os.getenv('RA_ESPERAR_DERIVA') == '1':
        if not node.wait(lambda: node.values['odom'][0] >= .045, 200):
            raise RuntimeError('no se reprodujo la deriva inicial')
        node.dump('DERIVA_REPRODUCIDA')
    for _ in range(70):
        node.send(node.mode, 'AUTO')
        if node.wait(lambda: node.values.get('modo_estado','').startswith('AUTO,'), .5): break
    else: raise RuntimeError('AUTO no aceptado')
    # El mux y el coordinador reciben AUTO en callbacks distintos; esperar a
    # que el coordinador también esté listo sin dar por aceptada la orden.
    for _ in range(15):
        node.send(node.command, 'INICIAR')
        if node.wait(lambda: node.phase() != 'INACTIVO', 1): break
    else: raise RuntimeError('INICIAR no aceptado: '+node.values.get('mision_estado','sin estado'))
    if scenario == 'normal':
        if not node.wait(lambda: node.phase() in ('FINALIZADO','FALLO','DETENIDO'), 240): raise RuntimeError('timeout misión')
        node.dump('FINAL')
        if node.phase() != 'FINALIZADO' or node.values['garra_estado'].split(',')[4] != 'entregado': raise RuntimeError('misión sin entrega confirmada')
        final=[float(x) for x in node.values['tubo_pose'].split(',')[2:]]
        if (len(final)!=4 or abs(final[0]-.19)>.04 or abs(final[1]+.6595)>.04
                or abs(final[2]-.1245)>.005 or final[3]<math.cos(math.radians(15))):
            raise RuntimeError('tubo final fuera de zona B o inclinado: '+str(final))
    else:
        def actively_moving():
            if scenario in ('parar_viaje','pausa'):
                return node.phase()=='VIAJE_B' and 'odom' in node.values and abs(node.values['odom'][3])>.01
            take=node.values.get('toma_estado','').split(',')
            transfer=node.values.get('tubo_movimiento_estado','').split(',')
            return (node.phase()=='TOMA' and ((len(take)>2 and take[2] in ('aproximando','descendiendo'))
                    or (len(transfer)>2 and transfer[2]=='elevando')))
        if not node.wait(lambda: actively_moving() or node.phase() in ('FALLO','DETENIDO','FINALIZADO'), 200): raise RuntimeError('no alcanzó movimiento objetivo')
        if not actively_moving(): raise RuntimeError('terminó antes de observar movimiento objetivo')
        node.dump('ANTES_INTERRUPCION')
        if scenario == 'pausa':
            os.killpg(sim_pid, signal.SIGSTOP); paused=True
            if not node.wait(lambda: node.phase() == 'FALLO', 8): raise RuntimeError('pérdida de telemetría no produjo FALLO')
            os.killpg(sim_pid, signal.SIGCONT); paused=False
        else: node.send(node.command, 'PARAR')
        expected='FALLO' if scenario == 'pausa' else 'DETENIDO'
        if not node.wait(lambda: node.phase() == expected and node.values.get('modo_estado','').startswith('DETENIDO,'), 10): raise RuntimeError('no llegó a estado seguro esperado')
        node.send(node.mode, 'AUTO'); node.send(node.command, 'INICIAR')
        until=time.monotonic()+5
        while time.monotonic()<until:
            rclpy.spin_once(node, timeout_sec=.1)
            if node.phase() != expected: raise RuntimeError('misión reanudó después de interrupción')
        node.send(node.mode, 'PARAR')
        if not node.wait(lambda: node.values.get('modo_estado','').startswith('DETENIDO,') and time.monotonic()-node.seen.get('vel',0)<1 and max(abs(v) for v in node.values['vel'])<.001, 10): raise RuntimeError('salida autorizada no confirma parada')
        if not node.wait(lambda: time.monotonic()-node.seen.get('odom',0)<1 and max(abs(v) for v in node.values['odom'][3:])<.05, 10): raise RuntimeError('odometría no confirma detención')
        def arm_stopped():
            for i in range(1,5):
                key=f'q{i}'
                if time.monotonic()-node.seen.get(key,0)>1: return False
                values=[float(x) for x in node.values[key].split(',')]
                if len(values)!=5 or abs(values[3])>.05 or abs(values[2]-values[4])>.03: return False
            return True
        if not node.wait(arm_stopped, 10): raise RuntimeError('juntas no confirmaron retención')
        node.dump('DETENIDO_SIN_REANUDAR')
    print('OK', scenario, flush=True)
finally:
    if paused: os.killpg(sim_pid, signal.SIGCONT)
    node.send(node.command, 'PARAR')
    node.send(node.mode, 'PARAR')
    node.destroy_node(); rclpy.shutdown()
