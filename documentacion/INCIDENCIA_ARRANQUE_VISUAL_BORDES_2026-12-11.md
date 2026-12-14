# Incidencia de arranque y cierre del banco visual de bordes

**Fecha:** 11 de diciembre de 2026. Royer informó que al ejecutar `iniciar_mision_visual_bordes.sh` no veía las ventanas y después no conseguía cerrar CoppeliaSim. La imagen recibida mostraba una miniatura de CoppeliaSim en la barra de tareas con el texto `[WARN:COPY MODE]`; por sí sola no identifica la causa de que la ventana no se mostrara.

## Evidencia de la sesión de Royer

La carpeta identificada es [visual_bordes_20261211_225945_oLOxAI](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_bordes_20261211_225945_oLOxAI/). El CSV del panel registra 446 filas con conexión y la planta escribió datos de la escena: por tanto, se inició y hubo comunicación durante parte de la sesión. Al inspeccionar después, el panel y los nodos ROS ya habían terminado, el bag se había cerrado y CoppeliaSim seguía activo. El log del panel contenía múltiples errores de publicación y de `rclpy` con contexto inválido. No se ha establecido qué evento concreto inició la secuencia de cierre.

`xwininfo` identificó la ventana principal de CoppeliaSim y un diálogo independiente titulado `Welcome to CoppeliaSim 4.7.0`, asociado a ella. Esto confirma que se crearon ventanas en el servidor gráfico, pero no demuestra por qué Royer no las vio en el escritorio de Windows. No se atribuye el problema de visibilidad al aviso de la miniatura ni a una causa gráfica determinada.

Con la solicitud de Royer de cerrar CoppeliaSim, se verificó mediante el entorno del proceso que pertenecía a esta carpeta y se envió `SIGTERM` únicamente a su grupo de procesos. Después se confirmó que el simulador de esa sesión había terminado. Se conservó la carpeta y el bag.

## Ajuste de cierre y comprobaciones

El lanzador visual de bordes usa ahora [panel_robot_sim_bordes.py](../version_robot_sim_h03/robot_sim/panel_robot_sim_bordes.py), que solicita al bucle Qt que termine al recibir `SIGINT` o `SIGTERM` y evita enviar una velocidad si el contexto ROS ya está cerrado. La limpieza del [lanzador de bordes](../version_robot_sim_h03/robot_sim/iniciar_mision_visual_bordes.sh) ignora una segunda interrupción mientras cierra los procesos. El lanzador y panel de la versión original del Hito 03 no se modificaron. El candidato Lua de percepción y atraque tampoco se modificó en esta incidencia.

Pruebas realizadas en Ubuntu:

- [probar_cierre_panel_bordes.py](probar_cierre_panel_bordes.py): con Qt fuera de pantalla, el panel terminó con `SIGTERM` y `SIGINT`, sin traceback en las dos pruebas.
- [probar_lanzador_visual_bordes.py](probar_lanzador_visual_bordes.py): bajo Xvfb, se verificó panel conectado, se enviaron dos `SIGINT` al lanzador, el banco terminó y `ros2 bag info` pudo leer el bag. La prueba final no encontró procesos de esa carpeta después de una espera de hasta cinco segundos. En el primer intento, la comprobación inmediata detectó un proceso residual y el propio ensayo le envió la señal de limpieza; no se cuenta ese intento como éxito. Evidencia del ensayo final: [visual_bordes_20261211_230556_2hJlvr](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_bordes_20261211_230556_2hJlvr/).

Estas pruebas verifican el cierre en un servidor virtual, no que WSLg muestre correctamente las ventanas en el escritorio del usuario. La revisión visual posterior de Royer se recoge en [el protocolo del candidato](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md).

## Segunda ejecución: ventanas invisibles

En la sesión [visual_bordes_20261211_231238_jHj2oF](../version_robot_sim_h03/robot_sim/ensayos_experimentales/visual_bordes_20261211_231238_jHj2oF/) se identificaron el simulador, el panel y los procesos ROS activos. El servidor X registró tanto la ventana del simulador y su diálogo de bienvenida como el panel; Windows también las registró con el título `[WARN:COPY MODE]`. Al activar el diálogo de bienvenida, su contenido no se mostró y quedó visible el escritorio situado detrás. El problema apunta a WSLg, aunque no se ha confirmado la causa específica. Hay [un reporte de síntomas similares en WSLg](https://github.com/microsoft/wslg/issues/1456) y [otro en el que se recuperó tras reiniciar WSL](https://github.com/microsoft/WSL/issues/41903).

Se detuvo el lanzador de esta sesión para cerrar sus registros; CoppeliaSim permaneció activo y se terminó por separado. La comprobación posterior no encontró los procesos identificados. Después de reiniciar WSL, Royer informó que pudo ver las ventanas y que la misión se completó sin problemas observados. El resultado y las salvedades constan en [el protocolo del candidato](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md); la causa específica de las ventanas invisibles no quedó demostrada.
