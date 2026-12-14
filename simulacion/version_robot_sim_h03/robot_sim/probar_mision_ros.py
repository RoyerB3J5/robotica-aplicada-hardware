#!/usr/bin/env python3
"""Solicita AUTO e INICIAR al mux y coordinador; comprueba estado real."""
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from nav_msgs.msg import Odometry
class Test(Node):
    def __init__(self):
        super().__init__('prueba_panel_mision')
        self.mode=''; self.mission=''; self.seen=[]; self.odom_samples=0; self.sim_clock=None
        self.create_subscription(Odometry,'/ra_sim/odom',self.on_odom,10)
        self.create_subscription(String,'/ra_sim/sim_time',self.on_clock,10)
        self.create_subscription(String,'/ra_sim/modo_estado',lambda m:setattr(self,'mode',m.data),10)
        self.create_subscription(String,'/ra_sim/mision_estado',self.on_mission,10)
        self.modecmd=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.missioncmd=self.create_publisher(String,'/ra_sim/mision_cmd',10)
    def on_odom(self,m): self.odom_samples += 1
    def on_clock(self,m): self.sim_clock=float(m.data)
    def on_mission(self,m):
        self.mission=m.data
        if not self.seen or self.seen[-1] != m.data:
            self.seen.append(m.data); print('FASE',m.data,flush=True)
    def wait(self,predicate,sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            rclpy.spin_once(self,timeout_sec=.05)
            if predicate(): return True
        return False
rclpy.init(); n=Test()
try:
    assert n.wait(lambda:bool(n.mode) and bool(n.mission) and n.odom_samples>=5 and n.sim_clock is not None,45), 'faltan estados u odometria del simulador'
    for _ in range(20):
        n.modecmd.publish(String(data='AUTO'))
        if n.wait(lambda:n.mode.startswith('AUTO,'),.5): break
    assert n.mode.startswith('AUTO,'), 'no acepto AUTO: '+n.mode
    n.missioncmd.publish(String(data='INICIAR'))
    assert n.wait(lambda:n.mission.startswith(('PREPARACION,','FALLO,')),10), 'inicio rechazado: '+n.mission
    assert n.wait(lambda:n.mission.startswith(('FINALIZADO,','FALLO,','DETENIDO,')),180), 'timeout: '+n.mission
    assert n.mission.startswith('FINALIZADO,entregado,'), 'mision no completa: '+n.mission
    print('OK: mision integrada por mux informa entrega; requiere validacion visual')
finally:
    n.destroy_node(); rclpy.shutdown()
