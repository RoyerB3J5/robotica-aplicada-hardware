# Banco experimental CoppeliaSim y ROS 2

El banco de simulación valida la comunicación entre CoppeliaSim Edu 4.7 y ROS 2 Humble. En dos arranques independientes, el simulador recibió una consigna de 0,4 rad, devolvió esa posición para la cintura y publicó cinco distancias de la pared virtual.

## Ejecutar

En Ubuntu de WSL, cierra primero las instancias anteriores del banco y ejecuta:

```bash
cd /home/royerbj/proyecto_ra
bash ros2_ws/src/brazo_4gdl_coppelia/ejecutar_prueba.sh
```

El script abre CoppeliaSim, inicia la simulación y cierra su propia instancia al finalizar. La terminal muestra el progreso y la ruta de los registros. El dominio ROS predeterminado es 83. Si CoppeliaSim está instalado en otra ubicación, define `COPPELIASIM_DIR` antes de ejecutar.

## Qué se comprueba

`prueba.lua` importa el URDF con rutas absolutas a las mallas y prepara una escena cinemática. `puente.lua` aplica la consigna recibida por `/ra_prueba/q1_cmd`, publica la posición medida en `/ra_prueba/q1_pos` y envía el escaneo de cinco rayos en `/ra_prueba/scan`. La simulación usa control directo de posición con la dinámica desactivada. El sensor apunta a una pared cuya cara frontal está a 1 m del origen del escaneo en el eje X.

`observar.py` comprueba el valor de la articulación, el marco y los ángulos del escaneo y el rango esperado de cada rayo según la geometría de la pared. El haz más cercano al centro está a 0,025 rad respecto del eje X. La primera prueba manual recibió mensajes, pero la cintura quedó cerca de cero y el rayo exactamente alineado con X devolvió infinito. La escena corregida usa articulaciones cinemáticas y orienta los rayos de forma explícita con un pequeño desfase angular.

Los dos arranques de verificación usaron una pantalla virtual de WSL y dominios ROS aislados. El primero ejecutó el observador y el simulador por separado. El segundo utilizó `ejecutar_prueba.sh`. Ambos reportaron `RESULTADO OK` con los rangos aproximados `[1.0155, 1.0028, 1.0003, 1.0079, 1.0259]` m.
