#!/usr/bin/env python3
"""Extensiones del panel de bordes: diseño adaptable, poses y diagnóstico."""
import json
import math
import os
import tempfile
import time
from collections import deque
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from panel import JOINTS, Panel, Ros


class PoseStore:
    """Solo datos de articulaciones de este modelo; nunca ejecuta movimiento."""
    MODEL = 'robot_sim_h03_paso3_bordes'
    LIMIT = 1.57

    def __init__(self, path):
        self.path = Path(path)

    @classmethod
    def validate(cls, data):
        if not isinstance(data, dict) or data.get('version') != 1 or data.get('modelo') != cls.MODEL or data.get('unidad') != 'rad':
            raise ValueError('El archivo de poses no corresponde a este modelo.')
        poses = data.get('poses')
        if not isinstance(poses, dict):
            raise ValueError('El archivo de poses no tiene un formato válido.')
        for name, values in poses.items():
            if (not isinstance(name, str) or not name.strip() or len(name) > 60 or
                    not isinstance(values, list) or len(values) != 4 or
                    any(isinstance(v, bool) or not isinstance(v, (float, int)) or
                        not math.isfinite(v) or abs(v) > cls.LIMIT for v in values)):
                raise ValueError('El archivo contiene una pose inválida o fuera de los límites del panel.')
        return poses

    def read(self):
        if not self.path.exists():
            return {}
        with self.path.open(encoding='utf-8') as source:
            return self.validate(json.load(source))

    def add(self, name, values):
        name = name.strip()
        if not name or len(name) > 60 or any(ord(c) < 32 for c in name):
            raise ValueError('Escribe un nombre de entre 1 y 60 caracteres.')
        poses = self.read()
        if name in poses:
            raise ValueError('Ese nombre ya existe; elige otro.')
        if len(values) != 4 or any(not math.isfinite(float(value)) or abs(float(value)) > self.LIMIT for value in values):
            raise ValueError('Las articulaciones medidas están fuera de los límites del panel.')
        values = [round(float(value), 2) for value in values]
        poses[name] = values
        data = {'version': 1, 'modelo': self.MODEL, 'unidad': 'rad', 'poses': poses}
        self.validate(data)
        # Un reemplazo atómico evita dejar el archivo truncado si hay un fallo.
        fd, temp = tempfile.mkstemp(prefix='.poses_sim_', suffix='.tmp', dir=str(self.path.parent))
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as out:
                json.dump(data, out, indent=2, ensure_ascii=False, allow_nan=False)
                out.write('\n')
            os.replace(temp, self.path)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


class RosPaso5(Ros):
    def __init__(self):
        super().__init__()
        self.scan_summary = None
        self.navigation = None
        self.create_subscription(LaserScan, '/ra_sim/scan', self.on_scan_paso5, 10)
        self.create_subscription(String, '/ra_sim/navegacion_estado', self.on_nav_paso5, 10)

    def on_scan_paso5(self, msg):
        valid = [x for x in msg.ranges if math.isfinite(x) and msg.range_min <= x <= msg.range_max]
        self.scan_summary = (len(valid), min(valid) if valid else None)
        self.times['scan_paso5'] = time.monotonic()

    def on_nav_paso5(self, msg):
        values = msg.data.split(',', 2)
        if len(values) != 3 or not all(values):
            return
        self.navigation = tuple(values)
        self.times['nav_paso5'] = time.monotonic()


class JointPlot(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.samples = deque(maxlen=200)
        self.setMinimumHeight(150)

    def add(self, measured, reference):
        self.samples.append((measured, reference, reference-measured))
        self.update()

    def clear(self):
        self.samples.clear()
        self.update()

    def paintEvent(self, _event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.fillRect(self.rect(), QtGui.QColor('#101d28'))
        width, height = self.width(), self.height()
        painter.setPen(QtGui.QPen(QtGui.QColor('#3a4d5b'), 1))
        painter.drawLine(12, height//2, width-12, height//2)
        for index, color in enumerate(('#55d7b5', '#f4bd65', '#ef8585')):
            poly = QtGui.QPolygonF()
            for n, sample in enumerate(self.samples):
                # La referencia y la medición usan el límite del panel; el
                # error se muestra en la misma escala y puede recortarse.
                y = max(-1., min(1., sample[index]/1.57))
                poly.append(QtCore.QPointF(12+n*(width-24)/199, height/2-y*(height/2-12)))
            if len(poly) > 1:
                painter.setPen(QtGui.QPen(QtGui.QColor(color), 2))
                painter.drawPolyline(poly)


class PanelPaso5(Panel):
    def __init__(self, ros, log_path, poses_path):
        super().__init__(ros, log_path)
        self.pose_store = PoseStore(poses_path)
        self.saved_poses = {}
        old_content = self.takeCentralWidget()
        old_layout = old_content.layout()
        groups = {group.title(): group for group in old_content.findChildren(QtWidgets.QGroupBox)}
        base_group = groups['Base móvil · mantener pulsado']
        arm_group = groups['Brazo · una articulación a la vez, base detenida']
        take_group = groups['Posicionamiento para toma · cinemática inversa']
        gripper_group = groups['Pinza · solo en simulación']
        hint = next(label for label in old_content.findChildren(QtWidgets.QLabel)
                    if label.text().startswith('Flechas del teclado'))
        plot_label = next(label for label in old_content.findChildren(QtWidgets.QLabel)
                          if label.text().startswith('Historial · velocidad'))
        transfer_layout = old_layout.itemAt(old_layout.indexOf(self.tube_status)+1).layout()
        old_layout.removeItem(transfer_layout)

        shell = QtWidgets.QWidget()
        shell_layout = QtWidgets.QVBoxLayout(shell)
        shell_layout.setContentsMargins(16, 12, 16, 12)
        shell_layout.setSpacing(8)
        header = QtWidgets.QHBoxLayout()
        heading = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel('CONTROL DE MISIÓN')
        title.setObjectName('title')
        subtitle = QtWidgets.QLabel('SIMULACIÓN · CoppeliaSim / ROS 2')
        subtitle.setObjectName('simulation')
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading, 1)
        # Reutiliza el botón y la misma acción de parada del panel original.
        self.stop.setText('PARAR')
        self.stop.setMinimumSize(120, 54)
        self.stop.setStyleSheet('QPushButton{background:#a23337;color:white;border:1px solid #e27b7b} QPushButton:hover{background:#b94246}')
        header.addWidget(self.stop)
        shell_layout.addLayout(header)
        self.status.setWordWrap(True)
        shell_layout.addWidget(self.status)
        if self.ros.mission_enabled:
            mission_group = groups['Misión · simulación']
            mission_layout = mission_group.layout()
            mission_layout.removeWidget(self.mode_status)
            mission_layout.removeWidget(self.mission_status)
            shell_layout.addWidget(self.mode_status)
            shell_layout.addWidget(self.mission_status)
            # Tras retirar las etiquetas solo queda el layout de botones.
            old_buttons = mission_layout.itemAt(0).layout()
            buttons = []
            while old_buttons.count():
                item = old_buttons.takeAt(0)
                if item.widget() is not None:
                    buttons.append(item.widget())
            mission_layout.removeItem(old_buttons)
            old_buttons.deleteLater()
            buttons_grid = QtWidgets.QGridLayout()
            for index, button in enumerate(buttons):
                buttons_grid.addWidget(button, index//3, index%3)
            mission_layout.addLayout(buttons_grid)
        self.measures.setWordWrap(True)
        self.command.setWordWrap(True)
        for label in self.positions:
            label.setWordWrap(True)

        self.tabs = QtWidgets.QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setStyleSheet('QTabBar::tab{background:#1a2c38;color:#d9e6e9;padding:10px 14px;border:1px solid #344a57} QTabBar::tab:selected{background:#285769;color:white;border-bottom:3px solid #70d9bd}')
        shell_layout.addWidget(self.tabs, 1)

        def make_page(name):
            page = QtWidgets.QWidget()
            page_layout = QtWidgets.QVBoxLayout(page)
            page_layout.setContentsMargins(8, 12, 8, 12)
            page_layout.setSpacing(12)
            page_layout.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
            scroll = QtWidgets.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
            scroll.setWidget(page)
            self.tabs.addTab(scroll, name)
            return page_layout, scroll

        mission_page, self.mission_scroll = make_page('Misión')
        if self.ros.mission_enabled:
            mission_page.addWidget(mission_group)
        mission_page.addWidget(self.transfer_status)
        mission_page.addWidget(self.tube_status)
        mission_page.addStretch()

        manual_page, self.manual_scroll = make_page('Control manual')
        manual_page.addWidget(base_group)
        manual_page.addWidget(hint)
        manual_page.addWidget(self.measures)
        manual_page.addWidget(self.command)
        manual_page.addWidget(arm_group)
        manual_page.addWidget(take_group)
        manual_page.addWidget(gripper_group)
        manual_page.addLayout(transfer_layout)
        manual_page.addStretch()
        self.manual_tab_index = 1

        poses_page, self.poses_scroll = make_page('Poses')
        diagnostic_page, self.diagnostic_scroll = make_page('Diagnóstico')
        self.scroll = self.manual_scroll  # compatibilidad con diagnósticos anteriores
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.info.setWordWrap(True)
        self.info.setMaximumHeight(48)
        shell_layout.addWidget(self.info)
        self.setCentralWidget(shell)
        self.setMinimumSize(360, 260)
        self.resize(900, 720)

        pose_box = QtWidgets.QGroupBox('Poses del brazo · simulación')
        pose_layout = QtWidgets.QVBoxLayout(pose_box)
        description = QtWidgets.QLabel('Guarda las cuatro articulaciones medidas en reposo, redondeadas a 0,01 rad. Recuperar carga los valores; para enviarlos, ve a Control manual y envía cada articulación por separado.')
        description.setWordWrap(True)
        pose_layout.addWidget(description)
        form = QtWidgets.QGridLayout()
        self.pose_name = QtWidgets.QLineEdit()
        self.pose_name.setPlaceholderText('Nombre de la pose')
        self.pose_name.setMaxLength(60)
        self.save_pose_button = QtWidgets.QPushButton('Guardar pose medida')
        self.save_pose_button.clicked.connect(self.save_pose)
        self.pose_list = QtWidgets.QComboBox()
        self.load_pose_button = QtWidgets.QPushButton('Recuperar valores')
        self.load_pose_button.clicked.connect(self.load_pose)
        form.addWidget(self.pose_name, 0, 0)
        form.addWidget(self.save_pose_button, 0, 1)
        form.addWidget(self.pose_list, 1, 0)
        form.addWidget(self.load_pose_button, 1, 1)
        pose_layout.addLayout(form)
        self.pose_message = QtWidgets.QLabel('Límites del panel: −1,57 a +1,57 rad por articulación.')
        self.pose_message.setWordWrap(True)
        pose_layout.addWidget(self.pose_message)
        poses_page.addWidget(pose_box)
        poses_page.addStretch()

        diagnostic = QtWidgets.QGroupBox('Diagnóstico · simulación')
        diag_layout = QtWidgets.QVBoxLayout(diagnostic)
        self.nav_status = QtWidgets.QLabel('Navegación: sin datos')
        self.scan_status = QtWidgets.QLabel('LiDAR simulado: sin datos')
        self.nav_status.setWordWrap(True)
        self.scan_status.setWordWrap(True)
        diag_layout.addWidget(self.nav_status)
        diag_layout.addWidget(self.scan_status)
        graph_row = QtWidgets.QHBoxLayout()
        graph_row.addWidget(QtWidgets.QLabel('Articulación:'))
        self.graph_joint = QtWidgets.QComboBox()
        self.graph_joint.addItems(JOINTS)
        graph_row.addWidget(self.graph_joint)
        graph_row.addStretch()
        diag_layout.addLayout(graph_row)
        self.joint_numbers = QtWidgets.QLabel('Medida, referencia y error: sin datos')
        self.joint_numbers.setWordWrap(True)
        diag_layout.addWidget(self.joint_numbers)
        legend = QtWidgets.QLabel('Medida: verde · Referencia aceptada: ámbar · Error: rojo. Escala ±1,57 rad; valores mayores se recortan en la gráfica.')
        legend.setWordWrap(True)
        diag_layout.addWidget(legend)
        self.joint_plot = JointPlot()
        diag_layout.addWidget(self.joint_plot)
        self.graph_joint.currentIndexChanged.connect(self.joint_plot.clear)
        diagnostic_page.addWidget(diagnostic)
        diagnostic_page.addWidget(plot_label)
        diagnostic_page.addWidget(self.plot)
        diagnostic_page.addStretch()
        old_content.deleteLater()
        self.refresh_poses()
        self.extra_timer = QtCore.QTimer(self)
        self.extra_timer.timeout.connect(self.refresh_extra)
        self.extra_timer.start(100)
        self.refresh_extra()

    def on_tab_changed(self, _index):
        # Cambiar de vista nunca debe mantener una orden manual pulsada.
        if self.active or self.active_key is not None:
            self.stop_move()

    def refresh_poses(self):
        try:
            self.saved_poses = self.pose_store.read()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.saved_poses = {}
            self.pose_message.setText('No se pudieron leer las poses: '+str(exc))
        selected = self.pose_list.currentText()
        self.pose_list.clear()
        self.pose_list.addItems(sorted(self.saved_poses, key=str.casefold))
        index = self.pose_list.findText(selected)
        if index >= 0:
            self.pose_list.setCurrentIndex(index)
        self.load_pose_button.setEnabled(bool(self.saved_poses))

    def save_pose(self):
        if not self.ros.fresh() or not self.ros.stopped() or not self.ros.arm_settled():
            self.pose_message.setText('Para guardar, espera datos recientes y que la base y el brazo estén detenidos.')
            return
        try:
            values = [joint[0] for joint in self.ros.arm]
            self.pose_store.add(self.pose_name.text(), values)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            self.pose_message.setText('No se guardó la pose: '+str(exc))
            return
        name = self.pose_name.text().strip()
        self.refresh_poses()
        self.pose_list.setCurrentText(name)
        self.pose_message.setText('Pose guardada en radianes; recuperar solo carga los valores.')

    def load_pose(self):
        name = self.pose_list.currentText()
        try:
            poses = self.pose_store.read()
            values = poses[name]
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            self.pose_message.setText('No se recuperó la pose: '+str(exc))
            self.refresh_poses()
            return
        for spin, value in zip(self.qspins, values):
            spin.setValue(value)
        self.pose_message.setText('Valores cargados. No se movió el brazo: envía cada articulación cuando corresponda.')

    def refresh_extra(self):
        age = time.monotonic()-self.ros.times.get('scan_paso5', -1e10)
        if self.ros.scan_summary is not None and age < .65:
            count, minimum = self.ros.scan_summary
            result = f'{count} lecturas válidas' + (f' · distancia mínima {minimum:.2f} m' if minimum is not None else '')
            self.scan_status.setText('LiDAR simulado: datos recientes · '+result)
        else:
            self.scan_status.setText('LiDAR simulado: sin datos recientes')
        if self.ros.navigation and self.ros.state_fresh('nav_paso5'):
            self.nav_status.setText('Navegación: '+' · '.join(self.ros.navigation).replace('_', ' '))
        else:
            self.nav_status.setText('Navegación: sin datos recientes')
        index = self.graph_joint.currentIndex()
        values = self.ros.arm[index]
        if self.ros.state_fresh(f'q{index+1}') and values is not None:
            measured, _, reference = values
            self.joint_numbers.setText(f'Medida: {measured:+.3f} rad · Referencia aceptada: {reference:+.3f} rad · Error: {reference-measured:+.3f} rad')
            self.joint_plot.add(measured, reference)
        else:
            self.joint_numbers.setText('Medida, referencia y error: sin datos recientes')
            self.joint_plot.clear()

    def eventFilter(self, obj, event):
        # Las flechas y espacios deben editar nombres/valores y no mover la base.
        if event.type() in (QtCore.QEvent.KeyPress, QtCore.QEvent.KeyRelease):
            focus = QtWidgets.QApplication.focusWidget()
            current = focus
            while current is not None:
                if isinstance(current, QtWidgets.QTabBar) and event.key() == QtCore.Qt.Key_Space:
                    break  # La barra espaciadora sigue ordenando parada.
                if isinstance(current, (QtWidgets.QLineEdit, QtWidgets.QAbstractSpinBox, QtWidgets.QComboBox, QtWidgets.QTabBar)):
                    if event.type() == QtCore.QEvent.KeyRelease and event.key() == self.active_key:
                        self.stop_move()
                        return True
                    return QtWidgets.QMainWindow.eventFilter(self, obj, event)
                current = current.parentWidget()
            arrows = (QtCore.Qt.Key_Up, QtCore.Qt.Key_Down, QtCore.Qt.Key_Left, QtCore.Qt.Key_Right)
            if event.key() in arrows and hasattr(self, 'tabs') and self.tabs.currentIndex() != self.manual_tab_index:
                if event.type() == QtCore.QEvent.KeyRelease and event.key() == self.active_key:
                    self.stop_move()
                    return True
                return QtWidgets.QMainWindow.eventFilter(self, obj, event)
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        self.extra_timer.stop()
        super().closeEvent(event)
