# Paso 1 de continuación: segunda corrida interrumpida

**Fecha:** 7 de diciembre de 2026. Registro [visual_20261207_184509_ttCAGr](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_20261207_184509_ttCAGr/). Royer informó que la segunda corrida mostró el panel con `FALLO,bloqueado,modo_perdido`; la captura muestra la base parada, la pinza abierta y el tubo libre. En la terminal se ven dos Ctrl-C y no se mostró el mensaje habitual de cierre del lanzador. No se toma como segunda misión nominal completa.

## Resultado observado en el bag

El log informa `Recording stopped`, y están presentes `metadata.yaml` y el SQLite. Una copia temporal del SQLite pasó `PRAGMA quick_check`; el original no se modificó. Los nueve archivos incluidos en el manifiesto de hashes coinciden con la versión actual; el manifiesto no identifica todos los recursos. La misión pasó por `PREPARACION` y `VIAJE_A` y terminó en `FALLO,bloqueado,modo_perdido`, sin llegar a la toma.

Con los tiempos de registro del bag, el orden fue:

1. 18:46:44.137: el modo pasó a `AUTO`.
2. 18:46:45.545–18:46:46.445: la misión pasó por preparación y comenzó `VIAJE_A`.
3. 18:46:49.889: el árbitro informó `DETENIDO,simulacion_o_telemetria_ausente` y publicó parada.
4. 18:46:49.945: el coordinador informó `FALLO,bloqueado,modo_perdido` y solicitó parada; el árbitro pasó después a `DETENIDO,operador`, ocultando en el estado posterior la causa inicial.

El código del árbitro emite `simulacion_o_telemetria_ausente` si deja de recibir odometría o si el tiempo de simulación no avanza dentro del límite monotónico de 0,6 s. Cerca del evento, el bag muestra un intervalo de aproximadamente 0,813 s en `/ra_sim/sim_time` y 0,822 s en `/ra_sim/odom`, y huecos similares en q1, `/joint_states` y navegación. El modo continuó publicándose durante ese intervalo; el mayor intervalo entre filas del CSV del panel durante toda la sesión fue aproximadamente 0,183 s medidos por su reloj monotónico. Son indicios de que la vigilancia detectó falta de avance o telemetría de la planta, pero los sellos del bag usan reloj de pared y no permiten determinar si hubo pausa de CoppeliaSim, demora de ejecución, falta de mensajes u otra causa. Tampoco permiten distinguir cuál de las dos condiciones del árbitro se venció primero.

El bag contiene 1.334 mensajes `/joint_states`, pero esta corrida no prueba su comportamiento durante un ciclo completo. La primera corrida de este paso sí terminó y está registrada por separado.

## Cierre y próximos pasos

El log del panel contiene errores de publicación y llamadas a rclpy con contexto inválido; los logs del coordinador, árbitro y adaptador contienen `ExternalShutdownException`. Son compatibles con el cierre de ROS tras la interrupción, pero no tienen tiempo que establezca su relación exacta con las pulsaciones de Ctrl-C. El bag se cerró; la ausencia del mensaje final y esos errores no prueban que todos los procesos del lanzador terminaran correctamente. No borrar ni sobrescribir el registro.

No se han modificado los límites de vigilancia ni el código: falta identificar por qué dejó de avanzar o llegar la telemetría. Antes de una nueva ejecución, confirmar que no quede abierta la instancia anterior de CoppeliaSim o el panel. Investigar la condición que provocó la pausa o demora con evidencias adicionales y sin asumir que el salto de reloj del ensayo anterior explique este caso. Solo después repetir desde escena nueva; no contar esta ejecución como un ciclo nominal exitoso.
