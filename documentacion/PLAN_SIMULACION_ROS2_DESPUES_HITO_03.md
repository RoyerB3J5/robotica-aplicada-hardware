# Continuación de simulación y ROS 2 después del Hito 03

**Acuerdo actualizado el 12 de diciembre de 2026:** Royer considera completo el Hito 03 como base de simulación. El trabajo continúa con `version_robot_sim_h03/robot_sim` y se limita a simulación, ROS 2, interfaz, documentación y registros. La integración y las pruebas de hardware se dejan para después. La entrega no reabre la aceptación del Hito 03.

Fuentes: [plan general](Planning_proyecto_robotica.md), [revisión del paper](Revision_paper_2026-12-04.md), [estado y registros de la variante](../version_robot_sim_h03/robot_sim/ESTADO_H03_EXPERIMENTAL.md). El entorno acordado es CoppeliaSim 4.7, simROS2 y ROS 2 Humble; el panel es PyQt5 con `rclpy`. El banco es cinemático y la sujeción del tubo es por evento, sin validar fuerza o contacto físico.

## Punto de partida y alcance de la evidencia

- Royer informó un ciclo A→B visualmente satisfactorio. La carpeta candidata `visual_20261201_162719_Zm7Cj6` registra `FINALIZADO,entregado`, pero su asociación exacta con la observación no está confirmada.
- `/joint_states` se añadió después de aquella revisión visual inicial. Posteriormente se registraron dos misiones completas con el adaptador: ver avance del paso 1. Sus nombres y convención son propios del modelo; no se debe suponer equivalencia con el URDF anterior.
- El robot dispone de odometría, LiDAR geométrico y atraque simulados. La existencia de estas funciones no demuestra por sí sola su precisión general ni la comparación experimental solicitada por el paper.

## Orden de trabajo

| Paso | Trabajo | Resultado esperado |
|---|---|---|
| 1 | Consolidar el ciclo actual con `/joint_states` y repetir desde una escena nueva. | Dos registros asociados a la observación visual, con fases y datos articulares examinables; ver el protocolo siguiente. |
| 2 | Revisar marcos, TCP corregido, poses, límites y alcanzabilidad. | **Análisis fuera de línea realizado:** [resultados y límites](PASO_2_MARCOS_TCP_ALCANZABILIDAD_2026-12-11.md). Se documentaron poses, márgenes registrados y perturbaciones aisladas; quedan abiertas la validación independiente de marcos/TF y las colisiones. |
| 3 | Probar percepción, atraque y fallos en simulación. | **Listo para continuar:** la revisión visual nominal fue satisfactoria, dos misiones fuera de pantalla finalizaron y las inyecciones ensayadas de media cara y pérdida bloquearon. Se conserva la limitación conocida de oclusiones pequeñas y el candidato sigue separado de la versión original. [Pruebas, registro visual y límites](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md). |
| 4 | Comparar, en condiciones equivalentes, recorridos con odometría simulada y con corrección final de atraque. | **Listo para continuar por decisión de Royer:** [holgura y comparación nominal](PASO_4_COMPARACION_MISION_2026-12-12.md). Con odometría la toma falló y hubo intersecciones en un ensayo instrumentado; con atraque se completó la entrega sin monitor. Se conservan como límites la repetibilidad, las interrupciones de telemetría y la validación de la variante experimental de reposo. |
| 5 | Completar las funciones pertinentes del panel PyQt5. | **Listo para continuar:** [panel con pestañas](PASO_5_PANEL_PESTANAS_2026-12-12.md). Royer confirmó su distribución, estado y parada visibles, y recuperación de pose sin movimiento. |
| 6 | Preparar la documentación y los registros de simulación. | **Entrega documental preparada:** [guía de uso y evidencias](ENTREGA_SIMULACION_ROS2.md), con arranque, configuración, resultados y límites. No se ha ejecutado una nueva misión en esta preparación. |

Como parte de la preparación de la entrega, verificar en la versión entregada los casos pertinentes de parada, restauración y fallos de percepción o comunicación. Las pruebas históricas conservan su alcance y no se convierten automáticamente en resultados de la composición actual. No se fija un número de repeticiones para el experimento comparativo del paso 4 sin acordar el protocolo.

## Paso 1: prueba visual y registro de dos ciclos

**Paso 1 completado el 7 de diciembre:** la [primera corrida](REGISTRO_SIMULACION_2026-12-07_VISUAL_182502.md) y la [segunda corrida completa](REGISTRO_SIMULACION_2026-12-07_VISUAL_190027.md) llegaron a `FINALIZADO,entregado`; Royer informó que funcionaron bien. Los bags contienen `/joint_states` y permiten compararlo con las fuentes. El [intento intermedio](REGISTRO_SIMULACION_2026-12-07_VISUAL_184509.md) falló en `VIAJE_A` tras una vigilancia de simulación o telemetría: su causa permanece sin resolver y debe conservarse en el análisis de repetibilidad. Los saltos de tiempo observados en los bags no deben suponerse causa de ese fallo.

### Propósito

Observar la misión completa en la composición actual, que incluye el adaptador `/joint_states`, y conservar dos corridas con escena restaurada. El resultado visual y el examen de los datos son complementarios: `FINALIZADO` por sí solo no demuestra que no hubiera contactos ni que la telemetría fuera continua.

### Antes de empezar

1. En Ubuntu/WSL con pantalla WSLg y ROS 2 Humble, cierra otras instancias de CoppeliaSim y nodos del mismo banco para no mezclar publicadores. El lanzador usa el dominio ROS 143 por defecto y crea una carpeta nueva por ejecución.
2. Abre una terminal de Ubuntu y ejecuta exactamente:

```bash
cd /home/royerbj/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual.sh
```

3. Guarda la ruta que aparece tras `REGISTROS=`. Espera a que estén abiertos la escena y el panel y este muestre telemetría reciente. La escena debe mostrar robot, obstáculo, estaciones A y B y tubo en A.

### Primera corrida

1. Selecciona **AUTO**, espera la confirmación del modo y pulsa **Iniciar misión**.
2. Observa el recorrido y la evasión del obstáculo; el acercamiento a A; la posición del tubo entre los dedos, la bajada y la elevación; el transporte con el tubo vertical; y la aproximación, liberación y retirada en B. Cuando sea posible, mira la pinza desde arriba y de lado.
3. Lo esperado es la secuencia `PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO`, con el tubo entregado en B y sin contactos visibles. Si aparece un choque, movimiento inesperado o fallo, pulsa **PARAR**, anota la fase y no continúes esa corrida como si hubiera pasado.
4. Al terminar, cierra el panel para cerrar el banco y espera en la terminal `Registros guardados en: ...`. Si se interrumpe con Ctrl-C, espera igualmente el cierre. No cierres la terminal antes de ese mensaje para permitir que el bag termine de escribirse.

### Segunda corrida

Si la primera terminó normalmente y no observaste un problema, ejecuta otra vez los dos comandos de arranque. El nuevo proceso genera una escena y una carpeta nuevas. Repite la misión desde A y anota la segunda ruta. Si la primera falla o hay contacto visible, conserva su ruta y observaciones y espera el análisis antes de repetir.

### Qué debe enviar Royer y qué se comprobará después

Enviar las rutas `REGISTROS=...` de las corridas y, para cada una, si terminó en `FINALIZADO`, si el tubo quedó en B y si se observó contacto o algún comportamiento extraño; indicar la fase cuando sea posible. Un video es útil si está disponible, pero no es obligatorio para realizar la prueba.

Con esos datos se revisarán los logs y bags: cierre legible, fases, `/ra_sim/odom`, `/ra_sim/scan`, estados articulares originales y `/joint_states` con los cuatro nombres `robot_sim_q1` a `robot_sim_q4`, posiciones y velocidades. Se comprobará su continuidad durante las fases, comparando marcas y valores con las fuentes cuando haya muestras coincidentes. Las marcas ROS usan reloj de pared y pueden presentar saltos; un hueco aparente del bag requiere análisis antes de atribuirlo a una interrupción real. La mera presencia de mensajes o un proceso vivo no demuestra continuidad.

### Límites de la prueba

La observación es visual y el modelo es cinemático: no demuestra fuerza de agarre ni ausencia continua de colisiones. Las muestras articulares aisladas anteriores no prueban el ciclo completo actual. Los hashes que guarda el lanzador identifican varios archivos, pero no todas las mallas ni el módulo principal del panel; conservar las carpetas originales y no afirmar identidad integral de recursos a partir de esos hashes.

## Estado de esta preparación

El 7 de diciembre se revisó estáticamente `iniciar_mision_visual.sh`: arranca el adaptador y registra `/joint_states` junto con los canales de misión. Los dos ciclos posteriores y su análisis se registran en el avance del paso 1 al inicio de esta sección.
