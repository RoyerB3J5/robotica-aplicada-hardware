# Paso 5: integración experimental de misión

**Estado: implementación y primer ciclo integrado verificados; aceptación pendiente.** En una simulación aislada se completó el ciclo A → B con estado `FINALIZADO,entregado`. Una prueba ROS sintética comprobó exclusividad de fuentes, rechazo de cambio de modo sin parada y parada enclavada. Faltan las pruebas de fallos, parada durante manipulación, pausa y reinicio y la revisión visual, previstas para el cierre. Las tolerancias y fiabilidad de navegación siguen siendo provisionales; el seguimiento no evita obstáculos y no demuestra seguridad física.

## Contrato

Con `RA_MISION_H03=1` en el proceso que arranca CoppeliaSim, `control.lua` escucha exclusivamente `/ra_sim/autorizado/` para `cmd_vel`, `q1_cmd` a `q4_cmd`, `garra_cmd`, `toma_cmd` y `tubo_movimiento_cmd`. El mux escucha los mismos nombres bajo `/ra_sim/manual/` y `/ra_sim/auto/` y publica en autorizado. El panel y navegador usan esos canales si reciben la misma variable; sin ella conservan el modo histórico del paso 4. No arrancar el simulador histórico junto al mux: sus suscripciones anteriores no quedan aisladas.

`/ra_sim/modo_cmd` acepta `MANUAL`, `AUTO` o `PARAR`; `/ra_sim/modo_estado` informa modo y motivo. El cambio de modo exige pasar por parada, reposo, reloj y odometría recientes, y fuente viva. El panel suministra su señal de vida mediante velocidades periódicas; automático requiere latido del coordinador y velocidad periódica del navegador, incluso cero. El mux detecta reloj detenido y pérdida de fuente, y vigila otros publicadores autorizados mediante descubrimiento DDS. Esa detección no es instantánea ni constituye autenticación: un publicador malicioso o anterior al descubrimiento puede eludirla. No ejecutar scripts históricos ni otros publicadores durante la misión.

El canal prioritario `/ra_sim/autorizado/parada` cancela movimientos de toma y transferencia y retiene juntas medidas y objeto. El controlador tiene watchdog local de velocidad también en modo misión: ante pérdida del mux detiene y retiene. El siguiente cero rearma el controlador, pero el mux permanece en DETENIDO hasta selección explícita; el coordinador no reanuda una fase parada. La pérdida de conexión impide asegurar que una orden concreta de parada llegó; el watchdog es independiente. La pausa prolongada también debe provocar DETENIDO/FALLO y requiere reiniciar el ensayo.

`/ra_sim/mision_cmd` acepta `INICIAR`, `PARAR`, `REINICIO`; el estado es `/ra_sim/mision_estado` (`fase,subfase,motivo`). `REINICIO` no restaura la escena: informa que debe reiniciarse la escena y el proceso coordinador. Nunca teletransporta objetos en un ciclo. Tras reiniciar, verificar visualmente robot, tubo y entorno iniciales antes de iniciar otro ensayo. `INICIAR` exige modo AUTO, telemetría reciente, reposo y tubo libre. La entrega requiere `garra_estado` con objeto `entregado`, no solo la orden abrir.

## Arranque de la misión

En terminal WSL con ROS 2 Humble y CoppeliaSim configurado, desde la raíz del proyecto:

```bash
export RA_MISION_H03=1
bash ros2_ws/src/brazo_4gdl_coppelia/hito_03/ejecutar_pinza.sh A
```

En otra terminal:

```bash
bash ros2_ws/src/brazo_4gdl_coppelia/hito_05/ejecutar_mision.sh
```

Tras verificar escena inicial y telemetría, desde otra terminal ROS en dominio 83:

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=83 ROS_LOCALHOST_ONLY=1
ros2 topic pub --once /ra_sim/modo_cmd std_msgs/msg/String '{data: AUTO}'
ros2 topic echo /ra_sim/modo_estado
# En otra terminal, tras confirmar AUTO:
ros2 topic pub --once /ra_sim/mision_cmd std_msgs/msg/String '{data: INICIAR}'
ros2 topic echo /ra_sim/mision_estado
# Parada prioritaria:
ros2 topic pub --once /ra_sim/mision_cmd std_msgs/msg/String '{data: PARAR}'
```

Registrar estados, consignas, odometría y video; probar cierre del navegador y coordinador, pérdida de telemetría, parada en viaje y manipulación, pausa/reanudación y modo manual. Verificar que no hay movimiento espontáneo ni avance sin confirmación. Confirmar depósito real en estado de escena. El paso 6 añade selección de modo e inicio al panel y un registrador; consultar [sus instrucciones](../hito_06/README.md). Los comandos se envían una vez y pueden vencer si se pierden: se informa timeout, no se supone que fueron ejecutados. La confirmación se basa en estados periódicos, no en identificadores de transacción; una prueba integrada debe evaluar carreras y latencia.
