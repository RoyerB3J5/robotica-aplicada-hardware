# Paso 1 de continuación: segunda corrida completa con `/joint_states`

**Fecha:** 7 de diciembre de 2026. Royer informó que la misión funcionó bien y no se detuvo. Registro: [visual_20261207_190027_kxSkZZ](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_20261207_190027_kxSkZZ/). Se considera la segunda corrida nominal completa del [paso 1](PLAN_SIMULACION_ROS2_DESPUES_HITO_03.md), junto con la [primera](REGISTRO_SIMULACION_2026-12-07_VISUAL_182502.md). El [intento intermedio fallido](REGISTRO_SIMULACION_2026-12-07_VISUAL_184509.md) se conserva y su causa sigue sin determinarse.

## Registro y resultado

El log informa cierre de rosbag, y están presentes su metadata y SQLite. Una copia temporal del SQLite pasó `PRAGMA quick_check`. Los nueve hashes guardados coinciden con los archivos actuales; no incluyen todas las mallas ni el módulo principal del panel. Los logs de misión y adaptador contienen `ExternalShutdownException`, compatible con el cierre de ROS; esos logs no permiten fijar el instante exacto de la excepción.

El bag registra `INACTIVO → PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO,entregado,ninguna`, sin un estado de fallo registrado en la secuencia. Se registraron 3.558 mensajes `/joint_states` y 3.563 mensajes en cada estado articular de origen, `/ra_sim/odom` y `/ra_sim/scan`. Los mensajes articulares examinados tienen los cuatro nombres esperados, cuatro posiciones y velocidades finitas, y esfuerzo vacío; hay mensajes en cada fase. Los sellos crecieron en el orden del bag.

De los 3.558 mensajes articulares, **3.557** se emparejaron por sello con las cuatro fuentes y coincidieron en posiciones y velocidades con tolerancia de 1e-8; uno carecía de una pareja completa en el bag y no pudo compararse. La ausencia de una pareja registrada no identifica cuál fue su causa ni invalida por sí sola los mensajes comparados.

El intervalo mediano entre mensajes `/joint_states`, según el reloj del bag, fue de unos 0,059 s; hubo siete intervalos mayores de 0,5 s y el máximo fue de unos 3,111 s. El CSV del panel, basado en reloj monotónico, tuvo un intervalo máximo entre filas de unos 0,157 s durante la sesión. Estos datos no prueban continuidad perfecta y no identifican por sí solos el origen de los saltos de tiempo.

La última pose del tubo en el CSV del panel fue `(0,799263248; 0,764766211; 0,070000212)` m, con coseno de verticalidad `1,0`. Respecto al centro nominal B `(0,800; 0,765; 0,070)` m, el error horizontal calculado es aproximadamente **0,773 mm**. Es una medida de colocación del modelo cinemático en esta corrida, no un error de agarre ni un resultado físico.

## Estado

El paso 1 queda completado con dos ciclos nominales registrados desde arranques independientes y observados por Royer. El fallo de telemetría del intento intermedio y los saltos de tiempo siguen documentados como límites de repetibilidad; dos corridas terminadas no demuestran que la causa se haya resuelto. El siguiente bloque planificado es revisar marcos, TCP, poses y alcanzabilidad del modelo vigente.
