# Hito 03 · Paso 4 — Navegación nominal entre A y B

**Estado:** implementación y verificación automatizada completadas. Falta la revisión visual de Royer para confirmar holguras y ausencia de choques observables en la escena. Las estaciones, las poses y las tolerancias siguen siendo provisionales hasta cerrar la geometría del paso 1.

## Objetivo y alcance

Mover la base entre dos paradas virtuales con realimentación de pose y velocidad de `/ra_sim/odom`. La prueba se limita al corredor A `(0, 0, 0)` → B `(0, -0.650, 0)` de la escena actual. No incluye evitación autónoma del LiDAR, atraque general, odometría física ni selección dinámica de puntos. La coordinación de modos y la misión completa pertenecen al paso 5.

## Funcionamiento

El nodo [navegacion.py](../ros2_ws/src/brazo_4gdl_coppelia/hito_04/navegacion.py) recibe `A`, `B` o `PARAR` por `/ra_sim/navegacion_cmd` y es el único publicador de `/ra_sim/cmd_vel` durante el modo automático de esta prueba. Para desplazarse, obtiene el rumbo desde la odometría, elige avance o retroceso, limita y desacelera la velocidad con la medición recibida y termina ajustando posición y orientación. Declara llegada cuando permanece dentro de 20 mm y 5° durante cinco muestras distintas.

Antes de iniciar exige telemetría reciente, cinco muestras de estabilidad del brazo en postura de viaje, base detenida y ausencia de otro publicador de `/ra_sim/cmd_vel`. Con un tubo sujeto, exige pinza cerrada, brazo en viaje y tubo vertical dentro de 8°. Si la confirmación de la fase `viaje` llega con retraso, mantiene la salida en cero hasta dos segundos mientras espera esa confirmación; si no llega, enclava el fallo. La velocidad se limita a 0,06 m/s y el giro a 0,35 rad/s; cada trayecto tiene un plazo de 120 s. La relación entre reloj de simulación y reloj de pared se calcula con `/ra_sim/sim_time` para moderar la consigna en corridas aceleradas sin GUI.

Una parada manual, un comando inválido durante marcha, telemetría vencida o timeout publican cero y dejan la navegación detenida/en error. Recuperar telemetría no reanuda movimiento; se necesita una orden A/B explícita. El tópico de estado informa fase, motivo, destino, pose, errores, consignas, velocidades medidas, muestras estables y factor de simulación.

La publicación de `/ra_sim/sim_time` se añade al adaptador de [control.lua](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/control.lua). El modo visual del [adaptador nodo.py](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/nodo.py) deja libre `/ra_sim/cmd_vel`; aun así, el panel manual se cierra antes de lanzar el nodo de navegación. El multiplexor compartido se implementará en el paso 5.

## Interfaz ROS

| Tópico | Tipo | Contenido |
|---|---|---|
| `/ra_sim/navegacion_cmd` | `std_msgs/msg/String` | `A`, `B` o `PARAR`. |
| `/ra_sim/navegacion_estado` | `std_msgs/msg/String` | `estado,motivo,destino,x,y,yaw,error_m,error_rad,v_cmd,w_cmd,v_med,vy_med,w_med,muestras,factor_simulacion`. Unidades SI; ángulos en radianes. |
| `/ra_sim/cmd_vel` | `geometry_msgs/msg/Twist` | Salida única del nodo mientras se prueba navegación. |
| `/ra_sim/odom` | `nav_msgs/msg/Odometry` | Pose y velocidad medidas por CoppeliaSim. |
| `/ra_sim/sim_time` | `std_msgs/msg/String` | Tiempo de simulación en segundos. |

El nodo también observa `/ra_sim/q1_estado`–`q4_estado`, `/ra_sim/garra_estado`, `/ra_sim/tubo_movimiento_estado` y `/ra_sim/tubo_pose` para aplicar los interbloqueos.

## Verificación automatizada

El lanzador [verificar_navegacion.sh](../ros2_ws/src/brazo_4gdl_coppelia/hito_04/verificar_navegacion.sh) crea una simulación aislada bajo Xvfb, dominio ROS separado, modelo temporal y conexión ZMQ local. El ensayo final pasó:

- Sintaxis de ambos módulos Python y de los dos lanzadores Bash.
- Parada manual durante el movimiento.
- Comando inválido durante la marcha: error enclavado y base medida detenida.
- Pausa/pérdida de odometría: error enclavado, sin reanudación espontánea y rearme solo tras orden explícita.
- Reinicio desde la escena inicial; postura de viaje, toma, cierre de pinza y elevación del tubo.
- Recorrido A→B con tubo sujeto y vertical. Resultado medido en B: error de posición **5,0 mm**, error de orientación **1,5°**, velocidades dentro del criterio de parada; factor de simulación 3,183.

El registro textual de la corrida se conserva en [paso_4_2026-11-29.txt](evidencias_hito_03/paso_4_2026-11-29.txt). Las tolerancias de 20 mm/5° son las propuestas iniciales del plan, no valores finales calibrados.

## Revisión visual pendiente

El ensayo aislado comprueba estados y mediciones, pero no sustituye observar la escena. Para revisar colisiones y holguras en la ventana de CoppeliaSim:

1. En una terminal, desde `ros2_ws/src/brazo_4gdl_coppelia/hito_03`, inicia `bash ejecutar_pinza.sh A`.
2. En otra terminal ejecuta `bash panel_pinza.sh`; prepara la toma, cierra la pinza y pulsa **Elevar tubo** hasta que marque `sujeto` y `viaje`.
3. Cierra el panel y, desde `ros2_ws/src/brazo_4gdl_coppelia/hito_04`, ejecuta `bash ejecutar_navegacion.sh`.
4. En otra terminal publica el destino: `ros2 topic pub --once /ra_sim/navegacion_cmd std_msgs/msg/String "{data: B}"`.
5. Confirma visualmente que el tubo permanece vertical, no atraviesa las estaciones y la base se detiene en B. Para detener antes, publica `"{data: PARAR}"` en el mismo tópico.

La revisión visual del paso 1 también sigue pendiente para las dimensiones finales y el escenario definitivo; no se declara que la geometría esté cerrada a partir de este recorrido provisional.
