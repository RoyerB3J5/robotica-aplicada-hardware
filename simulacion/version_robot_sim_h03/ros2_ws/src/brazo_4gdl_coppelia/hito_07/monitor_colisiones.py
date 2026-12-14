#!/usr/bin/env python3
"""Muestrea colisiones de la escena aislada; no sustituye revisión visual."""
import os
import sys
import time
sys.path.insert(0, os.path.join(os.environ['COPPELIASIM_DIR'],
                                'programming/zmqRemoteApi/clients/python/src'))
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class Monitor(Node):
    def __init__(self):
        super().__init__('ra_monitor_colisiones_h03')
        self.phase='INACTIVO'
        self.create_subscription(String,'/ra_sim/mision_estado',self.on_phase,10)
    def on_phase(self,msg): self.phase=msg.data.split(',')[0]

rclpy.init(); node=Monitor(); sim=RemoteAPIClient().require('sim')
try:
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        try:
            chassis=sim.getObject('/chasis_respondable')
            station_a=sim.getObject('/H03_Estacion_A'); station_b=sim.getObject('/H03_Estacion_B')
            tube=sim.getObject('/H03_Tubo'); break
        except Exception: rclpy.spin_once(node,timeout_sec=.1)
    else: raise RuntimeError('objetos H03 no disponibles')
    root=chassis
    while sim.getObjectParent(root)!=-1: root=sim.getObjectParent(root)
    collection=sim.createCollection(0); sim.addItemToCollection(collection,sim.handle_tree,root,0)
    # El tubo está apoyado en A al principio y después se convierte en hijo
    # del TCP. Supervisarlo por separado evita contarlo como pieza del robot.
    sim.addItemToCollection(collection,sim.handle_tree,tube,1)
    hits=set(); samples=0; seen=set(); end=time.monotonic()+240
    while time.monotonic()<end:
        rclpy.spin_once(node,timeout_sec=.04)
        phase=node.phase
        if phase in ('TOMA','VIAJE_B','ENTREGA'):
            samples+=1; seen.add(phase)
            for name,station in [('A',station_a),('B',station_b)]:
                result, pair=sim.checkCollision(collection,station)
                if result>0:
                    aliases=tuple(sim.getObjectAlias(h) for h in pair)
                    hits.add((phase,'robot_estacion_'+name,aliases))
                if phase=='VIAJE_B':
                    result, pair=sim.checkCollision(tube,station)
                    if result>0: hits.add((phase,'tubo_estacion_'+name,tuple(sim.getObjectAlias(h) for h in pair)))
        if phase in ('FINALIZADO','FALLO','DETENIDO'): break
        time.sleep(.08)
    print('MUESTRAS',samples,'FASES',sorted(seen),'ESTADO',node.phase,flush=True)
    for hit in sorted(hits): print('COLISION',hit,flush=True)
    if not samples: raise RuntimeError('no se obtuvieron muestras de trayectoria')
    if hits: raise RuntimeError('se detectaron colisiones: '+repr(hits))
    print('OK sin colisiones detectadas en las muestras consultadas',flush=True)
finally:
    node.destroy_node(); rclpy.shutdown()
