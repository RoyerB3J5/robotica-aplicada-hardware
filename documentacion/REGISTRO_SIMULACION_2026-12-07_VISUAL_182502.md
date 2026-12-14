# Paso 1 de continuación: primera corrida visual con `/joint_states`

**Fecha:** 7 de diciembre de 2026. **Resultado visual informado por Royer:** la misión terminó, el tubo llegó a B y no observó choques ni problemas de movimiento. La observación corresponde expresamente al registro [visual_20261207_182502_BVKuFD](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_20261207_182502_BVKuFD/). Se trata de la primera de las dos corridas previstas desde una escena nueva; falta la segunda.

## Registro y versión

El lanzador utilizó ROS_DOMAIN_ID 143. El log de rosbag informa que la grabación se detuvo y escribió los mensajes pendientes; `metadata.yaml` y `bag_0.db3` están presentes. Una copia temporal del archivo SQLite pasó `PRAGMA quick_check`; la revisión no modificó el bag original. Los nueve hashes guardados en `versiones.sha256` coinciden con los archivos actuales. El manifiesto no incluye todas las mallas ni el módulo principal del panel, por lo que no prueba la identidad completa de todos los recursos.

Al cierre aparecen excepciones de rclpy en los logs del coordinador (`RCLError`, contexto no válido) y del adaptador (`ExternalShutdownException`). Son compatibles con la terminación de procesos al cerrar el banco; los logs no contienen tiempo que permita demostrar su instante exacto. La secuencia del bag llegó a `FINALIZADO` y después a `DETENIDO,bloqueado,operador`; no se infiere un fallo en la misión a partir de esos mensajes de cierre.

## Misión y datos

El bag registra la secuencia `INACTIVO → PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO,entregado,ninguna`, con sus subfases. Se registraron 4.231 mensajes `/joint_states` y 4.236 mensajes en cada canal `q1_estado` a `q4_estado`, `/odom` y `/scan`. En los 4.231 mensajes articulares examinados se encontraron los cuatro nombres esperados, cuatro posiciones y cuatro velocidades finitas, sin esfuerzos; todos pudieron emparejarse por sello con los cuatro canales originales y sus valores coincidieron dentro de la tolerancia de 1e-8. Los sellos de los mensajes examinados crecieron en el orden registrado.

Hubo mensajes `/joint_states` registrados en todas las fases, incluidas preparación, ambos viajes, toma, entrega y finalización. El intervalo mediano entre mensajes, según el reloj de registro del bag, fue aproximadamente 0,061 s. Se encontraron cinco intervalos mayores de 0,5 s; tres ocurrieron en espera y dos durante la misión: aproximadamente 3,045 s en `VIAJE_A` y 3,050 s en `VIAJE_B`. En esos dos intervalos el tiempo de simulación registrado avanzó aproximadamente 0,35 s y 0,30 s respectivamente. El CSV del panel, basado en reloj monotónico, tuvo un intervalo máximo entre filas de 0,177 s durante toda la sesión. Esta diferencia es compatible con los saltos de reloj de pared observados anteriormente, pero no demuestra por sí sola que todos los procesos y mensajes fueran continuos, ni identifica la causa. No se declara continuidad perfecta.

La última pose del tubo registrada en el CSV del panel fue `(0,801726492; 0,765180471; 0,070000212)` m, con coseno de verticalidad `1,0`. Frente al centro nominal B `(0,800; 0,765; 0,070)` m, la diferencia horizontal calculada es aproximadamente **1,736 mm**. Es una medición del modelo cinemático de esta corrida; no es una medida física ni un error de agarre.

## Pendiente

Repetir el ensayo desde una escena nueva y guardar la ruta de la segunda corrida; después revisar su resultado visual y su bag. El modelo de sujeción es por evento y la revisión visual no prueba ausencia continua de colisiones o fuerza de agarre. Investigar los saltos de reloj con pruebas específicas solo si afectan las decisiones o el análisis posterior; no relajar vigilancias por este resultado.
