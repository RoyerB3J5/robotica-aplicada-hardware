#!/usr/bin/env python3
"""Cota vertical de mallas STL abiertas; no comprueba trayectoria ni colisiones."""
import math
from pathlib import Path
import struct

meshes = Path(__file__).resolve().parents[2] / 'brazo_4gdl_description' / 'meshes'
max_z = -math.inf
for name, pivot, angle in (('dedo_A_motor_colision.stl', -.01005, -35),
                           ('dedo_B_libre_colision.stl', .01005, 35)):
    data = (meshes / name).read_bytes()
    count, = struct.unpack_from('<I', data, 80)
    if len(data) != 84 + 50 * count:
        raise ValueError('Se esperaba STL binario: ' + name)
    theta = math.radians(angle)
    vertices = [struct.unpack_from('<3f', data, 84 + i * 50 + 12 + j * 12)
                for i in range(count) for j in range(3)]
    tip = max(.080 - math.sin(theta) * x + math.cos(theta) * z for x, y, z in vertices)
    max_z = max(max_z, tip)
    print(f'{name}: extensión local desde muñeca {tip * 1000:.3f} mm')
protrusion = max_z - .125
clearance = .0155 + .040 - protrusion - .089 / 2
print(f'protrusión bajo TCP: {protrusion * 1000:.3f} mm')
print(f'holgura vertical nominal sobre el tubo: {clearance * 1000:.3f} mm')
if clearance <= 0:
    raise RuntimeError('Sin holgura vertical nominal')
print('Solo cota nominal; verificar trayectoria, contacto y tolerancias en simulación.')
