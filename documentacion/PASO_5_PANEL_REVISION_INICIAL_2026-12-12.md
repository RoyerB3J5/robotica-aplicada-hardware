# Paso 5: revisión inicial del panel de simulación

**Fecha:** 12 de diciembre de 2026. El paso 4 queda listo para continuar por decisión de Royer, con las limitaciones registradas en [su comparación](PASO_4_COMPARACION_MISION_2026-12-12.md). Esta es una inspección estática inicial; no es una nueva prueba visual ni una aceptación completa del panel.

## Panel utilizado

El [lanzador de bordes](../version_robot_sim_h03/robot_sim/iniciar_mision_visual_bordes.sh) arranca [panel_robot_sim_bordes.py](../version_robot_sim_h03/robot_sim/panel_robot_sim_bordes.py), que importa la clase `Panel` de [panel.py](../version_robot_sim_h03/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel/panel.py). Antes de modificarlo hay que considerar que ese archivo es compartido por más de un lanzador; cualquier cambio se debe probar en la composición que corresponda sin sustituir el banco original inadvertidamente.

## Funciones ya presentes

- Estado de conexión, modo y fase/motivo de misión; selección de modo, inicio, parada y solicitud de reinicio.
- Mando manual de base con botones y teclado; entrada de las cuatro articulaciones con valores medidos y aceptados. Los mandos utilizan condiciones de conexión, modo y reposo del código existente.
- Preparación de toma, pinza, elevación y descenso; estado y posición publicados del tubo.
- Historial gráfico limitado de velocidad lineal y cintura y registro CSV de conexión, consignas, mediciones articulares, pinza, toma y tubo.

## Trabajo del paso 5

El [plan posterior al Hito 03](PLAN_SIMULACION_ROS2_DESPUES_HITO_03.md) pide revisar y completar según corresponda almacenamiento y recuperación de poses con nombre, referencias y mediciones con límites, diagnóstico y gráficas. La inspección inicial del panel identifica una gráfica acotada y no encuentra controles para guardar o recuperar poses con nombre. Antes de implementar, se debe definir qué pose se guarda, su convención articular y condiciones para ejecutarla; la correspondencia con el URDF anterior no está demostrada. Las otras mejoras requieren contrastar las necesidades con las funciones ya presentes.

El desarrollo de este paso todavía no se ha iniciado. Se usarán las verificaciones necesarias para los cambios y se pedirá una comprobación visual a Royer cuando haya una interfaz concreta que revisar.
