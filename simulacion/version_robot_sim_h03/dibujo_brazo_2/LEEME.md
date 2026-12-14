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
| garra_dedo_A | y | pivote del MG90S: x = −10.05 mm, 80 mm sobre q4 | −40° a 0° (negativo abre) |
| garra_dedo_B | y | pivote libre: x = +10.05 mm, 80 mm sobre q4 | 0° a 40°, `<mimic>` de A con multiplicador −1 |
| tcp | — | 125 mm sobre q4 (z = 437.6 mm) | fijo |

Esfuerzo máximo 1.8 N·m y velocidad 6 rad/s (servo de 20 kg·cm); dedos 0.18 N·m (MG90S).

## Masas (PLA 1240 kg/m³ × 55 % efectivo; servo 60 g, MG90S 13.4 g, pot 9.4 g)
| Eslabón | Masa | Centro de masa sobre su eje |
|---|---|---|
| link2_hombro (yugo L1 + módulo J3) | 134.3 g | 87.8 mm |
| link3_codo (yugo L2 + módulo J4) | 131.6 g | 79.6 mm |
| link4_muneca (yugo L3 + garra) | 66.1 g | 62.1 mm |

Coinciden con `0_comun/parametros_robot.m` (134 / 131 / 66 g). Par estático de J2 con el brazo horizontal y sin carga: ≈ 0.54 N·m.

## Notas
- **Garra:** los dos dedos son eslabones propios (`dedo_A_motor`, `dedo_B_libre`), cada uno con su malla y su colisión. El dedo A lo mueve el MG90S; el B lo arrastran los engranajes iguales (z = 20), así que siempre gira al revés: `q_B = −q_A`.
- **Apertura** (medida entre las almohadillas, desde las mallas): 0° → 2 mm, −10° → 13.4 mm, **−15° → 19.2 mm**, −20° → 25 mm, −40° → 47 mm. Para entrar al **tubo de 16 mm** basta con −15° (1.6 mm de holgura por lado); se cierra sobre él cerca de −12°. Ver `prueba_garra_tubo16.png`.
- **ROS 2:** `joint_state_publisher` respeta el `<mimic>`. Con ros2_control hay que declarar el dedo B como mimic o mandarle `−q_A`.
- **CoppeliaSim / MATLAB:** no aplican el `<mimic>` al importar. Usa `garra_coppeliasim.lua` (pone el dedo B dependiente de A, o lo comanda a −q_A) y en MATLAB `q(6) = −q(5)`.
- Los dedos tocan su eje (estriado del MG90S y arandela del M3) en el pivote: es el montaje real. Desactiva la colisión entre cada dedo y `link4_muneca` si el simulador la marca.
- El piñón del pot de la cintura va fijo a la base (solo es visual).
- Si pesas las piezas reales, cambia los `<mass>` del URDF o regenéralo con las masas medidas.
