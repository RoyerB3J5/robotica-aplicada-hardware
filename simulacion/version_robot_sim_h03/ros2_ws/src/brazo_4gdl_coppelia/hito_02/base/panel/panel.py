#!/usr/bin/env python3
"""Control manual exclusivo de /ra_sim; no controla hardware."""
import csv, math, os, sys, tempfile, time
from collections import deque
from pathlib import Path
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from PyQt5 import QtCore, QtGui, QtWidgets

DIRECTIONS={'avance':(.08,0.),'retroceso':(-.08,0.),'izquierda':(0.,.6),'derecha':(0.,-.6)}
FRESH=.65
JOINTS=('Cintura','Hombro','Codo','Muñeca')

class Ros(Node):
    def __init__(self):
        super().__init__('ra_panel_manual_simulacion')
        self.odom=None; self.q1=None; self.arm=[None]*4; self.wheels=None; self.times={}
        self.gripper=None; self.transfer=None; self.tube_pose=None; self.take=None; self.gripper_required=os.getenv('RA_PINZA_H03')=='1'
        self.mission_enabled=os.getenv('RA_MISION_H03')=='1'
        self.mode=None; self.mission=None
        if self.mission_enabled:
            self.mode_pub=self.create_publisher(String,'/ra_sim/modo_cmd',10)
            self.mission_pub=self.create_publisher(String,'/ra_sim/mision_cmd',10)
            self.create_subscription(String,'/ra_sim/modo_estado',self.on_mode,10)
            self.create_subscription(String,'/ra_sim/mision_estado',self.on_mission,10)
        prefix='/ra_sim/manual/' if self.mission_enabled else '/ra_sim/'
        self.cmd=self.create_publisher(Twist,prefix+'cmd_vel',10)
        self.qpubs=[self.create_publisher(String,prefix+f'q{i}_cmd',10) for i in range(1,5)]
        self.qpub=self.qpubs[0]
        self.gripper_pub=self.create_publisher(String,prefix+'garra_cmd',10)
        self.create_subscription(String,'/ra_sim/garra_estado',self.on_gripper,10)
        self.transfer_pub=self.create_publisher(String,prefix+'tubo_movimiento_cmd',10)
        self.create_subscription(String,'/ra_sim/tubo_movimiento_estado',self.on_transfer,10)
        self.create_subscription(String,'/ra_sim/tubo_pose',self.on_tube_pose,10)
        self.take_pub=self.create_publisher(String,prefix+'toma_cmd',10)
        self.create_subscription(String,'/ra_sim/toma_estado',self.on_take,10)
        self.create_subscription(Odometry,'/ra_sim/odom',self.on_odom,10)
        self.arm_subs=[self.create_subscription(String,f'/ra_sim/q{i}_estado',lambda m, j=i-1:self.on_arm(j,m),10) for i in range(1,5)]
        self.create_subscription(String,'/ra_sim/wheels_raw',self.on_wheels,10)
    def on_mode(self,m):
        values=m.data.split(',',1)
        if len(values)!=2 or values[0] not in ('DETENIDO','MANUAL','AUTO') or not values[1]: return
        self.mode=tuple(values); self.times['mode']=time.monotonic()
    def on_mission(self,m):
        values=m.data.split(',',2)
        if len(values)!=3 or not all(values): return
        self.mission=tuple(values); self.times['mission']=time.monotonic()
    def state_fresh(self,key): return time.monotonic()-self.times.get(key,-1e10)<FRESH
    def manual_allowed(self):
        return not self.mission_enabled or (self.state_fresh('mode') and self.state_fresh('mission') and self.mode is not None and self.mode[0]=='MANUAL')
    def command_mode(self,command): self.mode_pub.publish(String(data=command))
    def command_mission(self,command): self.mission_pub.publish(String(data=command))
    def on_odom(self,m): self.odom=m; self.times['odom']=time.monotonic()
    def on_arm(self,index,m):
        try: values=[float(x) for x in m.data.split(',')]
        except ValueError: return
        if len(values)!=5 or not all(math.isfinite(x) for x in values): return
        self.arm[index]=values[2:5]; self.times[f'q{index+1}']=time.monotonic()
        if index==0: self.q1=self.arm[0]
    def on_q1(self,m): self.on_arm(0,m)
    def on_wheels(self,m):
        try: values=[float(x) for x in m.data.split(',')]
        except ValueError: return
        if len(values)!=13 or not all(math.isfinite(x) for x in values): return
        self.wheels=values[3:10:2]; self.times['ruedas']=time.monotonic()
    def on_gripper(self,m):
        values=m.data.split(',')
        if len(values)!=6 or values[2]!='1' or values[3] not in ('abierta','cerrada','moviendo','detenida') or values[4] not in ('libre','sujeto','entregado','fallo'): return
        try: sec,nsec=int(values[0]),int(values[1])
        except ValueError: return
        if sec<0 or not 0<=nsec<1000000000 or not values[5]: return
        self.gripper=(values[3],values[4],values[5]); self.times['garra']=time.monotonic()
    def gripper_fresh(self): return self.gripper is not None and time.monotonic()-self.times.get('garra',-1e10)<FRESH
    def on_transfer(self,m):
        values=m.data.split(',')
        if len(values)!=4 or values[2] not in ('lista','elevando','viaje','bajando','toma','error') or not values[3]: return
        try: sec,nsec=int(values[0]),int(values[1])
        except ValueError: return
        if sec<0 or not 0<=nsec<1000000000: return
        self.transfer=(values[2],values[3]); self.times['transfer']=time.monotonic()
    def transfer_fresh(self): return self.transfer is not None and time.monotonic()-self.times.get('transfer',-1e10)<FRESH
    def on_tube_pose(self,m):
        try: values=[float(x) for x in m.data.split(',')]
        except ValueError: return
        if len(values)!=6 or not all(math.isfinite(x) for x in values) or not -1.001<=values[5]<=1.001: return
        self.tube_pose=values[2:]; self.times['tube_pose']=time.monotonic()
    def tube_pose_fresh(self): return self.tube_pose is not None and time.monotonic()-self.times.get('tube_pose',-1e10)<FRESH
    def on_take(self,m):
        values=m.data.split(',')
        if len(values)!=4 or values[2] not in ('inactiva','lista','calculando','calculada','aproximando','descendiendo','listo','cancelada','error') or not values[3]: return
        try: sec,nsec=int(values[0]),int(values[1])
        except ValueError: return
        if sec<0 or not 0<=nsec<1000000000: return
        self.take=(values[2],values[3]); self.times['take']=time.monotonic()
    def take_fresh(self): return self.take is not None and time.monotonic()-self.times.get('take',-1e10)<FRESH
    def fresh(self): return all(time.monotonic()-self.times.get(k,-1e10)<FRESH for k in ('odom','ruedas','q1','q2','q3','q4')) and (not self.gripper_required or (self.gripper_fresh() and self.transfer_fresh() and self.take_fresh()))
    def arm_settled(self):
        return self.fresh() and all(abs(q[0]-q[2])<.03 and abs(q[1])<.05 for q in self.arm) and (not self.gripper_fresh() or self.gripper[0]!='moviendo')
    def stopped(self):
        if not self.fresh(): return False
        v=self.odom.twist.twist.linear; w=self.odom.twist.twist.angular
        return (math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z)<.015 and
                math.sqrt(w.x*w.x+w.y*w.y+w.z*w.z)<.05 and
                max(abs(x) for x in self.wheels)<.5)
    def send(self,v=0.,w=0.):
        m=Twist(); m.linear.x=v; m.angular.z=w; self.cmd.publish(m)
    def move_joint(self,index,value):
        m=String(); m.data=str(value); self.qpubs[index].publish(m)
    def move_q1(self,value): self.move_joint(0,value)
    def command_gripper(self,command):
        m=String(); m.data=command; self.gripper_pub.publish(m)
    def command_transfer(self,command):
        m=String(); m.data=command; self.transfer_pub.publish(m)
    def command_take(self,command):
        m=String(); m.data=command; self.take_pub.publish(m)

class Plot(QtWidgets.QWidget):
    def __init__(self): super().__init__(); self.data=deque(maxlen=200); self.setMinimumHeight(140)
    def append(self,v,q): self.data.append((v,q)); self.update()
    def paintEvent(self,event):
        p=QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.fillRect(self.rect(),QtGui.QColor('#101d28')); w=self.width(); h=self.height()
        p.setPen(QtGui.QPen(QtGui.QColor('#3a4d5b'),1)); p.drawLine(12,h//2,w-12,h//2)
        if len(self.data)<2: return
        for i,color,scale in [(0,'#55d7b5',.35),(1,'#f4bd65',1.57)]:
            poly=QtGui.QPolygonF()
            for n,pair in enumerate(self.data):
                poly.append(QtCore.QPointF(12+n*(w-24)/199, h/2-max(-1,min(1,pair[i]/scale))*(h/2-12)))
            p.setPen(QtGui.QPen(QtGui.QColor(color),2)); p.drawPolyline(poly)

class Panel(QtWidgets.QMainWindow):
    def __init__(self,ros, log_path=None):
        super().__init__(); self.ros=ros; self.active=None; self.active_key=None; self.pending=None; self.gripper_pending=None; self.transfer_pending=None; self.take_pending=None; self.last_log=0.; self.last_plot=0.; self.was_connected=False
        if log_path is None:
            fd,log_path=tempfile.mkstemp(prefix='ra_panel_sim_',suffix='.csv'); os.close(fd)
        self.log_path=log_path; self.logfile=open(log_path,'w',newline='',encoding='utf-8'); self.writer=csv.writer(self.logfile)
        self.writer.writerow(['monotono','conectado','consigna_v','consigna_w','v_medida','w_medida']+[f'q{i}_{campo}' for i in range(1,5) for campo in ('medida','velocidad','consigna')]+['pinza','tubo','resultado_pinza','fase_tubo','resultado_movimiento','fase_toma','resultado_toma','tubo_x_m','tubo_y_m','tubo_z_m','tubo_cos_inclinacion'])
        self.setWindowTitle('Panel de control · SIMULACIÓN'); self.resize(900,720)
        root=QtWidgets.QWidget(); self.setCentralWidget(root); layout=QtWidgets.QVBoxLayout(root); layout.setContentsMargins(28,24,28,24); layout.setSpacing(16)
        title=QtWidgets.QLabel('CONTROL DE MISIÓN' if self.ros.mission_enabled else 'CONTROL MANUAL'); title.setObjectName('title'); layout.addWidget(title)
        sub=QtWidgets.QLabel('SIMULACIÓN  ·  CoppeliaSim / ROS 2'); sub.setObjectName('simulation'); layout.addWidget(sub)
        self.status=QtWidgets.QLabel('Sin conexión'); self.status.setObjectName('status'); layout.addWidget(self.status)
        if self.ros.mission_enabled:
            mission_group=QtWidgets.QGroupBox('Misión · simulación'); mission_layout=QtWidgets.QVBoxLayout(mission_group)
            self.mode_status=QtWidgets.QLabel('Modo: sin datos'); self.mode_status.setWordWrap(True); mission_layout.addWidget(self.mode_status)
            self.mission_status=QtWidgets.QLabel('Misión: sin datos'); self.mission_status.setWordWrap(True); mission_layout.addWidget(self.mission_status)
            mission_buttons=QtWidgets.QHBoxLayout()
            for label,handler in [('MANUAL',lambda:self.select_mode('MANUAL')),('AUTO',lambda:self.select_mode('AUTO')),('Iniciar misión',self.start_mission),('PARAR misión',self.stop_all),('Solicitar reinicio',self.reset_mission)]:
                button=QtWidgets.QPushButton(label); button.clicked.connect(handler); mission_buttons.addWidget(button)
            mission_layout.addLayout(mission_buttons); layout.addWidget(mission_group)
        group=QtWidgets.QGroupBox('Base móvil · mantener pulsado'); grid=QtWidgets.QGridLayout(group)
        self.buttons={}
        for key,label,row,col in [('avance','▲  Avance',0,1),('izquierda','◀  Izquierda',1,0),('derecha','Derecha  ▶',1,2),('retroceso','▼  Retroceso',2,1)]:
            b=QtWidgets.QPushButton(label); b.setMinimumHeight(54); b.setFocusPolicy(QtCore.Qt.NoFocus)
            b.pressed.connect(lambda k=key:self.start_move(k)); b.released.connect(self.stop_move); grid.addWidget(b,row,col); self.buttons[key]=b
        self.stop=QtWidgets.QPushButton('PARAR'); self.stop.setMinimumHeight(54); self.stop.clicked.connect(self.stop_all); grid.addWidget(self.stop,1,1)
        layout.addWidget(group)
        hint=QtWidgets.QLabel('Flechas del teclado o botones. Al soltar, perder foco o conexión se ordena parar.'); hint.setWordWrap(True); layout.addWidget(hint)
        self.measures=QtWidgets.QLabel('Velocidad medida: —     Giro medido: —'); self.measures.setObjectName('measure'); layout.addWidget(self.measures)
        self.command=QtWidgets.QLabel('Consigna: 0,00 m/s · 0,00 rad/s'); layout.addWidget(self.command)
        arm=QtWidgets.QGroupBox('Brazo · una articulación a la vez, base detenida'); armrow=QtWidgets.QGridLayout(arm)
        self.positions=[]; self.qspins=[]; self.qbuttons=[]
        for i,name in enumerate(JOINTS):
            armrow.addWidget(QtWidgets.QLabel(name),i,0)
            position=QtWidgets.QLabel('Medida: —    Aceptada: —'); armrow.addWidget(position,i,1); self.positions.append(position)
            spin=QtWidgets.QDoubleSpinBox(); spin.setRange(-1.57,1.57); spin.setSingleStep(.05); spin.setDecimals(2); spin.setSuffix(' rad'); armrow.addWidget(spin,i,2); self.qspins.append(spin)
            button=QtWidgets.QPushButton('Enviar'); button.clicked.connect(lambda checked=False,j=i:self.request_joint(j)); armrow.addWidget(button,i,3); self.qbuttons.append(button)
        self.position=self.positions[0]; self.qspin=self.qspins[0]; self.qbutton=self.qbuttons[0]; layout.addWidget(arm)
        take=QtWidgets.QGroupBox('Posicionamiento para toma · cinemática inversa'); takerow=QtWidgets.QHBoxLayout(take)
        self.take_status=QtWidgets.QLabel('Posición de toma: no disponible'); takerow.addWidget(self.take_status,1)
        self.take_button=QtWidgets.QPushButton('Preparar toma'); self.take_button.clicked.connect(self.request_take); takerow.addWidget(self.take_button)
        layout.addWidget(take)
        grip=QtWidgets.QGroupBox('Pinza · solo en simulación'); griprow=QtWidgets.QHBoxLayout(grip)
        self.gripper_status=QtWidgets.QLabel('No disponible'); griprow.addWidget(self.gripper_status,1)
        self.gripper_open=QtWidgets.QPushButton('Abrir'); self.gripper_open.clicked.connect(lambda:self.request_gripper('abrir')); griprow.addWidget(self.gripper_open)
        self.gripper_close=QtWidgets.QPushButton('Cerrar'); self.gripper_close.clicked.connect(lambda:self.request_gripper('cerrar')); griprow.addWidget(self.gripper_close); layout.addWidget(grip)
        self.transfer_status=QtWidgets.QLabel('Movimiento del tubo: no disponible'); layout.addWidget(self.transfer_status)
        self.tube_status=QtWidgets.QLabel('Posición del tubo: no disponible'); layout.addWidget(self.tube_status)
        transferrow=QtWidgets.QHBoxLayout()
        self.lift_button=QtWidgets.QPushButton('Elevar tubo'); self.lift_button.clicked.connect(lambda:self.request_transfer('elevar')); transferrow.addWidget(self.lift_button)
        self.lower_button=QtWidgets.QPushButton('Bajar tubo en B'); self.lower_button.clicked.connect(lambda:self.request_transfer('bajar')); transferrow.addWidget(self.lower_button); layout.addLayout(transferrow)
        layout.addWidget(QtWidgets.QLabel('Historial · velocidad lineal (verde) y cintura (ámbar)'))
        self.plot=Plot(); layout.addWidget(self.plot,1)
        self.info=QtWidgets.QLabel('Registro: '+str(log_path)); self.info.setWordWrap(True); layout.addWidget(self.info)
        self.setStyleSheet("""QWidget{background:#101923;color:#eef4f6;font-size:14px} QLabel#title{font-size:23px;font-weight:700;letter-spacing:2px} QLabel#simulation{color:#70d9bd;font-weight:700} QLabel#status{color:#f2c16f;font-weight:600} QLabel#measure{font-size:17px;font-weight:600} QGroupBox{border:1px solid #344a57;border-radius:9px;margin-top:10px;padding-top:14px;font-weight:600} QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 5px} QPushButton{background:#273e4c;border:1px solid #456171;border-radius:7px;padding:8px;font-weight:600} QPushButton:hover{background:#345363} QPushButton:pressed{background:#217c6c} QPushButton:disabled{color:#72818a;background:#18262d} QDoubleSpinBox{background:#1c303c;border:1px solid #456171;border-radius:5px;padding:6px} """)
        self.timer=QtCore.QTimer(self); self.timer.timeout.connect(self.update_cycle); self.timer.start(50)
        QtWidgets.QApplication.instance().installEventFilter(self)
        self.update_cycle()
    def select_mode(self,mode):
        self.stop_move()
        self.pending=None; self.gripper_pending=None; self.transfer_pending=None; self.take_pending=None
        self.ros.command_mode(mode)
        self.info.setText('Modo '+mode+' solicitado; espere el estado del mux.')
    def start_mission(self):
        self.ros.command_mission('INICIAR')
        self.info.setText('Inicio solicitado; consulte el estado y motivo de la misión.')
    def reset_mission(self):
        self.ros.command_mission('REINICIO')
        self.info.setText('Reinicio solicitado: es necesario reiniciar la escena y el proceso coordinador.')
    def stop_move(self):
        self.active=None; self.active_key=None; self.ros.send()
    def stop_all(self):
        self.stop_move()
        if self.ros.mission_enabled:
            self.ros.command_mode('PARAR'); self.ros.command_mission('PARAR')
        if self.ros.transfer_fresh(): self.ros.command_transfer('detener')
        if self.ros.take_fresh(): self.ros.command_take('cancelar')
    def start_move(self,direction):
        if not self.ros.manual_allowed() or self.active or not self.ros.fresh() or self.pending is not None or self.gripper_pending is not None or self.transfer_pending is not None: return
        if not self.ros.arm_settled(): return
        if self.ros.gripper_fresh() and self.ros.gripper[1]=='sujeto' and (not self.ros.transfer_fresh() or self.ros.transfer[0]!='viaje'): return
        self.active=direction; self.ros.send(*DIRECTIONS[direction])
    def request_joint(self,index):
        if not self.ros.manual_allowed() or self.active or self.pending is not None or self.gripper_pending is not None or self.transfer_pending is not None or (self.ros.gripper_fresh() and self.ros.gripper[1]=='sujeto') or not self.ros.stopped() or not self.ros.arm_settled():
            self.info.setText('Espere a que la base y el brazo estén detenidos.'); return
        val=self.qspins[index].value()
        if not math.isfinite(val) or abs(val)>1.57: return
        self.pending=(index,val,time.monotonic()); self.ros.send(); self.ros.move_joint(index,val)
        self.info.setText('Consigna enviada; espere la confirmación de CoppeliaSim. Registro: '+str(self.log_path))
    def request_q1(self): self.request_joint(0)
    def request_gripper(self,command):
        if not self.ros.manual_allowed() or command not in ('abrir','cerrar') or self.active or self.pending is not None or self.gripper_pending is not None or self.transfer_pending is not None or not self.ros.gripper_fresh() or not self.ros.stopped() or not self.ros.arm_settled(): return
        self.gripper_pending=(command,time.monotonic()); self.ros.send(); self.ros.command_gripper(command)
        self.info.setText('Orden de pinza enviada; espere el resultado. Registro: '+str(self.log_path))
    def request_transfer(self,command):
        if not self.ros.manual_allowed() or command not in ('elevar','bajar') or self.active or self.pending is not None or self.gripper_pending is not None or self.transfer_pending is not None or not self.ros.gripper_fresh() or self.ros.gripper[1]!='sujeto' or not self.ros.transfer_fresh() or not self.ros.stopped() or not self.ros.arm_settled(): return
        self.transfer_pending=(command,time.monotonic()); self.ros.send(); self.ros.command_transfer(command)
        self.info.setText('Movimiento solicitado; espere el resultado. Registro: '+str(self.log_path))
    def request_take(self):
        if not self.ros.manual_allowed() or self.active or self.pending is not None or self.gripper_pending is not None or self.transfer_pending is not None or self.take_pending is not None or not self.ros.gripper_fresh() or self.ros.gripper[0]!='abierta' or self.ros.gripper[1]!='libre' or not self.ros.take_fresh() or not self.ros.stopped() or not self.ros.arm_settled(): return
        self.take_pending=time.monotonic(); self.ros.send(); self.ros.command_take('preparar')
        self.info.setText('Calculando y preparando la toma desde la pose del carro y del tubo. Registro: '+str(self.log_path))
    def eventFilter(self,obj,event):
        if event.type() in (QtCore.QEvent.ApplicationDeactivate,QtCore.QEvent.WindowDeactivate): self.stop_move()
        if event.type() in (QtCore.QEvent.KeyPress,QtCore.QEvent.KeyRelease) and self.isActiveWindow():
            mapping={QtCore.Qt.Key_Up:'avance',QtCore.Qt.Key_Down:'retroceso',QtCore.Qt.Key_Left:'izquierda',QtCore.Qt.Key_Right:'derecha'}
            if event.key() in mapping:
                if event.isAutoRepeat(): return True
                if event.type()==QtCore.QEvent.KeyPress and self.active_key is None:
                    self.start_move(mapping[event.key()]); self.active_key=event.key() if self.active else None
                elif event.type()==QtCore.QEvent.KeyRelease and event.key()==self.active_key: self.stop_move()
                return True
            if event.key()==QtCore.Qt.Key_Space and event.type()==QtCore.QEvent.KeyPress: self.stop_all(); return True
        return super().eventFilter(obj,event)
    def update_cycle(self):
        for _ in range(20): rclpy.spin_once(self.ros,timeout_sec=0)
        connected=self.ros.fresh()
        if self.ros.mission_enabled:
            for key,label,values in [('mode',self.mode_status,self.ros.mode),('mission',self.mission_status,self.ros.mission)]:
                name='Modo' if key=='mode' else 'Misión'
                age=time.monotonic()-self.ros.times.get(key,-1e10)
                if values is None: label.setText(name+': sin datos')
                else: label.setText(name+': '+' · '.join(values).replace('_',' ')+f' · {"reciente" if self.ros.state_fresh(key) else "obsoleto"} ({age:.1f} s)')
            if not self.ros.manual_allowed():
                if self.active: self.stop_move()
                self.pending=None; self.gripper_pending=None; self.transfer_pending=None; self.take_pending=None
        if not connected and (self.active or self.was_connected): self.stop_move(); self.pending=None; self.gripper_pending=None; self.transfer_pending=None; self.take_pending=None
        self.was_connected=connected
        if self.pending and connected:
            index,target,started=self.pending
            if abs(self.ros.arm[index][2]-target)<.005: self.pending=None
            elif time.monotonic()-started>2:
                self.pending=None; self.info.setText('CoppeliaSim no confirmó la consigna articular. Registro: '+str(self.log_path))
        if self.gripper_pending and self.ros.gripper_fresh():
            command,started=self.gripper_pending
            position,obj,reason=self.ros.gripper
            if reason!='ninguna' and self.ros.times.get('garra',0)>started:
                self.gripper_pending=None; self.info.setText('Orden de pinza: '+reason.replace('_',' ')+'. Registro: '+str(self.log_path))
            elif position==('abierta' if command=='abrir' else 'cerrada') and self.ros.times.get('garra',0)>started:
                self.gripper_pending=None
            elif time.monotonic()-started>4:
                self.gripper_pending=None; self.info.setText('Sin confirmación de la pinza. Registro: '+str(self.log_path))
        elif self.gripper_pending and time.monotonic()-self.gripper_pending[1]>4:
            self.gripper_pending=None; self.info.setText('Sin datos recientes de la pinza. Registro: '+str(self.log_path))
        if self.transfer_pending and self.ros.transfer_fresh():
            command,started=self.transfer_pending; phase,reason=self.ros.transfer
            if self.ros.times.get('transfer',0)>started and (phase=='error' or (reason!='ninguna' and phase not in ('elevando','bajando'))):
                self.transfer_pending=None; self.info.setText('Movimiento del tubo: '+reason.replace('_',' ')+'. Registro: '+str(self.log_path))
            elif self.ros.times.get('transfer',0)>started and phase==('viaje' if command=='elevar' else 'toma'):
                self.transfer_pending=None
            elif time.monotonic()-started>12:
                self.transfer_pending=None; self.info.setText('Sin confirmación del movimiento. Registro: '+str(self.log_path))
        elif self.transfer_pending and time.monotonic()-self.transfer_pending[1]>12:
            self.transfer_pending=None; self.info.setText('Sin datos del movimiento. Registro: '+str(self.log_path))
        if self.take_pending is not None:
            if self.ros.take_fresh() and self.ros.times.get('take',0)>self.take_pending:
                phase,reason=self.ros.take
                if phase in ('listo','error','cancelada'):
                    self.take_pending=None
                    if phase=='listo': self.info.setText('Brazo listo en toma; compruebe la pinza y pulse Cerrar.')
                    else: self.info.setText('Preparación de toma: '+reason.replace('_',' ')+'. Registro: '+str(self.log_path))
            elif time.monotonic()-self.take_pending>30:
                self.take_pending=None; self.info.setText('Sin confirmación de la preparación de toma. Registro: '+str(self.log_path))
        if self.active and connected: self.ros.send(*DIRECTIONS[self.active])
        elif not self.active: self.ros.send()
        self.status.setText('●  Conectado · datos recientes' if connected else '●  Desconectado · sin datos recientes')
        self.status.setStyleSheet('color:#70d9bd' if connected else 'color:#f2c16f')
        settled=connected and self.ros.manual_allowed() and self.pending is None and self.gripper_pending is None and self.transfer_pending is None and self.take_pending is None and self.ros.arm_settled()
        held=self.ros.gripper_fresh() and self.ros.gripper[1]=='sujeto'
        can_drive=not held or (self.ros.transfer_fresh() and self.ros.transfer[0]=='viaje')
        for button in self.buttons.values(): button.setEnabled(bool(settled and can_drive and (not self.active or button is self.buttons[self.active])))
        for button in self.qbuttons: button.setEnabled(bool(settled and not held and not self.active and self.ros.stopped()))
        grip_ok=bool(settled and not self.active and self.ros.stopped() and self.ros.gripper_fresh())
        self.gripper_open.setEnabled(grip_ok); self.gripper_close.setEnabled(grip_ok)
        if self.ros.gripper_fresh():
            position,obj,reason=self.ros.gripper
            self.gripper_status.setText(f'Pinza: {position} · Tubo: {obj} · Estado: {reason.replace("_"," ")}')
        else: self.gripper_status.setText('No disponible o sin datos recientes')
        transfer_ok=bool(settled and held and not self.active and self.ros.stopped() and self.ros.transfer_fresh())
        self.lift_button.setEnabled(transfer_ok and self.ros.transfer[0] in ('lista','toma')); self.lower_button.setEnabled(transfer_ok and self.ros.transfer[0]=='viaje')
        self.transfer_status.setText('Movimiento del tubo: '+(' · '.join(self.ros.transfer).replace('_',' ') if self.ros.transfer_fresh() else 'no disponible'))
        if self.ros.take_fresh():
            phase,reason=self.ros.take
            self.take_status.setText('Preparación de toma: '+phase+(' · '+reason.replace('_',' ') if reason!='ninguna' else ''))
        else: self.take_status.setText('Posición de toma: no disponible o sin datos recientes')
        take_ok=bool(settled and not held and self.ros.gripper_fresh() and self.ros.gripper[0]=='abierta' and self.ros.gripper[1]=='libre' and self.ros.take_fresh() and self.ros.stopped())
        self.take_button.setEnabled(take_ok and self.ros.take[0] not in ('calculando','aproximando','descendiendo'))
        if self.ros.tube_pose_fresh():
            x,y,z,vertical=self.ros.tube_pose
            tilt=math.degrees(math.acos(max(-1.,min(1.,vertical))))
            self.tube_status.setText(f'Tubo [m]: {x:+.3f}, {y:+.3f}, {z:+.3f} · Inclinación: {tilt:.1f}°')
        else: self.tube_status.setText('Posición del tubo: no disponible')
        if connected:
            v=self.ros.odom.twist.twist.linear.x; w=self.ros.odom.twist.twist.angular.z; q,qd,qr=self.ros.q1
            self.measures.setText(f'Velocidad medida: {v:+.3f} m/s     Giro medido: {w:+.3f} rad/s')
            for label,values in zip(self.positions,self.ros.arm): label.setText(f'Medida: {values[0]:+.3f} rad    Aceptada: {values[2]:+.3f} rad')
            if time.monotonic()-self.last_plot>.1: self.plot.append(v,q); self.last_plot=time.monotonic()
        else:
            v=w=q=qd=qr=''; self.measures.setText('Velocidad medida: —     Giro medido: —')
            for label in self.positions: label.setText('Medida: —    Aceptada: —')
        cv,cw=DIRECTIONS[self.active] if self.active else (0.,0.)
        self.command.setText(f'Consigna: {cv:+.2f} m/s · {cw:+.2f} rad/s')
        if time.monotonic()-self.last_log>.1:
            arm_values=[value for values in self.ros.arm for value in values] if connected else ['']*12
            self.writer.writerow([time.monotonic(),int(connected),cv,cw,v,w]+arm_values+list(self.ros.gripper if self.ros.gripper_fresh() else ('','',''))+list(self.ros.transfer if self.ros.transfer_fresh() else ('',''))+list(self.ros.take if self.ros.take_fresh() else ('',''))+list(self.ros.tube_pose if self.ros.tube_pose_fresh() else ('','','',''))); self.logfile.flush(); self.last_log=time.monotonic()
    def closeEvent(self,event):
        self.timer.stop(); (self.stop_move() if self.ros.mission_enabled else self.stop_all()); self.logfile.close(); super().closeEvent(event)

def main():
    rclpy.init(); app=QtWidgets.QApplication(sys.argv); ros=Ros(); panel=Panel(ros); panel.show()
    try: code=app.exec_()
    finally:
        ros.send(); ros.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
    return code
if __name__=='__main__': sys.exit(main())
