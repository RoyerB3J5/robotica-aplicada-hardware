#!/usr/bin/env python3
"""Comprueba una misión completa a partir de la escena inicial aislada."""
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class Check(Node):
    def __init__(self):
        super().__init__('ra_verificar_mision')
        self.mode = self.phase = None
        self.last = None
        self.mode_pub = self.create_publisher(String, '/ra_sim/modo_cmd', 10)
        self.mission_pub = self.create_publisher(String, '/ra_sim/mision_cmd', 10)
        self.create_subscription(String, '/ra_sim/modo_estado', self.on_mode, 10)
        self.create_subscription(String, '/ra_sim/mision_estado', self.on_phase, 10)
    def on_mode(self, msg): self.mode = msg.data
    def on_phase(self, msg):
        self.phase = msg.data
        if msg.data != self.last:
            print('MISION', msg.data, flush=True); self.last = msg.data
    def wait(self, condition, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=.1)
            if condition(): return True
        return False

rclpy.init(); node=Check()
try:
    if not node.wait(lambda: node.mode and node.phase, 35): raise RuntimeError('sin estados iniciales')
    for _ in range(140):
        node.mode_pub.publish(String(data='AUTO'))
        if node.wait(lambda: node.mode and node.mode.startswith('AUTO,'), .5): break
    else: raise RuntimeError('modo automático no aceptado: '+str(node.mode))
    node.mission_pub.publish(String(data='INICIAR'))
    if not node.wait(lambda: node.phase and node.phase.split(',')[0] in ('FINALIZADO','FALLO','DETENIDO'), 240):
        raise RuntimeError('misión no finalizó: '+str(node.phase))
    if not node.phase.startswith('FINALIZADO,'): raise RuntimeError('misión falló: '+node.phase)
    print('OK misión finalizada', flush=True)
finally:
    node.mission_pub.publish(String(data='PARAR'))
    node.destroy_node(); rclpy.shutdown()
