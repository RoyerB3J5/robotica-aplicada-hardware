#!/usr/bin/env python3
"""Arbitraje H03: selección explícita, vigilancia y parada enclavada."""
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String

CHANNELS = ('q1_cmd', 'q2_cmd', 'q3_cmd', 'q4_cmd', 'garra_cmd', 'toma_cmd', 'tubo_movimiento_cmd')

class Mux(Node):
    def __init__(self):
        super().__init__('ra_mux_h03')
        self.mode = 'DETENIDO'; self.reason = 'inicio'; self.last = {}; self.velocity = None
        self.odom = None; self.stable = 0; self.sim_value = None; self.sim_advance = 0
        self.out = {c:self.create_publisher(String, '/ra_sim/autorizado/'+c, 10) for c in CHANNELS}
        self.velout = self.create_publisher(Twist, '/ra_sim/autorizado/cmd_vel', 10)
        self.stopout = self.create_publisher(String, '/ra_sim/autorizado/parada', 10)
        self.status = self.create_publisher(String, '/ra_sim/modo_estado', 10)
        self.create_subscription(String, '/ra_sim/modo_cmd', self.command, 10)
        self.create_subscription(String, '/ra_sim/sim_time', self.sim, 10)
        self.create_subscription(Odometry, '/ra_sim/odom', self.on_odom, 10)
        for source in ('manual', 'auto'):
            self.create_subscription(Twist, '/ra_sim/'+source+'/cmd_vel', lambda m,s=source:self.on_vel(s,m), 10)
            self.create_subscription(String, '/ra_sim/'+source+'/heartbeat', lambda m,s=source:self.heartbeat(s), 10)
            for c in CHANNELS:
                self.create_subscription(String, '/ra_sim/'+source+'/'+c, lambda m,s=source,k=c:self.forward(s,k,m), 10)
        self.create_timer(.05, self.tick)
    def sim(self, msg):
        try: v=float(msg.data)
        except ValueError: return
        if not math.isfinite(v): return
        if self.sim_value is not None and v < self.sim_value: self.stop('reinicio_simulacion')
        if self.sim_value is None or v > self.sim_value: self.sim_advance=time.monotonic()
        self.sim_value=v
    def on_odom(self, msg):
        t=msg.twist.twist
        values=(t.linear.x,t.linear.y,t.angular.z)
        if not all(math.isfinite(v) for v in values): self.stop('odometria_invalida'); return
        self.odom=time.monotonic()
        self.stable = self.stable+1 if math.hypot(*values[:2]) < .015 and abs(values[2]) < .05 else 0
    def heartbeat(self, source): self.last[source]=time.monotonic()
    def on_vel(self, source, msg):
        values=(msg.linear.x,msg.linear.y,msg.linear.z,msg.angular.x,msg.angular.y,msg.angular.z)
        if not all(math.isfinite(v) for v in values): self.stop('velocidad_invalida'); return
        if source == 'manual': self.heartbeat(source)
        if self.mode.lower()==source:
            self.velocity=msg; self.last['vel_'+source]=time.monotonic()
    def healthy(self, source):
        now=time.monotonic()
        return (self.odom is not None and now-self.odom <= .6 and now-self.sim_advance <= .6
                and now-self.last.get(source,0) <= .6 and now-self.last.get('vel_'+source,0) <= .6)
    def forward(self, source, channel, msg):
        if self.mode.lower()!=source: return
        if not self.healthy(source): self.stop('fuente_o_telemetria_ausente'); return
        if self.foreign_publishers(): self.stop('publicador_autorizado_ajeno'); return
        self.out[channel].publish(msg)
    def foreign_publishers(self):
        for channel in ('cmd_vel',)+CHANNELS+('parada',):
            infos=self.get_publishers_info_by_topic('/ra_sim/autorizado/'+channel)
            if any(info.node_name != self.get_name() for info in infos): return True
        return False
    def stop(self, why):
        self.mode='DETENIDO'; self.reason=why; self.velocity=None
        self.velout.publish(Twist()); self.stopout.publish(String(data='PARAR'))
    def command(self, msg):
        cmd=msg.data.strip().upper()
        if cmd=='PARAR': self.stop('operador'); return
        if cmd not in ('MANUAL','AUTO'): return
        if self.mode != 'DETENIDO': self.reason='cambio_requiere_parada'; return
        now=time.monotonic(); source=cmd.lower()
        if (self.odom is None or now-self.odom > .6 or self.stable < 5 or
            now-self.sim_advance > .6 or now-self.last.get(source,0) > .6):
            self.reason='sin_reposo_telemetria_o_fuente'; return
        if self.foreign_publishers(): self.reason='publicador_autorizado_ajeno'; return
        self.mode=cmd; self.reason='ninguna'; self.velocity=None
        self.last['vel_'+source]=now
    def tick(self):
        now=time.monotonic()
        if self.mode != 'DETENIDO':
            source=self.mode.lower()
            if self.foreign_publishers(): self.stop('publicador_autorizado_ajeno')
            elif now-self.sim_advance > .6 or self.odom is None or now-self.odom > .6: self.stop('simulacion_o_telemetria_ausente')
            elif now-self.last.get(source,0) > .6 or now-self.last.get('vel_'+source,0) > .6: self.stop('fuente_ausente')
        self.velout.publish(self.velocity if self.mode != 'DETENIDO' and self.velocity is not None else Twist())
        self.status.publish(String(data=self.mode+','+self.reason))

def main():
    rclpy.init(); node=Mux()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        if rclpy.ok(): node.stop('cierre_mux')
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
if __name__=='__main__': main()
