# Base móvil simulada — hito 02, paso 3

Requiere Ubuntu 22.04/WSL con ROS 2 Humble, CoppeliaSim 4.7.0 rev. 4, plugin `simROS2`, Xvfb y Python con matplotlib. No controla hardware físico. Desde este directorio:

```bash
bash ejecutar.sh --visual
```

La escena arranca en tiempo real y la ventana permanece abierta hasta cerrarla. En otra terminal, prepare ROS y el mismo dominio:

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=83 ROS_LOCALHOST_ONLY=1
```

Envíe un comando de avance; detenga su publicación con Ctrl+C cuando quiera detenerse:

```bash
ros2 topic pub -r 10 /ra_sim/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.08}, angular: {z: 0.0}}'
```

Tras pausar y reanudar la simulación, envíe explícitamente cero antes del siguiente comando de movimiento:

```bash
ros2 topic pub --once /ra_sim/cmd_vel geometry_msgs/msg/Twist '{}'
```

En terminales preparadas del mismo modo puede observar `/ra_sim/odom`, `/ra_sim/scan` o `/ra_sim/joint_states` con `ros2 topic echo`.

Si no llegan comandos durante 0,5 s de reloj de sistema se ordena velocidad cero. Al pausar, se pone velocidad objetivo cero y se elimina la suscripción; al reanudar se recrea desarmada. Antes de volver a aceptar movimiento debe llegar un Twist cero nuevo y después un nuevo comando. Se limitan comandos a ±0,30 m/s y ±2 rad/s, y cada rueda a ±12 rad/s. El par máximo de cada rueda es **0,12 N·m provisional**, no especificación del motor físico. Las cuatro ruedas se controlan en velocidad dinámica. Las cuatro articulaciones admiten ahora consignas individuales; esta ampliación está pendiente de prueba integrada y visual (véase `documentacion/Hito_03_Paso_2.md`).

El adaptador publica las transformaciones `odom → base_link → ra_laser`. Las marcas de `JointState` son las tomadas mediante `simROS2.getTime()` en el paso de medición, conservadas a través del mensaje interno; no se sustituyen por la hora de recepción. El escáner calcula 61 rayos instantáneos de −1,5 a +1,5 rad en el plano del sensor, con colección de obstáculos de escena que excluye el árbol del robot. Cada rayo informa el obstáculo más cercano, o infinito si no hay detección; el rango máximo configurado es 5 m. No simula una nube completa de 360°, ruido, latencia ni un lidar físico calibrado. La velocidad lineal y angular de odometría se expresa en `base_link`; la pose se expresa en `odom`. La odometría y velocidades de ruedas son medidas de CoppeliaSim, no odometría estimada a partir de encoders; `/ra_sim/wheels_raw` transporta datos para el adaptador ROS que publica `JointState`.

Para ejecutar dos corridas automáticas y guardar únicamente al finalizar en un directorio explícito que no exista:

```bash
bash ejecutar.sh --verificar /tmp/ra_base_resultados
cat /tmp/ra_base_resultados/corrida{1,2}/analisis.log
```

Cada corrida guarda CSV de pose, velocidades y ruedas, CSV de los 61 rangos con marcas de tiempo ROS, gráfica y registros. El ensayo publica reposo, avance, retroceso, giro, parada explícita, comando superior al límite y silencio; analiza sentido de desplazamiento y ruedas, estabilidad, saturación, parada tras timeout y lidar. Un bloque delante de la estación B comprueba que el rayo reporte el objeto cercano; una consulta independiente a B confirma que existe otra intersección más lejana en esa dirección. El resultado es específico de las condiciones de prueba y no demuestra precisión cinemática general, navegación ni comportamiento físico real. El giro de la plataforma 4WD con deslizamiento no está calibrado y puede diferir de la velocidad angular ordenada.

Para comprobar pausa y rearme con un Twist enviado durante la pausa:

```bash
bash ejecutar.sh --pausa /tmp/ra_base_pausa
cat /tmp/ra_base_pausa/pausa.log
```

Esta prueba usa la API remota ZMQ local en el puerto 23000 y se niega a arrancar si detecta otra instancia de CoppeliaSim o el puerto ocupado. También comprueba los dos enlaces TF y la correspondencia de las marcas de tiempo de ruedas.
