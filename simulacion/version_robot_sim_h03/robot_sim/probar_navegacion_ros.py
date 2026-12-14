#!/usr/bin/env python3
"""Navegacion A mediante mux. El emisor representa al coordinador, no a la planta."""
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from nav_msgs.msg import Odometry
class Test(Node):
    def __init__(self):
        super().__init__('prueba_coordinador_nav')
        self.mode=''; self.nav=''; self.odom=None
        self.create_subscription(String,'/ra_sim/modo_estado',lambda m:setattr(self,'mode',m.data),10)
        self.create_subscription(String,'/ra_sim/navegacion_estado',lambda m:setattr(self,'nav',m.data),10)
        self.create_subscription(Odometry,'/ra_sim/odom',lambda m:setattr(self,'odom',m),10)
        self.hb=self.create_publisher(String,'/ra_sim/auto/heartbeat',10)
        self.modecmd=self.create_publisher(String,'/ra_sim/modo_cmd',10)
        self.navcmd=self.create_publisher(String,'/ra_sim/navegacion_cmd',10)
    def wait(self, pred, sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            self.hb.publish(String(data='vivo')); rclpy.spin_once(self,timeout_sec=.05)
            if pred(): return True
        return False
rclpy.init(); n=Test()
try:
    assert n.wait(lambda:n.odom is not None and bool(n.nav),25), 'no hay telemetria'
    for _ in range(10):
        n.modecmd.publish(String(data='AUTO'))
        if n.wait(lambda:n.mode.startswith('AUTO,'),.5): break
    assert n.mode.startswith('AUTO,'), 'AUTO no habilitado: '+n.mode
    n.navcmd.publish(String(data='A'))
    assert n.wait(lambda:n.nav.startswith('avanzar,') or n.nav.startswith('error,'),5), 'sin inicio: '+n.nav
    print('NAV_INICIO', n.nav,flush=True)
    assert n.wait(lambda:n.nav.startswith(('llegado,','error,','detenido,')),125), 'timeout: '+n.nav+' modo='+n.mode
    print('NAV_FINAL',n.nav,flush=True)
    assert n.nav.startswith('llegado,') and n.nav.endswith(',A'), 'navegacion fallida'
    n.modecmd.publish(String(data='PARAR'))
    assert n.wait(lambda:n.mode.startswith('DETENIDO,'),4), 'parada no confirmada'
    print('OK: navegacion A por propuesta AUTO, mux y docking')
finally:
    n.destroy_node(); rclpy.shutdown()
