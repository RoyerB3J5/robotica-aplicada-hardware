#!/usr/bin/env python3
"""Verifica mensajes ROS 2 reales durante una única ejecución del banco."""
import math
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from sensor_msgs.msg import LaserScan


class Observador(Node):
    def __init__(self):
        super().__init__('ra_observador')
        self.pub = self.create_publisher(Float64, '/ra_prueba/q1_cmd', 10)
        self.create_subscription(Float64, '/ra_prueba/q1_pos', self.pos_cb, 10)
        self.create_subscription(LaserScan, '/ra_prueba/scan', self.scan_cb, 10)
        self.pos = None
        self.scan = None

    def pos_cb(self, msg):
        self.pos = msg.data

    def scan_cb(self, msg):
        self.scan = msg


rclpy.init()
node = Observador()
deadline = time.monotonic() + 120
print('Esperando q1_pos y scan del simulador durante hasta 120 s.', flush=True)
next_report = time.monotonic() + 5
expected = [1 / math.cos(-0.175 + i * 0.1) for i in range(5)]
ok = False
while time.monotonic() < deadline:
    node.pub.publish(Float64(data=0.4))
    rclpy.spin_once(node, timeout_sec=0.1)
    if node.pos is not None and abs(node.pos - 0.4) < 1e-4 and node.scan is not None:
        if (node.scan.header.frame_id == 'ra_laser'
                and math.isclose(node.scan.angle_min, -0.175, abs_tol=1e-6)
                and math.isclose(node.scan.angle_max, 0.225, abs_tol=1e-6)
                and math.isclose(node.scan.angle_increment, 0.1, abs_tol=1e-6)
                and len(node.scan.ranges) == len(expected)
                and all(abs(x - y) < 0.01 for x, y in zip(node.scan.ranges, expected))):
            print('APROBADO q1=', node.pos, 'rangos=', list(node.scan.ranges), flush=True)
            ok = True
            break
    if time.monotonic() >= next_report:
        print('Lectura actual q1=', node.pos,
              'rangos=', list(node.scan.ranges) if node.scan else None, flush=True)
        next_report = time.monotonic() + 5
print('RESULTADO', 'OK' if ok else 'FALLO', 'q1=', node.pos,
      'rangos=', list(node.scan.ranges) if node.scan else None, flush=True)
node.destroy_node()
rclpy.shutdown()
raise SystemExit(0 if ok else 1)
