# Entrega de simulación y ROS 2

**Fecha:** 12 de diciembre de 2026. Esta entrega reúne instrucciones y registros existentes para continuar con `version_robot_sim_h03/robot_sim`. El Hito 03 y los pasos 3, 4 y 5 se dan por listos para continuar según lo acordado con Royer; los límites de cada evidencia se mantienen abajo.

## 1. Qué contiene

El banco usa CoppeliaSim y ROS 2 para simular un carro con brazo y pinza que toma un tubo en A y lo traslada a B. El panel permite seleccionar el modo, operar la misión, mandar movimientos manuales, guardar poses medidas y consultar el diagnóstico. El recorrido con corrección de atraque usa el candidato experimental de bordes del paso 3.

El modelo es **cinemático** y la sujeción del tubo se representa por un evento. Los valores registrados proceden de la simulación: no son mediciones de sensores reales ni demuestran fuerza de agarre o ausencia continua de colisiones.

| Componente | Ubicación |
|---|---|
| Lanzador visual de la versión con bordes | [iniciar_mision_visual_bordes.sh](../version_robot_sim_h03/robot_sim/iniciar_mision_visual_bordes.sh) |
| Planta y detección de bordes | [carro_h03_ros_paso3_bordes.lua](../version_robot_sim_h03/robot_sim/carro_h03_ros_paso3_bordes.lua) |
| Escena de arranque | [escena_h03_experimental.lua](../version_robot_sim_h03/robot_sim/escena_h03_experimental.lua) |
| Panel con pestañas | [panel_robot_sim_bordes.py](../version_robot_sim_h03/robot_sim/panel_robot_sim_bordes.py) y [panel_paso5.py](../version_robot_sim_h03/robot_sim/panel_paso5.py) |
| Coordinador de misión | [mision_robot_sim_h03.py](../version_robot_sim_h03/robot_sim/mision_robot_sim_h03.py) |
| Adaptador articular | [adaptador_joint_states.py](../version_robot_sim_h03/robot_sim/adaptador_joint_states.py) |
| Árbitro de mandos | [mux.py](../version_robot_sim_h03/ros2_ws/src/brazo_4gdl_coppelia/hito_05/mux.py) |
| Directorio de ensayos | [ensayos_experimentales](../version_robot_sim_h03/robot_sim/ensayos_experimentales/) |

El lanzador visual original `iniciar_mision_visual.sh` utiliza otra planta. Para esta entrega se identifica expresamente el **lanzador de bordes** de la tabla; las variantes de comparación del paso 4 son ensayos separados.

## 2. Requisitos y arranque

Entorno utilizado: Ubuntu 22.04 en WSL con interfaz gráfica WSLg, ROS 2 Humble en `/opt/ros/humble`, CoppeliaSim Edu 4.7.0 rev. 4 con `simROS2`, Python del sistema y PyQt5. El lanzador usa por defecto `/home/royerbj/CoppeliaSim_Edu_V4_7_0_rev4_Ubuntu22_04`; para otra ubicación puede indicarse `COPPELIASIM_DIR` apuntando al directorio que contiene `coppeliaSim.sh`. La configuración ROS predeterminada usa dominio 143 y comunicación local.

En una terminal de Ubuntu, con otras instancias de CoppeliaSim y del banco cerradas:

```bash
cd ~/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual_bordes.sh
```

La terminal muestra `REGISTROS=...`. Conservar esa ruta y esperar a que se abran la escena y el panel y que el panel indique datos recientes. Si aparece una ventana de bienvenida, cerrarla para ver la escena. El arranque crea una carpeta nueva para cada ejecución.

## 3. Uso del panel y cierre

- La cabecera muestra conexión, modo y estado de misión. `PARAR` solicita la parada de la simulación desde cualquier pestaña.
- En **Misión**, elegir `AUTO`, esperar la confirmación e iniciar la misión. Una ejecución nominal recorre A, toma el tubo, viaja a B, lo entrega y debe mostrar `FINALIZADO`.
- En **Control manual**, seleccionar el modo manual y utilizar los controles habilitados. Las órdenes articulares se envían de una en una y están sujetas a los interbloqueos del panel y del banco.
- En **Poses** se guardan posiciones articulares medidas con nombre. `Recuperar valores` solo carga los campos de Control manual; **no mueve el brazo**. Las poses se almacenan en `robot_sim/poses_panel_sim.json` cuando se guarda la primera; sus valores y límites corresponden a este modelo de simulación.
- **Diagnóstico** muestra navegación, escaneo simulado y gráficas. Al reducir la ventana puede desplazarse cada pestaña.

Al terminar, cerrar el panel y esperar en la terminal `Registros guardados en: ...`. Si se usa `Ctrl-C`, esperar igualmente ese mensaje antes de cerrar la terminal. La opción **Solicitar reinicio** no restaura por sí sola toda la escena: para otro ciclo desde el estado inicial, cerrar el banco y volver a ejecutar el lanzador.

## 4. Registros de cada ejecución

La carpeta indicada por `REGISTROS=` contiene normalmente:

| Archivo o carpeta | Contenido |
|---|---|
| `bag/` | rosbag2 SQLite con estados de misión, navegación, odometría, scan, articulaciones y mandos registrados. |
| `resultado_mision.csv` | Muestras del modelo: tiempo de simulación, poses `real` y odometría, velocidad, fase, articulaciones y tubo. |
| `panel.csv` | Datos y consignas observados por el panel durante la sesión. |
| `versiones.sha256` y `configuracion.txt` | Hashes de los archivos incluidos por el lanzador y configuración de esa sesión. |
| `coppelia.log`, `mision.log`, `mux.log`, `joint_states.log`, `panel.log`, `bag.log` | Salida de los procesos para revisar arranque, ejecución y cierre. |

Para inspeccionar un bag en Ubuntu, cargar ROS y sustituir la ruta por la de una sesión cerrada:

```bash
source /opt/ros/humble/setup.bash
ros2 bag info /ruta/a/la/carpeta/REGISTROS/bag
```

La existencia de un bag o de mensajes no demuestra por sí sola que toda la misión se haya completado. Consultar los estados y el alcance del registro correspondiente. Los sellos ROS utilizan reloj de pared y pueden tener saltos; `/ra_sim/sim_time` y el CSV registran tiempo de simulación.

## 5. Evidencias conservadas

| Evidencia | Resultado y alcance |
|---|---|
| [Misión visual con bordes](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_bordes_20261211_232537_Xv1PGc/) | Registró `FINALIZADO,entregado`; Royer informó traslado correcto sin choques observados. Incluye `/joint_states`. Es anterior a la reorganización del panel en pestañas. |
| [Panel con pestañas](PASO_5_PANEL_PESTANAS_2026-12-12.md) y [ensayo ROS](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso5_panel_20261212_005544_W8ReVb/) | Royer confirmó visualmente pestañas, estado, `PARAR` visible y recuperación sin movimiento. La prueba ROS observó la parada desde Diagnóstico; no ejecutó una misión completa. No se proporcionó ruta para asociar a la revisión visual de pestañas. |
| [Percepción y atraque](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md) | En los casos inyectados ensayados se bloquearon la media cara y la ausencia de referencia. Una oclusión pequeña aún puede aceptarse; no se demuestra robustez general. |
| [Comparación de misión](PASO_4_COMPARACION_MISION_2026-12-12.md) | Una pareja nominal: con odometría se rechazó el agarre en A; con atraque se completó la entrega. En un ensayo instrumentado separado, piezas de la base intersectaron la gradilla A con odometría. No es una estadística de repetibilidad. |
| [Revisión de marcos y TCP](PASO_2_MARCOS_TCP_ALCANZABILIDAD_2026-12-11.md) | Documenta poses, convención y alcanzabilidad del modelo; no constituye una calibración independiente ni valida colisiones completas. |

Los resultados visuales de la misión con bordes y del panel con pestañas se obtuvieron en sesiones distintas. No se afirma que exista un registro de una misión completa de extremo a extremo con la composición final del panel reorganizado.

## 6. Limitaciones y consultas

- Se observaron interrupciones de telemetría en algunos ensayos y excepciones de nodos en cierres anteriores; sus causas no quedaron demostradas. Consultar los registros antes de atribuirlas a un componente concreto.
- El detector de estación puede aceptar algunas oclusiones pequeñas; las pruebas de colisión cubrieron únicamente pares y muestras específicos.
- La variante con control experimental de reposo usada en la comparación no se incorporó a la planta del lanzador visual. Los resultados de ese ensayo no deben presentarse como una prueba del código exacto del lanzador.
- Las transformaciones TF independientes y la correspondencia con el URDF histórico no quedaron verificadas. `/joint_states` utiliza los nombres y la convención propios del modelo `robot_sim`.
- La [incidencia gráfica de WSLg](INCIDENCIA_ARRANQUE_VISUAL_BORDES_2026-12-11.md) conserva el diagnóstico y la recuperación informada. La [documentación de continuidad](CONTINUIDAD_PROYECTO.md) reúne el historial; sus entradas antiguas deben leerse junto a las actualizaciones más recientes.
