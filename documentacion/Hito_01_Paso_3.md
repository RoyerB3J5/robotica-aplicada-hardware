# Hito 01 — Paso 3: comparación cinemática MATLAB y URDF

**Resultado: aprobado para las 15 poses evaluadas.** Se ejecutó la comparación en MATLAB R2025b Update 7 con Robotics System Toolbox 25.2 disponible y con licencia. El error máximo de posición fue **5.7374873316 × 10⁻¹⁷ m** y el error máximo del vector de dirección fue **1.6286989598 × 10⁻¹⁶**, ambos inferiores a la tolerancia de **10⁻⁸**.

## Procedimiento

Se importó el archivo original `dibujo_brazo/brazo_4gdl.urdf` mediante `importrobot` y se evaluó la transformación de `tcp` desde la base con `getTransform`. En paralelo se ejecutó la función original `contexto_2/2_brazo/brazo_cin_directa.m`, con los parámetros de `contexto_2/0_comun/parametros_robot.m`: d1 = 0.1026 m, L2 = 0.110 m, L3 = 0.100 m y L4 = 0.125 m.

También se comparó el texto del URDF fuente del paquete ROS, `ros2_ws/src/brazo_4gdl_description/urdf/brazo_4gdl.urdf`, con el original. Son idénticos después de normalizar los finales de línea y reemplazar el prefijo de las URI `package://brazo_4gdl_description/meshes/` por `meshes/`. Por ello la geometría y las articulaciones del archivo fuente ROS coinciden con las del URDF importado; esta comprobación no verifica el contenido de las mallas ni una copia instalada.

Para cada configuración URDF `qU`, en radianes, se aplicó la conversión a la convención DH original:

```text
qM = [qU1; pi/2 - qU2; -qU3; -qU4]
```

Se compararon con norma euclídea la posición de `T_M(:,:,5)` y la de `tcp`, y el eje X de `T_M(:,:,5)` con el eje Z de `tcp`. Los sistemas terminales usan convenciones distintas; esta prueba compara la dirección de la herramienta, no la matriz completa de orientación. Para reproducirla, abrir `documentacion` como carpeta actual de MATLAB y ejecutar `verificar_paso_3`. La función restaura el path al terminar o ante un error, y detiene la ejecución si los URDF no coinciden tras normalizar las URI o si cualquier error alcanza o supera 10⁻⁸. Se comprobó la restauración del path tras la ejecución satisfactoria.

## Poses y resultados

Ángulos `qU` en grados; error de posición en metros y error del eje adimensional. Todas las poses están dentro de los límites articulares declarados en el URDF (±1.5708 rad).

| Caso | q1 | q2 | q3 | q4 | Error posición | Error eje |
|---|---:|---:|---:|---:|---:|---:|
| HOME | 0 | 0 | 0 | 0 | 2.901e-17 | 8.660e-17 |
| Horizontal | 0 | 90 | 0 | 0 | 1.388e-17 | 6.123e-17 |
| q1+ | 45 | 0 | 0 | 0 | 2.901e-17 | 8.660e-17 |
| q1− | -45 | 0 | 0 | 0 | 2.901e-17 | 8.660e-17 |
| q2+ | 0 | 45 | 0 | 0 | 5.737e-17 | 1.629e-16 |
| q2− | 0 | -45 | 0 | 0 | 1.450e-17 | 4.330e-17 |
| q3+ | 0 | 0 | 45 | 0 | 1.648e-17 | 4.330e-17 |
| q3− | 0 | 0 | -45 | 0 | 1.648e-17 | 4.330e-17 |
| q4+ | 0 | 0 | 0 | 45 | 2.294e-17 | 4.330e-17 |
| q4− | 0 | 0 | 0 | -45 | 2.294e-17 | 4.330e-17 |
| Cintura y hombro | 60 | 35 | 0 | 0 | 3.925e-17 | 5.551e-17 |
| Mixta 1 | 30 | 25 | -40 | 15 | 2.082e-17 | 6.939e-17 |
| Mixta 2 | -55 | -30 | 50 | -20 | 4.192e-17 | 1.110e-16 |
| Extremos 1 | 89 | -89 | 89 | -89 | 3.986e-17 | 1.596e-16 |
| Extremos 2 | -89 | 89 | -89 | 89 | 3.986e-17 | 6.245e-17 |

El usuario confirmó la visualización en RViz. La concordancia numérica valida estas transformaciones ideales para las poses probadas; no demuestra que las poses sean físicamente seguras o alcanzables. Antes de mover el prototipo deben comprobarse interferencias, límites reales de servos y montaje, calibración, cargas y entorno.
