#!/usr/bin/env python3
"""Comprobación ligera del panel, sin simulador ni hardware."""
import os
import tempfile
import time
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5 import QtWidgets
import panel

class RosFalso:
    def __init__(self):
        self.mission_enabled = False
        self.arm = [[0., 0., 0.] for _ in range(4)]
        self.q1 = self.arm[0]
        self.sent = []
        self.gripper = None
        self.transfer = None
        self.take = ('lista', 'ninguna')
        self.times = {}
        self.moving = False
        self.odom = type('O', (), {'twist': type('T', (), {'twist': type('V', (), {
            'linear': type('L', (), {'x': 0.})(), 'angular': type('A', (), {'z': 0.})()})()})()})()
    def fresh(self): return True
    def manual_allowed(self): return True
    def stopped(self): return not self.moving
    def gripper_fresh(self): return self.gripper is not None
    def transfer_fresh(self): return self.transfer is not None
    def take_fresh(self): return self.take is not None
    def tube_pose_fresh(self): return False
    def arm_settled(self): return all(abs(q[0]-q[2]) < .03 and abs(q[1]) < .05 for q in self.arm)
    def send(self, v=0., w=0.): self.sent.append(('base', v, w))
    def move_joint(self, index, value): self.sent.append(('brazo', index, value))
    def command_transfer(self, command): self.sent.append(('tubo', command))
    def command_take(self, command): self.sent.append(('toma', command))

app = QtWidgets.QApplication([])
panel.rclpy.spin_once = lambda *args, **kwargs: None
with tempfile.TemporaryDirectory() as directory:
    ros = RosFalso()
    window = panel.Panel(ros, os.path.join(directory, 'panel.csv'))
    window.qspins[1].setValue(.2)
    ros.moving = True
    window.request_joint(1)
    assert not any(item[0] == 'brazo' for item in ros.sent), 'brazo autorizado con base en movimiento'
    ros.moving = False
    window.request_joint(1)
    assert ('brazo', 1, .2) in ros.sent, 'no se envió la consigna del hombro'
    before = len(ros.sent)
    window.request_joint(2)
    assert len(ros.sent) == before, 'se aceptó otra articulación sin confirmar la primera'
    ros.arm[1] = [0., 0., .2]
    window.update_cycle()
    assert window.pending is None, 'no se reconoció la consigna aceptada'
    window.start_move('avance')
    assert window.active is None, 'la base se habilitó con el brazo sin llegar a la consigna'
    ros.arm[1] = [.2, 0., .2]
    window.start_move('avance')
    assert window.active == 'avance', 'la base no se habilitó al estabilizarse el brazo'
    window.stop_move()
    ros.gripper=('cerrada','sujeto','ninguna'); ros.transfer=('toma','ninguna')
    before=len(ros.sent); window.request_joint(0)
    assert len(ros.sent)==before, 'se permitió mover una junta con el tubo sujeto'
    window.start_move('avance')
    assert window.active is None, 'se permitió mover la base antes de elevar'
    window.request_transfer('elevar')
    assert ('tubo','elevar') in ros.sent, 'no se solicitó la elevación'
    ros.transfer=('viaje','ninguna'); ros.times['transfer']=time.monotonic()
    window.update_cycle()
    assert window.transfer_pending is None, 'no se reconoció la postura de viaje'
    window.start_move('avance')
    assert window.active=='avance', 'no se habilitó la base tras elevar'
    window.close()
print('OK: interbloqueos del panel, sujeción del tubo y elevación antes del movimiento de base')
