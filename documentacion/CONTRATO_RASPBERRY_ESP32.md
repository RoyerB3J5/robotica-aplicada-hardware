# Contrato Raspberry Pi ↔ ESP32-S3

> **Actualización de diseño, 13 de diciembre de 2026:** Royer indica que el brazo seguirá una trayectoria sin retroalimentación externa de posición y que las ruedas tendrán control PI. Las referencias posteriores a potenciómetros y PD articular representan la propuesta anterior y deben revisarse antes de implementar el control del brazo. La posición de referencia no es una medición de posición; quedan por confirmar los servos, sus límites y el comportamiento ante fallos.

Borrador para firmware y puente ROS 2. El primer incremento cubre identificación, estado y telemetría, con movimiento deshabilitado. Las referencias de base y brazo se incluyen para acordar su interfaz antes de integrar la actuación.

La versión de diagnóstico 0.2.0 tiene su propia especificación binaria y guía de prueba. El puente selecciona los canales de lectura al abrir la sesión. Sus mensajes contienen lecturas brutas y máscaras de validez. La actuación y los campos calibrados de las tablas siguientes describen la interfaz prevista. [Guía y trama de diagnóstico](../pruebas_hardware/esp32_diagnostico/README.md)

## Datos confirmados

- Batería LiPo 3S, de 11,1 V nominal.
- Vía física medida de 325 mm (`0.325 m`). La Raspberry usa esa dimensión como parámetro del modelo de base.
- El esquemático asigna `POT_q3` a `GPIO3` (`ADC1_CH2`). En la configuración predeterminada del chip, la selección de JTAG ignora el nivel de este pin. Verificar arranque y reinicio con el potenciómetro conectado en distintas posiciones y con las salidas deshabilitadas. Los demás canales ADC1 ya tienen otra señal en el esquema. GPIO11–18 están asignados y GPIO19/20 corresponden al USB nativo. [Ficha del ESP32-S3, tablas 2-8 y 3-5](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf)
- Raspberry ↔ ESP32 por USB serie. El LiDAR D500 se conecta a la Raspberry y publica `/scan`. El ensayo previo usó RA1 para probar el transporte.

## Responsabilidades y convenciones propuestas

La Raspberry gestiona misión, navegación, cinemática, odometría de la base y transformación de referencias. El ESP32 lee sensores, ejecuta los lazos locales y comunica mediciones y fallos. Cada rueda conserva una consigna de velocidad propia dentro del ESP32 y las dos ruedas de un lado comparten el sentido de marcha según el esquemático.

- Orden de ruedas `DI, TI, DD, TD` (delantera izquierda, trasera izquierda, delantera derecha y trasera derecha). Velocidad de rueda positiva cuando contribuye al avance.
- Orden articular `q1, q2, q3, q4` (cintura, hombro, codo, muñeca) con giros y ceros referidos al URDF. Calibrar por separado la relación entre ADC, giro y posición mecánica.
- En `base_link`, `+X` apunta al frente, `+Y` a la izquierda y `+Z` arriba. El giro positivo de la base sigue la regla de la mano derecha alrededor de `+Z`.
- Distancias en metros, velocidades lineales en m/s, posiciones articulares en radianes, velocidades angulares en rad/s y tensión en voltios. Cada muestra identifica qué mediciones son válidas. El puente representa un sensor ausente o caducado como no disponible.

### Correspondencia con el diagrama de control

| Flujo previsto | Responsable | Señal o interfaz |
|---|---|---|
| Máquina de estados de misión | Raspberry | Navegar, parar, agarrar y dejar. Autoriza la manipulación con la base detenida y el viaje con el brazo en postura de transporte. |
| Trayectoria y seguimiento de base | Raspberry | La trayectoria entrega `x_r, y_r, θ_r, v_r, ω_r`. El LQR a 50 Hz recibe además la pose estimada y produce `v, ω` para `CMD_BASE`. |
| Estimación `x, y, θ` | Raspberry | EKF previsto a 50 Hz. Recibe encoders e IMU mediante `FB_BASE` y observaciones geométricas válidas derivadas del LiDAR. Define marcos, marcas de adquisición y validez antes de integrar cada medición. |
| Conversión a velocidades de rueda | ESP32 | El contrato actual coloca la cinemática diferencial del lado ESP32. Convierte `v, ω` a referencias izquierda y derecha con la vía física de 325 mm, el radio efectivo y el factor de deslizamiento calibrados. |
| PI de velocidad por rueda | ESP32 | Cuatro PI locales con cuatro encoders y PWM independiente por rueda. El sentido se comparte entre ruedas del mismo lado y se decide una sola vez por lado. |
| Trayectoria de brazo | Raspberry | Cinemática inversa y perfil quíntico. La interfaz propuesta de `CMD_ARM` entrega referencias temporizadas de posición `q_ref` y velocidad `dq_ref` para las cuatro articulaciones, más el mando de garra. |
| Seguimiento de trayectoria del brazo | ESP32 | Según la actualización registrada del 13 de diciembre, el brazo seguirá referencias sin realimentación externa de posición. El diagrama anterior plantea PD y compensación gravitatoria con potenciómetros. Falta reconciliar ese diagrama con la decisión vigente y los sensores finalmente instalados. |

La misión y la trayectoria articular tienen antecedentes en la simulación. El seguimiento de base Lua usa el controlador de giro, avance y orientación y una odometría cinemática. El LQR y el EKF del diagrama son objetivos de integración. Los sketches del equipo aportan rutinas y estructura. El esquemático del equipo y las asignaciones confirmadas por Royer son la referencia de pines.

Los 50 Hz corresponden al seguimiento y al estimador previstos en la Raspberry. La cadencia de las muestras y del enlace USB para esos lazos y el período de los lazos locales del ESP32 quedan por medir y fijar. La propuesta de telemetría a 20 Hz corresponde al diagnóstico de banco.

## Mensajes

| Mensaje | Dirección | Contenido de aplicación |
|---|---|---|
| `HELLO` / `READY` | Pi → ESP32 / ESP32 → Pi | Solicitud de sesión, confirmación de versión de protocolo, versión de firmware y funciones disponibles. |
| `FB_STATUS` | ESP32 → Pi | Marca de tiempo de adquisición, estado del enlace, fallos, estado de parada, estado de habilitación y tensión de batería con validez. |
| `FB_BASE` | ESP32 → Pi | Marca de tiempo de adquisición, cuatro contadores con signo, cuatro velocidades de rueda y velocidad angular medida por el giroscopio en `+Z`. Validez por campo o sensor. |
| `FB_ARM` | ESP32 → Pi | Marca de tiempo de adquisición, cuatro valores ADC brutos y cuatro posiciones calibradas. Cada posición se marca válida tras calibración. La consigna de garra se puede informar como estado de mando. |
| `CMD_BASE` | Pi → ESP32 | `v` en m/s y `w` en rad/s. El ESP32 aplica los límites y calcula sus referencias locales de rueda con la geometría configurada. |
| `CMD_ARM` | Pi → ESP32 | Interfaz de actuación propuesta. Cuatro posiciones en radianes, cuatro velocidades en rad/s, tiempo de referencia y orden discreta de garra (abrir o cerrar). La referencia temporal, vigencia y límites se fijan antes de integrar las salidas. |
| `ACK` | ESP32 → Pi | Tipo y secuencia de orden, aceptación o motivo de rechazo. La ejecución se observa por telemetría. |

El puente puede producir `/joint_states` con mediciones articulares cuando disponga de sensores y calibración válidos. Si solo se dispone de referencias, deben identificarse como tales. La Raspberry calculará `/odom` con la telemetría válida y la geometría de la base. Se conserva `/scan` como salida del driver D500.

## Transporte y vigencia

- El diagnóstico v1 utiliza `115200 baud, 8N1`, COBS, terminador `0x00`, CRC-16/CCITT-FALSE y campos multibyte little endian. Los identificadores y tamaños de los mensajes de diagnóstico están especificados en su guía. Para los mensajes de actuación quedan por definir los bytes, códigos y plazos.
- Cada sesión tiene un identificador nuevo. Validar CRC, tamaño, versión, sesión y secuencia antes de aceptar un mensaje. Los comandos duplicados o atrasados quedan descartados para ejecución. El ACK confirma la aceptación de una orden. El estado de la actuación se verifica con mediciones.
- Propuesta inicial para telemetría de diagnóstico de base y brazo de 20 Hz por flujo, estado periódico de 2 Hz y emisión inmediata de fallos. Las órdenes activas tendrán un periodo y un plazo de caducidad acordados y probados antes de habilitar movimiento. Medir latencia y pérdidas en banco antes de fijar estos valores para el robot.
- Arranque, reinicio, corte de USB, caducidad de órdenes o parada física dejan la actuación inhabilitada. La reconexión recupera el intercambio de mensajes. La actuación requiere una habilitación nueva y explícita, con estados válidos y la parada física restablecida. Verificar la reacción específica de la base, el brazo y la garra ante cada fallo antes de probar con carga.

## Antes de programar cada incremento

1. **Protocolo y diagnóstico.** Verificar en la placa y en la Raspberry las tramas de diagnóstico v1 ya especificadas. Definir los mensajes de error y los mensajes de actuación antes de integrar el control.
2. **Sensores.** Confirmar placa y GPIO en el montaje, canal A/B y signo de cada encoder, cuentas por vuelta de rueda, radio efectivo, dirección de la IMU, tensiones de entrada y calibración ADC. Mientras falte una calibración se pueden enviar lecturas brutas con su estado de validez.
3. **Actuación.** Verificar lógica y efecto de la parada física, estado de `STBY` y `OE` durante arranque, límites mecánicos, ceros, sentido y pulsos de los servos, y apertura y cierre de garra. Acordar los límites, el plazo de las consignas y el comportamiento del brazo y la garra ante pérdida de enlace. Probar cada actuador por separado con el equipo antes de integrar los modos del robot.

Referencias del proyecto en [el plan de integración](PLAN_INTEGRACION_HARDWARE.md) y [la planificación y sus interfaces ROS 2](Planning_proyecto_robotica.md).
