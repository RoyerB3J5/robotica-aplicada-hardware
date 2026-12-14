# Cálculos preparatorios sin conexión al robot

Este módulo calcula referencias articulares quínticas y cinemática diferencial ideal. No usa ROS, no abre puertos y no manda órdenes. Las referencias no son mediciones ni prueban movimiento físico, seguridad o ausencia de colisiones.

En WSL: `cd ~/proyecto_ra/pruebas_hardware/calculos_preparatorios && python3 -m unittest -v`.

El usuario indicó que el brazo seguirá una trayectoria sin retroalimentación de posición externa. La trayectoria supone velocidad y aceleración nulas en ambos extremos y no incluye límites articulares, límites de velocidad, colisiones ni cinemática inversa. Sin medición de posición, la referencia es en lazo abierto: no demuestra que el brazo haya llegado. No conectar este módulo a actuadores sin determinar los límites, calibración y comportamiento ante fallos.

La cinemática usa la vía y el radio suministrados. La vía medida es 0,325 m; el radio efectivo y el deslizamiento siguen pendientes. El reparto a cuatro ruedas y sus sentidos compartidos requieren validación.

Pendientes: características de servos y de su regulación interna, límites y pulsos; parada física y estados eléctricos STBY/OE; alimentación; calibraciones de encoders e IMU; protocolo de actuación, plazos y rearme; PI de ruedas, EKF, LQR, percepción y atraque real; pruebas individuales e integración. El contrato anterior menciona potenciómetros y PD externo: esa parte necesita revisión a la luz de la decisión nueva antes de implementarse.
