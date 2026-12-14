# Hito 03 — Paso 4: navegación nominal A/B

El nodo `navegacion.py` lleva la base entre las paradas virtuales A `(0, 0, 0)` y B `(0.015, -0.650, 0)` usando `/ra_sim/odom` como realimentación. `/ra_sim/sim_time` permite medir cuánto avanza el reloj de simulación entre callbacks y moderar las consignas cuando CoppeliaSim corre más rápido que ROS. Esas poses, los límites de velocidad y las tolerancias son provisionales del banco actual; no representan una calibración física ni cierran la definición geométrica del paso 1.

El nodo retrocede una distancia corta para despejar la estación, gira y conduce hacia delante entre estaciones. Usa un punto intermedio alejado de la estación para orientar la base antes de la aproximación final. Regula y desacelera usando la velocidad medida. Confirma llegada dentro de 20 mm y 5° durante cinco mensajes distintos de odometría; ambas tolerancias siguen provisionales. Limita las consignas a 0.06 m/s y 0.35 rad/s y permite hasta 120 s por recorrido. Rechaza una orden con telemetría incompleta, brazo fuera de la postura de viaje, base sin cinco muestras detenidas, tubo sujeto fuera de postura `viaje`, tubo inclinado, posición inicial fuera del corredor nominal o más de un publicador de `/ra_sim/cmd_vel`. Ante inestabilidad transitoria de una junta manda cero mientras espera estabilidad; si persiste o se pierde la telemetría queda en error hasta recibir una orden A/B explícita.

## Uso visual

1. Con CoppeliaSim cerrado, abre la escena H03 desde `hito_03` con `bash ejecutar_pinza.sh A`.
2. En otra terminal, abre `bash panel_pinza.sh`; realiza la toma y **Elevar tubo** hasta ver `cerrada · sujeto` y movimiento `viaje`.
3. Cierra el panel para liberar `/ra_sim/cmd_vel`, mantén CoppeliaSim y su simulación abiertos, y en otra terminal ejecuta `bash ejecutar_navegacion.sh`.
4. Envía un destino desde otra terminal: `ros2 topic pub --once /ra_sim/navegacion_cmd std_msgs/msg/String "{data: B}"`. Usa `A` para volver o `parar` para interrumpir.
5. Observa el recorrido, el tubo vertical y la parada en la estación; revisa `/ra_sim/navegacion_estado` para fase, motivo, error y velocidades medidas/solicitadas.

No ejecutes el panel manual mientras navega: el arbitraje entre modo manual y automático corresponde al paso 5. El detector de ocupación del tópico evita iniciar si encuentra varios publicadores, pero todavía no sustituye un mux de mando.

## Verificación aislada

Con CoppeliaSim cerrado, ejecuta `bash verificar_navegacion.sh`. La verificación aislada comprueba parada manual, rechazo de comando inválido durante la marcha, pérdida de odometría sin reanudación espontánea y rearme por orden explícita; luego reinicia la escena, toma y eleva el tubo y recorre A→B con él sujeto. Los registros se guardan en el directorio temporal que imprime el script. La simulación bajo Xvfb valida datos y estados; Royer aún debe revisar visualmente colisiones y holguras en CoppeliaSim.
