#!/usr/bin/env python3
"""Verifica un bag corto con mensajes de muestra y cierre mediante SIGINT."""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from std_msgs.msg import String
import rosbag2_py

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='ra_verificar_bag_') as temp:
    env = dict(os.environ, ROS_DOMAIN_ID='117', ROS_LOCALHOST_ONLY='1')
    recorder = subprocess.Popen(['bash', str(here / 'grabar_ensayo.sh'), temp],
                                env=env, start_new_session=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    os.environ.update(ROS_DOMAIN_ID='117', ROS_LOCALHOST_ONLY='1')
    rclpy.init(); node = Node('ra_verificar_registro')
    scan = node.create_publisher(LaserScan, '/ra_sim/scan', 10)
    odom = node.create_publisher(Odometry, '/ra_sim/odom', 10)
    mission = node.create_publisher(String, '/ra_sim/mision_estado', 10)
    try:
        start=time.monotonic()
        while time.monotonic()-start < 7:
            scan.publish(LaserScan()); odom.publish(Odometry())
            mission.publish(String(data='INACTIVO,espera,ninguna'))
            rclpy.spin_once(node, timeout_sec=.1)
        os.killpg(recorder.pid, signal.SIGINT)
        output, _ = recorder.communicate(timeout=20)
        print(output, end='')
        dirs = list(Path(temp).glob('ensayo_*/bag'))
        if len(dirs) != 1 or not (dirs[0] / 'metadata.yaml').is_file():
            raise RuntimeError('bag no cerrado o sin metadatos')
        reader=rosbag2_py.SequentialReader()
        reader.open(rosbag2_py.StorageOptions(uri=str(dirs[0]), storage_id='sqlite3'),
                    rosbag2_py.ConverterOptions('', ''))
        seen=set()
        while reader.has_next():
            topic, _, _ = reader.read_next(); seen.add(topic)
        required={'/ra_sim/scan','/ra_sim/odom','/ra_sim/mision_estado'}
        if not required.issubset(seen): raise RuntimeError('faltan mensajes: '+str(required-seen))
        print('OK bag cerrado, legible y con scan, odometría y estado de misión', flush=True)
    finally:
        if recorder.poll() is None:
            os.killpg(recorder.pid, signal.SIGINT)
            recorder.wait(timeout=20)
        node.destroy_node(); rclpy.shutdown()
