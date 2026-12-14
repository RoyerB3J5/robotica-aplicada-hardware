# Contexto para continuar el proyecto

## Actualización: prueba visual informada y registro del 1 de diciembre

Royer informó que su última prueba completó el recorrido sin choques observados. Se identificó como candidato el registro más reciente `robot_sim/ensayos_experimentales/visual_20261201_162719_Zm7Cj6`, pero Royer no indicó el identificador de carpeta: la correspondencia con su observación **no está confirmada**. Conservar ambas evidencias por separado.

En ese registro, el bag es legible (`ros2 bag info`, 37.462 mensajes) y contiene la secuencia `PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO,entregado,ninguna`. Después constan una parada y solicitud de reinicio, que informa que deben reiniciarse escena y coordinador; no queda demostrado un nuevo ciclo tras restaurar la escena. En la liberación, el centro registrado del tubo era `(0,800217927, 0,764934289, 0,070000212)` m; respecto al centro nominal `(0,800, 0,765, 0,070)` m, error horizontal ≈0,228 mm, altura ≈+0,0002 mm y coseno de verticalidad 1,0. La sujeción y depósito son cinemáticos por evento; el bag no demuestra contacto, fuerza, estabilidad física ni ausencia de colisiones.

Los siete hashes guardados al inicio para planta, guardia, reloj monotónico, escena, coordinador, mux y envoltorio de panel coinciden con sus archivos actuales. No se guardaron hashes de las mallas ni del archivo principal del panel; la comprobación no acredita una identidad integral de todos los recursos. No se identificó video en la carpeta examinada.

El bag incluye con mensajes odometría, escaneo, cuatro estados articulares y sus consignas automáticas/autorizadas, pinza/tubo, modos, fases, navegación, reloj y guardia. No incluye `/joint_states`; las cuatro juntas están registradas en canales String separados, lo que no cumple literalmente ese punto del contrato propuesto. Los canales manuales de articulaciones y pinza tienen cero mensajes: este ciclo automático no prueba esos mandos. Los sellos ROS usan reloj de pared y el registro aún presenta saltos de hasta ≈2,3 s; el tiempo de simulación se registra aparte. La duración del bag (134,48 s en ese reloj) no debe interpretarse como tiempo monotónico de ejecución. La causa de los saltos UTC no se identificó; una corrida completa no prueba repetibilidad ni elimina ese límite.

**Evaluación:** Hito 03 permanece abierto. Para la variante actual faltan como mínimo un segundo ciclo nominal desde escena restaurada y con registro; pruebas de parada durante viaje y manipulación, pérdida/reconexión y pausa sin reanudación, fallos de toma/entrega y restauración desde escena conocida; regresión de mandos manuales/foco y comprobación de los interbloqueos en esta versión. También faltan una comprobación de colisiones según el plan, evidencia reproducible de los recursos, cobertura o decisión explícita sobre `JointState`, y cotejar la observación visual con el ensayo concreto. Las pruebas históricas de otra versión no sustituyen estas verificaciones.


**Última actualización:** 1 de diciembre de 2026. Este documento resume acuerdos e historial. **Para el estado más reciente y el traspaso a otra IA, leer primero [Traspaso y pendientes del Hito 03](TRASPASO_HITO_03_2026-12-01.md).** Los resultados antiguos de cada paso no prueban que la versión integrada actual esté validada.

## Proyecto y objetivo

Curso de Robótica Aplicada de Ingeniería Mecatrónica, Universidad Nacional de Trujillo. El equipo desarrolla un manipulador móvil autónomo con base 4WD skid-steering, brazo de 4 GDL y pinza para trasladar un tubo entre dos estaciones de laboratorio clínico. La demostración debe incluir control, simulación, interfaz y, si el avance lo permite, el prototipo físico.

Royer (Boni) lidera programación e integración ROS 2, simulación, interfaz y conexión con hardware. Mauri lidera el firmware ESP32; Renzo R. trabaja en base, odometría, alcanzabilidad y atraque; César aporta modelos MATLAB; Gustavo lleva el brazo mecánico y Renzo C. participa en metrología y documentación. El reparto está sujeto a los acuerdos actuales del equipo.

La Raspberry Pi supervisará la misión y el ESP32-S3 cerrará los lazos de control. Se prevé seguimiento por odometría de encoders e IMU durante el recorrido y atraque final con LiDAR. El PID de velocidad de ruedas permanece activo durante el atraque. Confirmar si habrá cuatro canales de motor independientes o dos por lado. El LiDAR real disponible es el D500 con sensor STL‑19P. También se cuenta con una Raspberry Pi. Confirmar disponibilidad y conexión del ESP32 y la IMU antes de pruebas físicas.

## Preferencias de colaboración

- Antes de implementar cada avance, explicar al usuario qué se hará y cómo se comprobará para que lo revise. Una vez aprobado, implementar dentro de ese alcance. Explicar el código nuevo de forma general y proporcionar instrucciones claras para cualquier prueba visual que haga el usuario.
- Usar subagentes solo cuando aporten al avance. Reutilizar los agentes ya existentes por función; no crear duplicados de orquestador, arquitecto, implementador o revisor. Activar **un subagente a la vez** y dejarlo concluir antes de activar otro. Si un agente previo no está disponible en la sesión, indicarlo y usar el mecanismo disponible sin suponer que conserva estado.
- Modelos solicitados: orquestación y arquitectura **GPT-6.2 Sol Medium**; implementación, revisión de código, pruebas y documentación **GPT-6.1 Terra Medium**. Ajustarse también a las herramientas y políticas de la sesión.
- Realizar únicamente las pruebas necesarias y suficientes. El usuario prefiere participar en las comprobaciones visuales de CoppeliaSim y de la interfaz. Informar resultados reales, limitaciones y pruebas pendientes.
- El usuario indicó expresamente que **frontend-a-tu-manera no corresponde a este panel**. La interfaz aprobada utiliza PyQt5 y rclpy.

## Fuentes y carpetas

| Recurso | Uso |
|---|---|
| [Plan general](Planning_proyecto_robotica.md) y [Hito 02](Hito_02_Plan.md) | Objetivos, arquitectura, cronograma y entregas. |
| [contexto](../contexto/) | Reparto de tareas, Excel, borrador del artículo y esquema general. |
| [contexto_2](../contexto_2/) | Scripts MATLAB y documentación de referencia. No usar su ros2_ws ni sus dibujos como modelo del robot. |
| [dibujo_brazo_2](../dibujo_brazo_2/) | Fuente actual del brazo y los dedos separados. `dibujo_brazo` conserva el modelo anterior como referencia histórica. |
| [ros2_ws](../ros2_ws/) | Workspace activo creado por Royer. `brazo_4gdl_description` instala una copia del URDF y mallas. `brazo_4gdl_coppelia` contiene la escena, el puente y el panel. |
| [Diagnóstico de rueda](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/DIAGNOSTICO.md) | Trazas de rueda apoyada y suspendida. |

Los PDF de avance y del multiplexor en contexto_2 eran punteros Git LFS en la última revisión. Confirmar su contenido real si se necesitan.

## Estado y validación

1. **Hito 01.** El brazo se visualizó en RViz y el usuario confirmó el movimiento de sus cuatro articulaciones. Se compararon 15 poses del URDF con la cinemática MATLAB. ROS 2 y CoppeliaSim intercambiaron una consigna y un escaneo virtual en una escena de prueba. [Pasos 1 y 2](Hito_01_Pasos_1_y_2.md) · [Paso 3](Hito_01_Paso_3.md) · [Paso 4](Hito_01_Paso_4.md).
2. **Hito 02, pasos 1 y 2.** Existe una base 4WD provisional y se ensayaron rueda y cintura con física. Con 0,12 N·m provisional por rueda, la prueba de una rueda apoyada pasó en dos repeticiones; con 0,0015 N·m hubo deriva incluso con consigna cero, sin causa establecida. No extrapolar esos pares al motor real. El escaneo y las oclusiones se ampliaron en el paso 3. [Registro](Hito_02_Pasos_1_y_2.md).
3. **Paso 3.** ROS 2 manda velocidad a la base virtual, recibe pose y velocidades medidas y publica 61 rayos del LiDAR simulado. Se verificaron avance, retroceso, giro y parada, y Royer confirmó visualmente la maniobra. El giro solicitado de 0,7 rad/s produjo aproximadamente 0,39–0,42 rad/s en dos corridas; falta calibración. La odometría es pose y velocidad del simulador, pendiente la estimación con encoders e IMU. El LiDAR virtual cubre −1,5 a +1,5 rad y aún no modela 360°, ruido ni latencia del D500. [Registro y evidencias](Hito_02_Paso_3.md).
4. **Paso 4.** Panel PyQt5 conectado a ROS 2 con mando sostenido, parada, consigna de cintura, estados, historial y CSV. Royer informó el 28 de noviembre que probó el panel y que funcionó correctamente. La prueba integrada verificó avance, retroceso, parada al soltar y perder foco, rechazo de cintura durante marcha y pérdida/reconexión de telemetría. No se documentó una prueba individual del teclado ni estabilización específica de cintura en +0,35 rad. [Registro](Hito_02_Paso_4.md).

El escenario de simulación usa par máximo provisional de 0,12 N·m por rueda, dimensiones y parámetros aún no medidos. El panel actual controla solo los tópicos de simulación. La pausa exige una orden cero nueva para rearmar el mando.

## Ejecución histórica del banco Hito 02

Para la misión actual del Hito 03 utilizar el [README de misión](../ros2_ws/src/brazo_4gdl_coppelia/hito_06/README.md) y las advertencias del [traspaso](TRASPASO_HITO_03_2026-12-01.md). Los comandos siguientes corresponden al banco anterior de base, no al ciclo automático A → B.

En terminal 1 de Ubuntu/WSL:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base
bash ejecutar.sh --visual
```

En terminal 2:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base
bash panel/ejecutar.sh
```

Ambos usan ROS_DOMAIN_ID 83 y ROS_LOCALHOST_ONLY=1 por defecto. [Instrucciones del panel](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel/README.md) y [banco de base](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/README.md). Los registros de sesión del panel se guardan en una ruta temporal indicada en la ventana.

## Convenciones y pendientes técnicos

- En ROS y el URDF, los ángulos articulares se expresan en radianes. Para convertir de URDF a la convención MATLAB actual usar `[q1, pi/2-q2, -q3, -q4]`. El eje longitudinal de herramienta corresponde a X en DH y Z en el TCP del URDF. La suma de cotas verticales del modelo actual es 437,6 mm. La postura de viaje antigua de MATLAB excede el límite del codo del URDF y requiere sustitución.
- La base definitiva aún debe llegar. Confirmar geometría, vías, masas, contacto, montaje del brazo y altura/orientación del LiDAR. El simulador usa actualmente 0,20 × 0,14 m para chasis, frente a 0,19 m de ancho en el Excel.
- **Hito 03; paso 3 implementado, requiere nueva aceptación integrada.** Pasaron ensayos aislados históricos A y B, pero la revisión visual posterior detectó que el tubo no quedaba bien dentro de la pinza y posibles contactos. La toma fue modificada después de esos ensayos; no considerar cerrada su validación visual ni extrapolar los resultados previos. Actualmente se consulta colisión del robot con tubo y estaciones durante la preparación, sin garantía continua ni de coincidencia con las mallas visuales. B iniciaba directamente en B y no representa navegación A→B. El paso 2 (mando manual de cuatro juntas) fue confirmado por Royer. Consultar [paso 3](Hito_03_Paso_3.md), [paso 7](Hito_03_Paso_7.md) y el [traspaso actual](TRASPASO_HITO_03_2026-12-01.md).
- **Hito 03; paso 4 implementado y verificado automáticamente.** Pasó un ensayo aislado A→B cargado: parada manual, rechazo seguro de comando inválido, parada ante odometría ausente, rearme explícito, toma/elevación y llegada con 5,0 mm/1,5° de error; el tubo permaneció sujeto y vertical. Queda la revisión visual de Royer para confirmar holguras/choques y cerrar los puntos provisionales del paso 1. No incluye evitación LiDAR; el arbitraje manual/automático se implementó posteriormente en el paso 5. Consultar [registro del paso 4](Hito_03_Paso_4.md) y [evidencia](evidencias_hito_03/paso_4_2026-11-29.txt).
- **Hito 03; paso 5 implementado, aceptación pendiente.** El coordinador y árbitro completaron una misión aislada hasta `FINALIZADO,entregado`; una prueba ROS sintética comprobó exclusividad de fuentes y parada enclavada. Faltan pruebas de fallos, parada, pausa y reinicio en simulación y revisión visual al cierre. El panel de misión y rosbag corresponden al paso 6. Detalles en el [registro del paso 5](Hito_03_Paso_5.md).
- **Hito 03; paso 6 implementado, aceptación visual pendiente.** El panel incorpora modo, fase, inicio, parada y solicitud de reinicio, y se preparó un registro rosbag. Pasaron pruebas puntuales Qt, ROS con árbitro y lectura de un bag sintético. En el cierre verificar la interfaz con CoppeliaSim, el ciclo registrado y la presencia de todos los tópicos. Consultar [registro del paso 6](Hito_03_Paso_6.md).
- **Hito 03; paso 7 en curso, hito sin cerrar.** Dos ciclos aislados completaron la entrega, con bags legibles; pasaron paradas durante viaje y aproximación, pausa con no reanudación y regresión del panel. Se corrigió la coordinación de estabilidad y el informe de rechazos. Hubo intentos fallidos por cortes simultáneos de datos de unos 2,4–3,4 s y `brazo_no_estable_q2`; la causa aún no se ha demostrado y no se garantiza repetibilidad sostenida. Pendiente la revisión visual de Royer, recuperación desde escena reiniciada y revisión de holguras/colisiones y condiciones finales. Consultar [registro del paso 7](Hito_03_Paso_7.md).
- **Corrección tras revisión visual:** se elevó la aproximación y se prohíben contactos detectados de dedos con el tubo durante la toma; se añadió despeje corto, avance principal hacia delante y ajuste de la parada B. Una misión aislada terminó con entrega y 393 consultas sin choques detectados durante las fases muestreadas. Pendiente nueva revisión visual y explicación de las interrupciones de datos; consultar actualización al inicio del [paso 7](Hito_03_Paso_7.md).
- En paralelo quedan primer escaneo del STL‑19P real en Raspberry Pi, IMU/ESP32 en banco, definición de UART, calibración de encoders y PID, y validación de la carga del brazo. El protocolo de comparación y los umbrales experimentales siguen por acordar con el equipo.
- Los scripts de MATLAB son referencia matemática. Las funciones necesarias en ROS 2 se implementarán y contrastarán progresivamente en Python. Los lazos físicos de bajo nivel irán en el ESP32.

## Indicaciones para el siguiente chat

Leer primero [el traspaso actual](TRASPASO_HITO_03_2026-12-01.md), este archivo y los registros relacionados. Revisar el estado real del workspace y de los subagentes disponibles. Si el usuario ya indicó qué desea, continuar dentro de ese alcance; para un bloque nuevo no aprobado, explicar la propuesta antes de implementarlo. No dar por comprobado el hardware ni la misión completa a partir de las pruebas virtuales. Mantener actualizados los registros con decisiones, comandos, evidencias y resultados efectivos.
