# Brazo 4GDL — URDF para MATLAB / Simscape

Generado desde `Brazo_4GDL_acople_directo.step` (CAD actual del repo) con el brazo en HOME (todas las q = 0, vertical).

## Contenido
- `brazo_4gdl.urdf`: 5 eslabones, 4 articulaciones revolutas y el TCP.
- `meshes/`: STL de cada eslabón en su marco, separados por color (azul, blanco, servo, pot), y un casco convexo para colisión.
- `crear_planta_brazo.m`: importa el robot (`importrobot`), muestra HOME y una pose, calcula D(q), C·qp y G(q), y crea la planta en Simscape Multibody (`smimport`).

## Articulaciones (HOME)
| Joint | Eje | Origen (desde el eslabón anterior) | Límite |
|---|---|---|---|
| q1_cintura | z | 56.6 mm sobre la base | ±90° |
| q2_hombro | y | 46.0 mm (z = 102.6 mm) | ±90° |
| q3_codo | y | 110 mm | ±90° |
| q4_muneca | y | 100 mm | ±90° |
| tcp | — | 125 mm sobre q4 (z = 437.6 mm) | fijo |

Esfuerzo máximo 1.8 N·m y velocidad 6 rad/s (servo de 20 kg·cm).

## Masas (PLA 1240 kg/m³ × 55 % efectivo; servo 60 g, MG90S 13.4 g, pot 9.4 g)
| Eslabón | Masa | Centro de masa sobre su eje |
|---|---|---|
| link2_hombro (yugo L1 + módulo J3) | 134.3 g | 87.8 mm |
| link3_codo (yugo L2 + módulo J4) | 131.6 g | 79.6 mm |
| link4_muneca (yugo L3 + garra) | 66.1 g | 62.1 mm |

Coinciden con `0_comun/parametros_robot.m` (134 / 131 / 66 g). Par estático de J2 con el brazo horizontal y sin carga: ≈ 0.54 N·m.

## Notas
- Los dedos de la garra van fijos al eslabón 4: la garra no tiene articulación propia en el modelo.
- El piñón del pot de la cintura va fijo a la base (solo es visual).
- Si pesas las piezas reales, cambia los `<mass>` del URDF o regenéralo con las masas medidas.
