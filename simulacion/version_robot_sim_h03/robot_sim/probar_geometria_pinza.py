#!/usr/bin/env python3
"""Seccion de STL y configuracion Lua efectiva; no comprueba contacto 3D."""
import math
import re
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
lua = (here / 'carro_h03_ros_mision.lua').read_text(encoding='utf-8')
num = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'

def vector(name):
    m = re.search(r'\b' + name + r'\s*=\s*\{([^{}]+)\}', lua)
    assert m, f'{name} no encontrado como vector literal'
    values = [float(x.strip()) for x in m[1].split(',')]
    assert len(values) == 3
    return np.array(values)

block = re.search(r'M_HOME\s*=\s*\{(.*?)\}\s*\n', lua, re.S)
assert block, 'M_HOME no encontrado'
rows = re.findall(r'\{([^{}]+)\}', block[1])
assert len(rows) == 4
matrix = np.array([[float(v.strip()) for v in row.split(',')] for row in rows])
assert matrix.shape == (4, 4)
tcp, u, w = matrix[:3, 3], matrix[:3, 0], matrix[:3, 2]
assert abs(np.linalg.norm(u) - 1) < 1e-5 and abs(np.linalg.norm(w) - 1) < 1e-5
v = np.cross(w, u)
assert np.allclose(matrix[:3, 1], v, atol=1e-5), 'ejes TCP no ortogonales'

axes = re.search(r'EJES\s*=\s*\{(.*?)\n\}', lua, re.S)
assert axes, 'EJES no encontrados'
ws = re.findall(r'w\s*=\s*\{([^{}]+)\}', axes[1])
assert len(ws) == 4
pivot_axis = np.array([float(x.strip()) for x in ws[3].split(',')])
assert np.allclose(pivot_axis, u, atol=1e-5), 'eje de pivotes y TCP no coinciden'
assert "matriz_marco(PIV_A, EJES[4].w)" in lua and "matriz_marco(PIV_B, EJES[4].w)" in lua
assert re.search(r'setObjectOrientation\(H\.dedo_A,\s*H\.marco,\s*\{0,\s*0,\s*-math\.rad\(ap\)\}', lua)
assert re.search(r'setObjectOrientation\(H\.dedo_B,\s*H\.marco,\s*\{0,\s*0,\s*math\.rad\(ap\)\}', lua)

pivot_a, pivot_b = vector('PIV_A'), vector('PIV_B')
m = re.search(r'AP_ABIERTA,\s*AP_TUBO\s*=\s*(' + num + r'),\s*(' + num + r')', lua)
assert m; angle = float(m[2])
m = re.search(r'TUBO_D,\s*TUBO_H\s*=\s*(' + num + r'),\s*(' + num + r')', lua)
assert m; diameter = float(m[1])
m = re.search(r'sim\.importShape\(4,\s*CARPETA\s*\.\.\s*nombre\s*\.\.\s*[\'"]\.stl[\'"],\s*0,\s*' + num + r',\s*(' + num + r')\)', lua)
assert m, 'escala de importacion no encontrada como literal'
scale = float(m[1])
dtype = np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')])

def section(name, pivot, degrees, origin):
    data = (here / f'dedo_{name}.stl').read_bytes()
    triangles = np.frombuffer(data, dtype=dtype, offset=84)['vertices'].astype(float) * scale
    angle_rad = math.radians(degrees)
    delta = triangles - pivot
    rotated = (pivot + delta * math.cos(angle_rad) + np.cross(pivot_axis, delta) * math.sin(angle_rad)
        + np.einsum('ijk,k->ij', delta, pivot_axis)[:, :, None] * pivot_axis * (1 - math.cos(angle_rad)))
    points = []
    for triangle in rotated:
        for i in range(3):
            x, y = triangle[i], triangle[(i + 1) % 3]
            dx, dy = np.dot(x-origin, w), np.dot(y-origin, w)
            if dx * dy < 0:
                points.append(x + (y-x) * (-dx) / (dy-dx))
    assert points, f'seccion vacia dedo {name}'
    points = np.array(points) - origin
    return points @ u, points @ v

def evaluate(origin, degrees):
    au, av = section('A', pivot_a, -degrees, origin)
    bu, bv = section('B', pivot_b, degrees, origin)
    centered = au.min() <= 0 <= au.max() and bu.min() <= 0 <= bu.max()
    gap = bv.min() - av.max()
    return centered, gap

centered, gap = evaluate(tcp, angle)
assert centered, 'TCP fuera de la zona de ambas secciones'
assert diameter <= gap <= diameter + 0.0002, f'brecha inesperada: {gap*1000:.3f} mm'
# Negativos derivados de la configuracion actual: desplazar TCP fuera de los dedos
# y cerrar hasta provocar una brecha inferior al diametro real del tubo.
negative_center, _ = evaluate(tcp + 0.020 * u, angle)
_, negative_gap = evaluate(tcp, 6.5)
assert not negative_center, 'no detecto desplazamiento del TCP'
assert negative_gap < diameter, 'no detecto penetracion en seccion al cerrar de mas'
print(f'OK: TCP centrado; brecha={gap*1000:.3f} mm; negativos detectados')
