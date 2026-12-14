#!/usr/bin/env python3
"""Distancia radial de ambas mallas a un cilindro vertical ideal, en marco muñeca.

Recorta cada triángulo a la altura del tubo y mide su proyección al eje. La
holgura es geométrica estática de STL; no valida trayectoria ni otras piezas.
"""
import math
from pathlib import Path
import struct

MESHES = Path(__file__).resolve().parents[2] / 'brazo_4gdl_description' / 'meshes'
RADIUS = .008
CENTER = (0., -.0095)


def clip(poly, z, keep_above):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ina = (a[2] >= z) if keep_above else (a[2] <= z)
        inb = (b[2] >= z) if keep_above else (b[2] <= z)
        if ina:
            result.append(a)
        if ina != inb:
            t = (z-a[2])/(b[2]-a[2])
            result.append(tuple(a[i]+t*(b[i]-a[i]) for i in range(3)))
    return result


def radial(poly):
    pts = [(p[0]-CENTER[0], p[1]-CENTER[1]) for p in poly]
    cross = [a[0]*b[1]-a[1]*b[0] for a,b in zip(pts, pts[1:]+pts[:1])]
    if len(pts) >= 3 and (all(x >= -1e-15 for x in cross) or all(x <= 1e-15 for x in cross)):
        return 0.
    best = math.inf
    for a,b in zip(pts, pts[1:]+pts[:1]):
        dx,dy = b[0]-a[0],b[1]-a[1]
        norm = dx*dx+dy*dy
        t = max(0., min(1., -(a[0]*dx+a[1]*dy)/norm)) if norm else 0.
        best = min(best, math.hypot(a[0]+t*dx, a[1]+t*dy))
    return best


def clearance(name, pivot, angle, upper_z):
    data = (MESHES/name).read_bytes()
    count, = struct.unpack_from('<I', data, 80)
    if len(data) != 84+50*count:
        raise ValueError(f'STL binario inválido: {name}')
    c,s = math.cos(angle),math.sin(angle)
    result = math.inf
    for i in range(count):
        vertices = [struct.unpack_from('<3f', data, 84+50*i+12+12*j) for j in range(3)]
        poly = [(pivot+c*x+s*z, y, .080-s*x+c*z) for x,y,z in vertices]
        # TCP a 19.5 mm sobre centro; eje local de muñeca apunta hacia abajo.
        poly = clip(clip(poly, .100, True), upper_z, False)
        if poly:
            result = min(result, radial(poly)-RADIUS)
    return result


for angle, upper_z in ((39, .229), (12, .189)):
    print(f'Ángulo dedo A: {-angle}°; límite superior local {upper_z*1000:.0f} mm; holguras radiales, mm:')
    for kind in ('blanco', 'colision'):
        for finger,pivot,sign in (('dedo_A_motor',-.01005,-1),('dedo_B_libre',.01005,1)):
            value = clearance(f'{finger}_{kind}.stl',pivot, math.radians(sign*angle), upper_z)
            print(f'  {finger} {kind}: {1000*value:.3f}')
print('Valor negativo indica intersección ideal; falta validar la trayectoria completa en simulación.')
