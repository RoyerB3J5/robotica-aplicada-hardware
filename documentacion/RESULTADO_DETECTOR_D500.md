# Paso 3 · Ensayo del detector de atraque con los bags del D500

Se reprodujeron los `LaserScan` del D500 sobre la rama `dock_medir` del [controlador Lua de bordes](../../version_robot_sim_h03/robot_sim/carro_h03_ros_paso3_bordes.lua). El ensayo usa el ajuste y la comprobación lateral originales. Lee SQLite sin modificar los bags e inyecta los barridos en el lugar del sensor simulado. Se ejecutó en ROS 2 Humble y Lua 5.1 bajo WSL, sin iniciar el robot ni publicar consignas.

El frente de `base_laser` se tomó alineado con el frente del modelo y se aplicó el desplazamiento longitudinal de 94,7 mm definido en el controlador como hipótesis de montaje. Se evaluaron todas las ventanas consecutivas de 40 barridos, avanzando un barrido por ventana, con una pose fija de entrada al atraque. El controlador esperaba un tablero de 20 cm y aceptaba anchos de 19,6 a 20,6 cm. Los controles positivos y negativos comprobaron que una cara sintética de anchura nominal llegaba a `llegado` y que una entrada vacía quedaba bloqueada por falta de referencia.

| Grabación | Barridos | Ventanas | Distancia ajustada al LiDAR, mediana | Ángulo ajustado, mediana | Ancho ajustado, mín.–máx. | Ventanas autorizadas |
|---|---:|---:|---:|---:|---:|---:|
| Esquina inicial | 1044 | 1005 | 14,69 cm | 39,51° | 53,68–83,82 cm | 0 |
| Esquina desplazada | 768 | 729 | 13,07 cm | 41,40° | 94,20–104,92 cm | 0 |
| Vista parcial | 488 | 449 | 12,16 cm | 47,55° | 89,31–96,75 cm | 0 |

El detector ajustó una recta en las 2183 ventanas. En todas, la rama de atraque devolvió `bloqueado` con `docking_referencia_lateral_insuficiente` y velocidad lineal y angular de consigna ambas cero.

En el análisis anterior de los bags, las dos paredes se evaluaron por separado. La frontal quedó a 9,34 cm en la vista inicial, a 9,43 cm en la desplazada y cerca de 9,5 cm en la parcial. Esa prueba midió 4,83 cm de cambio lateral entre las dos primeras vistas y observó la pérdida de puntos de la pared lateral hacia el final de la parcial. El detector de tablero ajusta una sola recta en su ventana frontal. Los ángulos y anchos de esta corrida describen ese ajuste. Queda pendiente comprobar que el detector de hardware entregue una medida frontal fiable y reconozca una referencia lateral válida en las vistas completas, o validar el detector de tablero con grabaciones de la estación prevista.

## Repetir en WSL

```bash
cd ~/proyecto_ra
source /opt/ros/humble/setup.bash
/usr/bin/python3 pruebas_hardware/estacion/verificar_atraque_d500.py
```

El [resultado por ventana](resultado_atraque_d500.csv) incluye los hashes del controlador y de los tres bags, el sello temporal del último mensaje de cada ventana, el ajuste, la decisión y las consignas devueltas. Las líneas que empiezan por `#` contienen metadatos.
