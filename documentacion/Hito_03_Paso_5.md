# Hito 03 · Paso 5 — Coordinación y arbitraje de misión

**Estado al 30 de noviembre de 2026:** implementación y una ejecución nominal integrada verificadas. Aceptación final pendiente de las pruebas de fallos y la revisión visual acordadas para el cierre. Las estaciones, tolerancias y navegación son provisionales.

## Implementación

El [coordinador](../ros2_ws/src/brazo_4gdl_coppelia/hito_05/mision.py) controla la secuencia `INACTIVO → PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO`. Espera estados medidos para confirmar movimientos; para finalizar exige pinza abierta y estado del tubo `entregado`. Publica fase, subfase y causa en `/ra_sim/mision_estado` y acepta `INICIAR`, `PARAR` y `REINICIO` en `/ra_sim/mision_cmd`. `REINICIO` indica que debe reiniciarse la escena y el coordinador; no restaura objetos por sí mismo.

El [árbitro](../ros2_ws/src/brazo_4gdl_coppelia/hito_05/mux.py) selecciona `MANUAL`, `AUTO` o `DETENIDO`, recibe órdenes de base, cuatro juntas, pinza y toma de canales por fuente y transmite solo la fuente seleccionada. Supervisa telemetría, reloj, fuentes y publicadores; el cambio de modo requiere parada y reposo. `PARAR` envía cero y solicita retener las juntas y cancelar los movimientos activos. El [control de simulación](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/control.lua) escucha las salidas autorizadas cuando `RA_MISION_H03=1`; el panel y el navegador usan canales separados en ese modo. Sin esa variable se conserva la forma de trabajo anterior.

El descubrimiento de publicadores por ROS no autentica fuentes ni es instantáneo. Durante este ensayo deben ejecutarse solo los componentes de misión previstos; no conectar simultáneamente scripts antiguos que envíen órdenes. El modo de misión es exclusivamente de simulación.

## Comprobaciones efectuadas

1. Compilación de los módulos Python y sintaxis del lanzador Bash: correctas en Ubuntu/WSL.
2. Una ejecución aislada de CoppeliaSim y ROS, con el [verificador de misión](../ros2_ws/src/brazo_4gdl_coppelia/hito_05/verificar_mision.sh), pasó por todas las fases, confirmó el objeto `entregado` y publicó `FINALIZADO,entregado,ninguna`. Registro temporal de la corrida: `/tmp/ra_h03_mision.yk0AyT/prueba.log`.
3. Una prueba ROS con odometría y reloj simulados, [verificar_mux.py](../ros2_ws/src/brazo_4gdl_coppelia/hito_05/verificar_mux.py), comprobó que solo se reenvían órdenes de la fuente automática seleccionada, que cambiar directamente a manual se rechaza y que la parada impide reenviar órdenes posteriores.

La ejecución nominal no demuestra repetibilidad, que las trayectorias estén libres de colisiones ni que todos los fallos actúen correctamente. Para el cierre siguen pendientes las interrupciones durante viaje y manipulación, pérdida y recuperación de telemetría, pausa, reinicio desde escena conocida y revisión visual. El paso 6 añadirá controles y estados de misión al panel y registro completo.

## Uso

Las instrucciones de arranque, selección del modo, inicio y parada se encuentran en el [README de misión](../ros2_ws/src/brazo_4gdl_coppelia/hito_05/README.md). Seleccionar `AUTO` y después enviar `INICIAR`; para detener enviar `PARAR`. La selección de modo y el inicio se hacen actualmente por ROS, ya que la ampliación del panel corresponde al paso 6.
