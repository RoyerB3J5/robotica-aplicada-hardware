# Pruebas individuales de ruedas y servos: preparación y pendientes

## Lo preparado

La pestaña Pruebas individuales del panel selecciona un actuador y muestra datos pendientes extraídos de `configuracion_robot/levantamiento.json`. El listado es informativo: no mide la parada, no confirma físicamente los datos ni concede autorización. El botón sigue siempre deshabilitado y no se publica ningún comando. La plantilla contiene `null` hasta que se documenten los resultados del montaje; el panel no la modifica. Al copiar el panel a Raspberry también debe copiarse la carpeta `documentacion/configuracion_robot`.

El diagnóstico 0.2.0 permite observar sensores seleccionados y no ejecuta actuadores. El código PI y la conversión de referencias de servo son cálculos aislados. La variante `firmware_preparacion` los incluye pero no los ejecuta, no controla PWM, ni acepta comandos de prueba; no usarla como firmware de movimiento.

## Falta implementar

1. **Especificación de prueba:** definir mensajes versionados de selección de un único canal, habilitación explícita, consigna limitada, confirmación de aceptación y estado, caducidad y parada. Las órdenes deben llevar sesión y secuencia; una reconexión o reinicio no debe rearmar ni repetir una orden. El ACK indica aceptación, no movimiento real.
2. **Hardware y parada:** verificar variante ESP32 y pinout, drivers y alimentación; ensayar la seta física de forma independiente, qué corta y niveles STBY/OE durante arranque, fallo y reset. El brazo debe disponer de retención apropiada: cortar potencia puede hacerlo caer. Definir la conducta de brazo y garra ante fallo y USB, con la solución mecánica correspondiente.
3. **Base:** medir radio, cuentas por vuelta y signos por rueda; definir cadencia, límite de velocidad, ganancias PI, señal PWM y dirección compartida por lado, especialmente al invertir. Implementar lectura de velocidad con caducidad, límites y parada local en el ESP32. Verificar primero una rueda con chasis asegurado y potencia controlada.
4. **Brazo:** Royer indicó DS3218 de 180°. Confirmar montaje y cada canal del PCA9685, ceros, sentidos, pulsos, límites y velocidad de referencia; definir inicialización sin movimiento inesperado y calibración de garra. Sin realimentación externa no se puede confirmar posición real ni parada mecánica desde el software. Una orden o ACK no demuestra que el servo haya llegado.
5. **Puente y panel:** implementar e integrar el nuevo protocolo, estados de error, controles por canal y bloqueo por desconexión, fallo, caducidad, parada y límites. La autoridad de bloqueo debe existir también en ESP32 y hardware; una comprobación visual o un botón del panel no sustituyen esa protección. El estado de la plantilla no debe utilizarse como llave de habilitación.
6. **Verificación:** probar primero simulación y banco sin potencia, incluyendo órdenes inválidas, duplicadas, pérdida y reconexión; medir estados eléctricos con el equipo; validar cada canal físicamente y después el conjunto. Documentar resultados, calibración y versiones. Las pruebas de laboratorio no certifican seguridad funcional.

El protocolo y el comportamiento de parada requieren decisión del equipo; no hay parámetros físicos ni pulsos seguros definidos solo por la ficha del servo. EKF y LQR no son necesarios para iniciar pruebas individuales, pero sí permanecen pendientes para el flujo completo de navegación previsto.
