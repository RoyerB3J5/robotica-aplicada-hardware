# Manipulador móvil 4WD + brazo 4 GDL

**Empieza aquí:** [PLAN_AVANCE.md](PLAN_AVANCE.md) (fases y pruebas) · [GUIA_EQUIPO.md](GUIA_EQUIPO.md) (cómo trabajar con git) · [pruebas/](pruebas/README.md) (registro de validación)

| Carpeta | Contenido |
|---|---|
| `0_comun/`, `1_carro/`, `2_brazo/`, `3_integracion/` | Modelo MATLAB (`ejecutar_todo`) |
| `Propuesta_brazo/CAD FIles/Brazo_4GDL/` | CAD del brazo generado por script (Fusion), STL, montaje y pernos |
| `CAD FIles/` | Servo y potenciómetro que importa el script del brazo |
| `CAD/` | CAD del carro (SolidWorks) |
| `electronica/` | Esquemáticos y datasheets |
| `ros2_ws/` | Descripción ROS 2 (URDF) |
| `pruebas/` | Registro de pruebas de validación |

---

# Robot movil 4WD + brazo 4 GDL (prototipo pequeno) - Codigos MATLAB

Paquete para: geometria y GDL, cinematica (directa, inversa, diferencial), espacio de
trabajo, dinamica (directa e inversa) y planificacion de trayectorias.
Orden pedido: **1) carro -> 2) brazo -> 3) carro + brazo**.

## Como ejecutar
1. En MATLAB, ir a la carpeta `robot_movil_4gdl` y ejecutar `iniciar`.
2. Correr un script suelto (ej. `carro_1_geometria_cinematica`) o todo con `ejecutar_todo`.
3. Cada script imprime sus resultados y **verificaciones (assert)**: si algo no cumple, se detiene.
4. Todos los valores asumidos estan en **`0_comun/parametros_robot.m`** (unico archivo a editar).

No usa toolboxes (solo MATLAB base). Probado en GNU Octave 8.4 (8 scripts, 0 errores);
**no se probo en MATLAB**: si aparece algun error de sintaxis, reportarlo.

## Estructura
| Etapa | Script | Contenido |
|---|---|---|
| 1 Carro | `carro_1_geometria_cinematica` | Geometria, cinematica directa/inversa/diferencial, espacio de trabajo |
| | `carro_2_dinamica` | Dinamica directa e inversa, pares limite, 2 verificaciones |
| | `carro_3_trayectoria` | Planificacion (giro en sitio + avance, perfil trapezoidal), pares, desajuste modelo-realidad |
| 2 Brazo | `brazo_1_geometria_cinematica` | DH, FK, IK en forma cerrada, Jacobiano, singularidades, espacio de trabajo |
| | `brazo_2_dinamica` | Lagrange-Euler: M, C, G; directa e inversa; 3 verificaciones |
| | `brazo_3_trayectoria` | Secuencias Pick and Place (articular quintico + lineas rectas cartesianas) |
| 3 Conjunto | `robot_1_integracion` | Cinematica global, tolerancia al error de la base, estabilidad, carga sobre ruedas |
| | `robot_2_mision` | Mision completa: viaje -> toma -> viaje -> entrega |

## Convenciones
- Carro: origen en el centro del chasis (al piso); x adelante, y izquierda, z arriba.
- Brazo: origen en su base sobre el techo del carro, ejes alineados con el carro.
- Brazo RRRR: q1 = giro de cintura; q2 = angulo del eslabon 2 sobre la horizontal;
  q3, q4 relativos; phi = q2+q3+q4 = cabeceo de la pinza (phi = -90 deg: pinza hacia abajo).
- DH clasico. Unidades SI (m, kg, rad, N m).

## Supuestos principales (todos editables)
Restricciones dadas: carro <= 150 mm de alto; brazo estirado hacia arriba = 250 mm.
El resto es ASUMIDO: carro 200x190 mm y 120 mm de alto, ruedas de 30 mm de radio, 1.0 kg;
brazo d1=40, L2=80, L3=80, L4=50 mm (suma 250 mm); masas de eslabones, limites articulares,
pares y velocidades maximas, coeficientes de friccion y chi (ICR). **Ninguno esta medido.**

## Modelos y simplificaciones
- Carro: modelo ICR (chi>=1; chi=1 = diferencial ideal) y dinamica reducida (Newton-Euler)
  con inercias equivalentes y friccion de Coulomb suavizada. El deslizamiento lateral se
  concentra en chi y mu_lat: **ambos deben medirse en el prototipo**.
- Brazo: eslabones como varillas uniformes; sin holguras, sin dinamica de motores/servos.
  La carga (tubo) es masa puntual en la punta.
- Conjunto: carro y brazo se mueven por FASES (no a la vez). El brazo se trata como masa
  concentrada para la dinamica del carro; la reaccion del brazo sobre el carro se desprecia.
- Estabilidad al vuelco: estatica (cuasi-estatica con a_vuelco = g*margen/h_cm).
- Los pares y velocidades "CUMPLE/NO CUMPLE" son contra capacidades ASUMIDAS, no contra
  motores reales: sirven para dimensionar, no para certificar.

## Resultados con los supuestos actuales (referencia para verificar su instalacion)
- Carro: giro en sitio exige >= 276 mm de ancho libre; par max. por rueda 0.034 N m (disponible 0.10).
- Brazo: alcance vertical 250 mm; horizontal 210 mm; agarre vertical a z=20 mm entre r=30 y 156 mm.
- Verificaciones: gravedad vs formula analitica (error 1e-9), inversa->directa (1e-13),
  conservacion de energia (deriva 0.03 %), IK 100 % (error 2e-15 m), Jacobiano (5e-10).
- Conjunto: la base debe llegar con error < ~24 mm (pinza vertical; ~76 mm con cabeceo libre);
  margen minimo al vuelco 50 mm; mision completa 19.4 s.

## Como usar esto para la validacion externa
Las funciones `carro_odometria` (con otro chi) y la simulacion de `carro_3_trayectoria`
muestran el error que la odometria interna NO ve. Las trayectorias planificadas
(`tr`, `S1`, `S2`) son las referencias para comparar contra una medicion externa
(marcador ArUco + camara cenital, tablero de puntos, calibre).
