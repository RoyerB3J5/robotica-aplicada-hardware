# Hito 02 · Paso 4. Panel manual PyQt5

Se implementó un panel de escritorio para la simulación, conectado directamente a ROS 2 Humble mediante `rclpy`. Permite mantener pulsados los mandos de la base, detenerla, pedir una posición de cintura y observar consignas, mediciones, estado de conexión e historial. La ventana muestra la ruta del CSV de la sesión.

La prueba integrada con CoppeliaSim verificó avance, retroceso, parada al soltar y al perder foco, mando de cintura y rechazo de una orden de cintura mientras la base se desplazaba. También comprobó pérdida de telemetría y reconexión sin reanudar el movimiento. Se observó la cintura en 0,306 rad mientras se movía hacia 0,35 rad, y su retorno estable a cero. Una prueba sintética confirmó que la repetición automática de flechas no cambia el campo de cintura.

El 28 de noviembre de 2026, Royer confirmó que probó el panel y que el movimiento funcionó correctamente. No detalló individualmente los resultados del teclado ni una estabilización en +0,35 rad. La interfaz actual controla la simulación en los tópicos `/ra_sim`. No hay control del hardware físico en esta entrega. Los límites de mando y la base siguen siendo provisionales.

[Instrucciones del panel](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/base/panel/README.md)
