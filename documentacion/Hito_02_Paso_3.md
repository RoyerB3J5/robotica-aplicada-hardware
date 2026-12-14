# Hito 02 · Paso 3. Movimiento de la base con ROS 2

**Resultado** · Dos corridas automáticas en CoppeliaSim Edu 4.7 y ROS 2 Humble verificaron avance, retroceso, giro, parada, límite de velocidad y parada por ausencia de comandos. La prueba usa un par máximo provisional de 0,12 N·m por rueda y geometría de carro provisional.

| Medición | Corrida 1 | Corrida 2 |
|---|---:|---:|
| Avance solicitado 0,08 m/s | 0,08015 m/s | 0,08008 m/s |
| Retroceso solicitado −0,08 m/s | −0,07971 m/s | −0,07969 m/s |
| Giro solicitado +0,7 rad/s | +0,3934 rad/s | +0,4161 rad/s |
| Rayo frontal inicial | 0,99996 m | 0,99992 m |
| Rayo hacia bloque delante de estación B | 0,72927 m | 0,72930 m |
| Consulta independiente a estación B detrás | 1,13954 m | 1,13935 m |

El giro medido difiere de la consigna. La cinemática skid-steering, la fricción y el deslizamiento de esta base provisional no están calibrados. La odometría publicada se calcula a partir de la pose y velocidad que devuelve CoppeliaSim. La estimación mediante encoders e IMU corresponde a la integración posterior.

El puente recibe `/ra_sim/cmd_vel`, calcula consignas de ruedas izquierda y derecha y publica mediciones de la escena. Un adaptador publica `JointState` con la marca de tiempo de medición y las transformaciones `odom → base_link → ra_laser`. La prueba de pausa confirmó que el movimiento queda deshabilitado al reanudar hasta recibir una nueva consigna cero; tras ella, se puede mandar movimiento de nuevo. Con silencio de más de 0,5 s se manda velocidad cero.

El sensor simulado publica 61 rayos en el sector de −1,5 a +1,5 rad. Incluye objetos de la escena y devuelve el más cercano en cada dirección. Quedan por modelar la cobertura de 360°, el ruido y la respuesta del STL‑19P físico.

## Evidencia y repetición

- [Análisis de la primera corrida](evidencias_hito_02_paso_3/corrida1/analisis.log) y [gráfica](evidencias_hito_02_paso_3/corrida1/datos.png).
- [Análisis de la segunda corrida](evidencias_hito_02_paso_3/corrida2/analisis.log) y [gráfica](evidencias_hito_02_paso_3/corrida2/datos.png).
- [Instrucciones del banco de simulación](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/README.md).

Las velocidades, posiciones y rangos de ambas corridas se guardaron en los CSV junto a sus gráficas. El 28 de noviembre de 2026, Royer confirmó visualmente que el carro avanzó, retrocedió, giró y se detuvo correctamente mediante los comandos indicados.
