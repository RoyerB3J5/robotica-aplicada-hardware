# Paso 3: estimador experimental de bordes y atraque

**Fecha:** 11 de diciembre de 2026. **Estado: revisión visual nominal satisfactoria; el candidato no está aceptado como detector robusto ante toda oclusión.** El Hito 03 continúa dado por completo por decisión de Royer. El [candidato anterior](PASO_3_CANDIDATO_REFERENCIA_LATERAL_2026-12-11.md), sus fallos y los registros históricos se conservan.

**Incidencia posterior:** Royer no vio las ventanas al intentar abrir el banco. Tras reiniciar WSL pudo visualizarlas. No se confirmó la causa específica del problema gráfico. Ver [diagnóstico y pruebas](INCIDENCIA_ARRANQUE_VISUAL_BORDES_2026-12-11.md).

## Qué cambió

La variante [carro_h03_ros_paso3_bordes.lua](../version_robot_sim_h03/robot_sim/carro_h03_ros_paso3_bordes.lua), SHA-256 `40409545b61d695726c10b54edac8fa246835c130c5a04ddcef4240c3d8b1df4`, agrupa puntos por dirección del rayo, promedia sus mediciones, ajusta la cara e infiere un borde a medio paso angular entre el último rayo observado y el siguiente. Comprueba que el ancho estimado de la cara nominal de 200 mm esté entre **196 y 206 mm** antes de calcular la corrección o reanclar la odometría. Una referencia incompatible bloquea y comunica `docking_referencia_lateral_insuficiente`; una referencia ausente o la falta de convergencia producen motivos propios. No se relajaron las tolerancias de agarre, entrega o vigilancia.

Para reducir ruido del **modelo geométrico simulado**, se recogen 40 muestras espaciadas 0,1 s de tiempo de simulación, tras esperar que la base deje de moverse. El muestreo se reparte entre callbacks para seguir publicando telemetría. Por ello, durante cada medición de atraque debe esperarse una parada deliberada de unos cuatro segundos de simulación, además del tiempo de espera y las posibles correcciones. Los 40 barridos son muestras de este simulador y su modelo de ruido; no son validación de un LiDAR real.

La primera versión de este estimador calculaba los 40 barridos en un solo callback. Una misión completó, pero otra se interrumpió por `simulacion_o_telemetria_ausente` cerca de un periodo sin publicaciones. Es compatible con bloqueo o retraso de la planta, aunque no se demostró la causa. La variante de aquella prueba se conserva como `carro_h03_ros_paso3_bordes_bloqueante.lua`; el candidato actual reparte la adquisición. No se ampliaron los plazos de vigilancia.

El [lanzador visual separado](../version_robot_sim_h03/robot_sim/iniciar_mision_visual_bordes.sh) usa el candidato y crea carpetas `visual_bordes_*`. El lanzador anterior sigue usando `carro_h03_ros_mision.lua`, cuyo hash permanece `29b7b6cd30c1d1e378a8810bb406d080fc4c0d8f8ba7dd5070e47bb908f1c077`. La versión anterior conserva la limitación de visibilidad parcial. El lanzador nuevo guarda hashes de la planta, componentes, panel, mallas y del propio lanzador.

## Pruebas realizadas

1. **Control aislado del Lua:** [probar_paso_3_bordes.py](probar_paso_3_bordes.py) verificó cara completa, referencia ausente, no convergencia, caras parciales de 50, 100 y 190 mm, parada de la medición mientras la base se mueve y toma progresiva. Para las parciales ensayadas se observó bloqueo antes de reanclar la odometría. El control sin ruido del escáner geométrico devolvió anchura estimada de 197,372 mm.
2. **Rejilla estática:** con el candidato actual, 54 configuraciones geométricas de A/B y diez semillas por configuración (540 casos con ruido) produjeron anchuras de 197,142 a 202,186 mm y ningún rechazo. El máximo error lateral estimado fue 2,005 mm y uno de los 540 casos superó 2 mm. Una rejilla equivalente sin ruido y con la versión anterior del mismo estimador produjo 197,306–201,972 mm y máximo de 1,082 mm; el cambio posterior afectó la forma temporal de adquirir datos, no el estimador. Las simulaciones sin ruido repiten geometría entre semillas. El estudio es acotado y no establece una garantía estadística general. Reproducción con [calibrar_ancho_referencia.py](calibrar_ancho_referencia.py), `RA_MODELO_ATRAQUE=carro_h03_ros_paso3_bordes.lua` y `RA_CALIBRACION_MUESTRAS=40`.
3. **Misión completa con panel fuera de pantalla:** [corrida 1](../version_robot_sim_h03/robot_sim/ensayos_experimentales/ros_20261211_023945_iZH9L0/) y [corrida 2](../version_robot_sim_h03/robot_sim/ensayos_experimentales/ros_20261211_024133_XrtAsD/) llegaron a `FINALIZADO,entregado`. Sus bags pasaron `PRAGMA quick_check` en copia temporal y contienen `/joint_states`. La última pose del tubo reportada por el panel quedó a unos 0,111 y 0,173 mm del centro nominal B, respectivamente. Son errores de colocación del modelo, no de agarre ni mediciones físicas. Las dos corridas usan el hash del candidato actual; no son una demostración visual de ausencia de contactos.
4. **Pérdida y cara parcial integradas:** con el mismo candidato, un coordinador de prueba y pantalla virtual, la [media cara inyectada](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_024037_iVgVuY/) produjo `error,docking_referencia_lateral_insuficiente,A`; el [escaneo ausente](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_024102_W3KrZL/) produjo `error,docking_sin_referencia,A`. En ambos se observó consigna autorizada cero y ninguna llegada durante dos segundos; ambos bags pasaron `quick_check`. No se usó el panel ni el coordinador completo en esas dos inyecciones.

## Límite detectado

El ancho compatible no demuestra que se vean los dos bordes verdaderos ni identifica inequívocamente la estación. En una prueba aislada, una franja sintética de **195 mm** fue aceptada y se declaró llegada con error lateral real simulado de **2,5 mm**. El modelo no puede distinguir siempre una oclusión pequeña de una cara completa con la información utilizada. El resultado de 540 casos tampoco demuestra que nunca se superen los 2 mm; efectivamente uno los superó. Quedan por estudiar identidad del tablero, obstáculos, oclusiones pequeñas y validación independiente de bordes. La revisión visual nominal no demuestra esos casos ni ausencia continua de colisiones.

## Revisión visual de Royer

Royer informó que pudo visualizar la ejecución, que el traslado se realizó correctamente y que no observó choques ni problemas. La [corrida visual](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_bordes_20261211_232537_Xv1PGc/) registró `llegado,docking_convergido` en A y B y `FINALIZADO,entregado,ninguna`; posteriormente apareció `DETENIDO,bloqueado,operador`. El bag pasó `PRAGMA quick_check` en modo solo lectura, contiene 1.871 mensajes de `/joint_states` y su hash registrado de la planta coincide con el candidato. El panel reportó finalmente el tubo como `entregado` y la pinza abierta. Esta es una comprobación nominal; la ausencia de choques se basa en la observación del usuario y no en un registro continuo de contactos.

Los logs `mision.log`, `mux.log` y `joint_states.log` contienen excepciones asociadas a la finalización del contexto ROS. Los mensajes no tienen marca temporal suficiente para situarlos con precisión; el bag sí confirma que la misión había llegado al estado final. Queda pendiente mejorar o revisar el cierre de esos nodos y verificar que no se repitan errores al terminar.

Protocolo utilizado:

Desde una terminal Ubuntu/WSL, con otras instancias del banco cerradas:

```bash
cd /home/royerbj/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual_bordes.sh
```

Guardar `REGISTROS=...`, esperar escena y telemetría, elegir **AUTO** y pulsar **Iniciar misión**. Observar el desvío, las aproximaciones y paradas ante A y B, la pinza al tomar el tubo, su transporte y su colocación. La pausa de medición descrita arriba es esperada. Si se ve contacto, comportamiento inesperado o fallo, pulsar **PARAR** y anotar la fase. Al terminar, cerrar el panel y esperar `Registros guardados en: ...`; enviar la ruta, resultado y observaciones. No se pide provocar oclusiones manualmente en esta revisión nominal.
