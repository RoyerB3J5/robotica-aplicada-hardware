# Hito 03 · Paso 6 — Panel y registro de misión

**Estado al 30 de noviembre de 2026:** implementación y comprobaciones puntuales completadas. La revisión visual, la prueba completa del panel con la escena y la cobertura del bag en un ciclo real de simulación quedan para el cierre acordado del hito.

## Implementación

El [panel PyQt](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel/panel.py), cuando se ejecuta con `RA_MISION_H03=1`, muestra el modo, fase, subfase, causa y antigüedad de los estados del árbitro y coordinador. Ofrece selección MANUAL/AUTO, inicio, parada y solicitud de reinicio. Los mandos manuales se bloquean cuando no hay modo MANUAL y estados recientes. La parada llega tanto al coordinador como al árbitro, para poder detener incluso si falta el primero. La interfaz presenta el estado recibido, no supone éxito al pulsar un botón.

El reinicio requiere reiniciar la escena y el coordinador; el botón solo comunica esa solicitud. En AUTO el panel sigue publicando latidos por el canal manual y el árbitro los filtra. Cerrar el panel en modo misión envía cero manual sin cancelar automáticamente la misión; se utiliza PARAR para detenerla. Sin la variable de misión se conserva el panel histórico.

El [registrador](../ros2_ws/src/brazo_4gdl_coppelia/hito_06/grabar_ensayo.sh) crea una carpeta por ensayo con un bag SQLite y `configuracion.txt`: fecha, dominio, escenario provisional y hashes de URDF, mallas y código principal. Registra velocidades solicitadas y autorizadas, odometría, escaneo, referencias y mediciones de juntas, pinza/tubo, modo, navegación, fase y fallos. Condición inicial, resultado y vídeo deben añadirse al archivo por el operador. El reloj de rosbag es el del sistema; se registra aparte el tiempo de simulación.

## Comprobaciones realizadas

- Sintaxis Bash y prueba de panel Qt sin ventana: estados recientes/obsoletos, bloqueo manual, selección de modo, inicio, doble parada y solicitud de reinicio.
- Comprobación ROS/Qt con el árbitro y datos simulados: AUTO transmite su velocidad pese a ceros del canal manual; parada desde el panel detiene la salida sin coordinador presente.
- Regresión sintética del panel histórico: interbloqueos del brazo y manejo de flechas. Los dobles de prueba se actualizaron a la interfaz nueva.
- Registro corto ROS con datos de muestra: el bag se cerró con SIGINT y se leyó mediante `rosbag2_py`, con mensajes de `/ra_sim/scan`, `/ra_sim/odom` y `/ra_sim/mision_estado`. Esta prueba no demuestra la cobertura de todos los tópicos en un ciclo completo.

## Uso y pendientes

El [README del paso 6](../ros2_ws/src/brazo_4gdl_coppelia/hito_06/README.md) contiene las cuatro terminales de arranque, el modo de inicio/parada, cierre del bag y `ros2 bag info`. En el cierre del Hito 03 se revisará la interfaz visual, el ciclo completo registrado y la presencia efectiva de los tópicos necesarios; también permanecen pendientes las pruebas de fallos de pasos 4 y 5. El registro es de simulación y no valida hardware físico.
