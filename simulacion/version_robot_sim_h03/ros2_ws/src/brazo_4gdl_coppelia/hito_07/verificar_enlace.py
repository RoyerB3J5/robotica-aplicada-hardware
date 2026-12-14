#!/usr/bin/env python3
"""Comprueba el rechazo explícito y el enlace de estabilidad coordinador/navegador."""
import sys
import time
import math
from pathlib import Path
import rclpy
from std_msgs.msg import String
pkg=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(pkg/'hito_04')); sys.path.insert(0,str(pkg/'hito_05'))
from navegacion import Navegador
from mision import Mission, TRAVEL

rclpy.init(); nav=Navegador(); mission=Mission()
try:
    nav.telemetry_ok=lambda **kwargs:(False,'brazo_no_estable_q4')
    nav.on_command(String(data='A'))
    assert (nav.state,nav.reason,nav.goal_name)==('error','brazo_no_estable_q4','A')
    assert nav.commanded==(0.,0.)
    nav.telemetry_ok=lambda **kwargs:(True,'ninguna')
    nav.publishers_unique=lambda:(True,1)
    nav.odom=(0.,0.,0.,0.,0.,0.)
    nav.on_command(String(data='B'))
    assert nav.state=='despejar'
    nav.update_motion(); assert nav.commanded[0]<0
    nav.odom=(-.061,0.,0.,0.,0.,0.); nav.update_motion()
    assert nav.state=='alinear_trayecto'
    nav.odom=(-.061,0.,-math.pi/2,0.,0.,0.); nav.update_motion()
    assert nav.state=='avanzar'
    nav.update_motion(); assert nav.commanded[0]>0
    nav.on_command(String(data='X'))
    assert nav.state=='error' and nav.reason=='comando_invalido' and nav.commanded==(0.,0.)
    mission.sent=True; mission.issued=time.monotonic()-1
    for i,v in enumerate(TRAVEL):
        msg=String(data=f'1,0,{v},0,{v}')
        for _ in range(4): mission.joint(i,msg)
    assert not mission.arm_travel()
    for i,v in enumerate(TRAVEL): mission.joint(i,String(data=f'1,0,{v},0,{v}'))
    assert mission.arm_travel()
    mission.phase='FALLO'; mission.reason='causa_original'
    mission.command(String(data='PARAR'))
    assert mission.phase=='FALLO' and mission.reason=='causa_original'
    mission.command(String(data='INICIAR'))
    assert mission.phase=='FALLO' and mission.reason=='causa_original'
    print('OK despeje, avance hacia B, rechazo, estabilidad y conservación del fallo',flush=True)
finally:
    nav.destroy_node(); mission.destroy_node(); rclpy.shutdown()
