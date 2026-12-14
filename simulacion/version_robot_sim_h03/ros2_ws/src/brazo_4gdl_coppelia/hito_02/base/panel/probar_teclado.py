#!/usr/bin/env python3
"""Comprueba que repetir flechas no modifica la consigna de cintura."""
import os, tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5 import QtCore, QtGui, QtWidgets
from panel import Panel
class RosFalso:
    mission_enabled=False
    def send(self, *args): pass
    def transfer_fresh(self): return False
    def take_fresh(self): return False
app=QtWidgets.QApplication([])
Panel.update_cycle=lambda self: None
with tempfile.TemporaryDirectory() as d:
    p=Panel(RosFalso(),os.path.join(d,'registro.csv'))
    p.show(); p.activateWindow(); p.qspin.setFocus(); app.processEvents()
    assert p.isActiveWindow(), 'No se pudo activar la ventana de prueba'
    p.qspin.setValue(.25)
    for key in (QtCore.Qt.Key_Up,QtCore.Qt.Key_Down,QtCore.Qt.Key_Left,QtCore.Qt.Key_Right):
        for kind in (QtCore.QEvent.KeyPress,QtCore.QEvent.KeyRelease):
            e=QtGui.QKeyEvent(kind,key,QtCore.Qt.NoModifier,'',True,1)
            assert QtWidgets.QApplication.sendEvent(p.qspin,e)
            assert abs(p.qspin.value()-.25)<1e-9, 'La repetición alteró la cintura'
            assert p.active is None, 'La repetición inició movimiento'
    p.close()
print('OK: flechas autorrepetidas consumidas sin alterar cintura ni mover base')
