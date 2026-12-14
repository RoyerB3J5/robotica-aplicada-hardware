#!/usr/bin/env python3
"""Cálculo geométrico preliminar; no detecta colisiones ni valida movimiento."""
import math

LONGITUDES = (0.110, 0.100, 0.125)
POSES = {
    "viaje": (0.0, 35.435898, 70.361774, 74.202327),
    "aproximacion": (0.0, 35.435898, 70.361774, 74.202327),
    "toma": (0.0, 39.258043, 76.065809, 64.676148),
}


def tcp(q):
    q1, q2, q3, q4 = map(math.radians, q)
    a = (q2, q2 + q3, q2 + q3 + q4)
    r = sum(length * math.sin(angle) for length, angle in zip(LONGITUDES, a))
    z = 0.120 + 0.1026 + sum(length * math.cos(angle) for length, angle in zip(LONGITUDES, a))
    return (0.030 + r * math.cos(q1), r * math.sin(q1), z)


def main():
    for nombre, q in POSES.items():
        assert all(abs(angle) < 90.0 for angle in q), nombre
        p = tcp(q)
        print(f"{nombre}: q_grados={q} tcp_m=({p[0]:.6f}, {p[1]:.6f}, {p[2]:.6f}) "
              f"margen_limite_grados={min(90-abs(x) for x in q):.3f}")
    p, a = tcp(POSES['toma']), tcp(POSES['aproximacion'])
    assert abs(p[0] - a[0]) < 0.00001 and abs(a[2] - p[2] - 0.020) < 0.00001
    print("aproximacion: 20 mm sobre toma; sin comprobación de trayectoria ni colisiones")


if __name__ == '__main__':
    main()
