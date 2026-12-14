# Paso 5: panel de simulación con pestañas

**Fecha:** 12 de diciembre de 2026. **Paso 5 listo para continuar:** Royer informó que las pestañas se ven correctamente, que el estado y `PARAR` permanecen visibles y que la pose se recupera sin mover el brazo. No proporcionó una ruta de registro para esta revisión. A su pedido se reorganizó el panel en una sola ventana, con una disposición inspirada en un teach pendant. La [versión anterior](PASO_5_PANEL_ADAPTABLE_2026-12-12.md) se conserva documentada.

## Organización

- **Cabecera fija:** conexión, modo, fase y motivo de misión, además del botón rojo `PARAR`. Este botón reutiliza la acción de parada del panel y opera la simulación; no es una parada física de emergencia.
- **Misión:** selección de `MANUAL`/`AUTO`, inicio, parada, solicitud de reinicio y estado/posición del tubo.
- **Control manual:** mando sostenido de la base, mediciones, cuatro articulaciones, preparación de toma, pinza y movimientos del tubo.
- **Poses:** guardar y recuperar las cuatro posiciones articulares de simulación. Recuperar carga los campos de Control manual y no mueve el brazo.
- **Diagnóstico:** estado de navegación y LiDAR simulado y gráficas existentes.

Cada pestaña dispone de desplazamiento cuando falta espacio. El estado y el botón de parada permanecen fuera del área desplazable. Al cambiar de pestaña, un mando manual activo se libera; las flechas de movimiento de base solo actúan en Control manual y no cuando se editan valores o se usa la barra de pestañas. La barra espaciadora conserva la parada salvo cuando se está escribiendo o usando un control de edición.

La reorganización está en [panel_paso5.py](../version_robot_sim_h03/robot_sim/panel_paso5.py) y conserva las funciones ROS, el archivo de poses y los interbloqueos del panel usado por el lanzador de bordes. No modifica el panel compartido, la planta de atraque ni el lanzador original.

## Verificaciones realizadas

- [probar_panel_paso5.py](probar_panel_paso5.py): cuatro pestañas, estado y parada visibles incluso con ventana de 600×360 píxeles, desplazamiento de Control manual, liberación del mando al cambiar de pestaña, parada hacia modo y misión, poses sin movimiento, límites, entradas de teclado y diagnóstico.
- [ensayar_panel_paso5_ros.sh](ensayar_panel_paso5_ros.sh): [sesión aislada](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso5_panel_20261212_005544_W8ReVb/) con planta, mux y coordinador. Recibió scan, navegación y telemetría; guardó y recuperó una pose sin ordenar articulaciones; desde Diagnóstico pulsó `PARAR` y recibió modo y misión `DETENIDO`. No se ejecutó misión completa en este ensayo.
- [probar_cierre_panel_bordes.py](probar_cierre_panel_bordes.py): cierre con `SIGTERM` y `SIGINT` sin traceback.

## Protocolo de comprobación visual

Royer informó que la distribución, el estado fijo y `PARAR` se ven correctamente y que la pose se recupera sin mover el brazo. No detalló por separado otras observaciones ni proporcionó una ruta de registro.

Con otras instancias cerradas, ejecutar:

```bash
cd ~/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual_bordes.sh
```

Esperar la conexión y revisar las cuatro pestañas, que conexión/modo/misión y `PARAR` sigan visibles y que cada pestaña se pueda desplazar al reducir el alto de la ventana. En Poses, elegir una pose ya guardada y recuperar sus valores: los campos correspondientes están en Control manual y el brazo no debe moverse. Revisar Diagnóstico y cerrar el panel; enviar la ruta `REGISTROS=...` si está disponible. No hace falta repetir la misión completa para comprobar la distribución.
