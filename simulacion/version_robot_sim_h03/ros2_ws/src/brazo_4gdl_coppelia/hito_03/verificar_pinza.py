#!/usr/bin/env python3
"""Inspección histórica de los dedos fijos del modelo anterior.

No es un detector de colisiones ni sustituye una prueba geométrica en 3D.
"""
import math
import struct
from pathlib import Path

MESH = Path(__file__).resolve().parents[4] / 'dibujo_brazo' / 'meshes' / 'link4_muneca_blanco.stl'
TUBE_DIAMETER = 0.016
SECTION_Z = 0.115


def section_xs(mesh):
    data = mesh.read_bytes()
    if len(data) < 84:
        raise ValueError('STL incompleto')
    count = struct.unpack_from('<I', data, 80)[0]
    if len(data) != 84 + count * 50:
        raise ValueError('Se esperaba un STL binario completo')
    points = []
    for i in range(count):
        fields = struct.unpack_from('<12fH', data, 84 + i * 50)
        vertices = [fields[3:6], fields[6:9], fields[9:12]]
        for first, second in ((0, 1), (1, 2), (2, 0)):
            a, b = vertices[first], vertices[second]
            if (a[2] - SECTION_Z) * (b[2] - SECTION_Z) >= 0:
                continue
            t = (SECTION_Z - a[2]) / (b[2] - a[2])
            x, y = (a[k] + t * (b[k] - a[k]) for k in (0, 1))
            if -0.015 < y < -0.004 and math.isfinite(x):
                points.append(x)
    return points


def main():
    points = section_xs(MESH)
    negative = [x for x in points if x < 0]
    positive = [x for x in points if x > 0]
    if not negative or not positive:
        raise ValueError('No se pudieron medir ambos lados de la sección')
    left, right = max(negative), min(positive)
    gap = right - left
    print(f'Sección local z={SECTION_Z * 1000:.1f} mm, y entre -15 y -4 mm')
    print(f'Bordes próximos al eje: {left * 1000:.3f} y {right * 1000:.3f} mm')
    print(f'Separación local: {gap * 1000:.3f} mm; diámetro del tubo: {TUBE_DIAMETER * 1000:.1f} mm')
    print('El corte indica espacio insuficiente.' if gap < TUBE_DIAMETER else 'El corte por sí solo no valida el agarre.')
    print('Medida parcial de malla visual: no valida toda la pinza ni sus colisiones.')


if __name__ == '__main__':
    main()
