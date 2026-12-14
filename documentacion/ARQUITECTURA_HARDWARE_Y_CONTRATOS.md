# Arquitectura y estado del hardware

**Actualización: 13 de diciembre de 2026.** Documento de consulta para el equipo de Robótica Aplicada. Reúne las decisiones, los contratos, las pruebas y los pendientes de la Raspberry Pi, el ESP32-S3, la base y el brazo.

## Documentos de referencia

| Documento | Contenido |
|---|---|
| [Plan de integración](PLAN_INTEGRACION_HARDWARE.md) | Etapas de LiDAR, enlace, ROS 2 en hardware y robot ensamblado. |
| [Contrato Raspberry ↔ ESP32](CONTRATO_RASPBERRY_ESP32.md) | Convenciones y mensajes previstos para el sistema completo. |
| [Diagnóstico 0.2.0](../pruebas_hardware/esp32_diagnostico/README.md) | Versión concreta del protocolo binario, firmware, puente y procedimiento de pruebas. |
| [Banco RA1](../pruebas_hardware/esp32_banco/README.md) y [registro del ESP32](../pruebas_hardware/esp32_banco/REGISTRO_PLACA_2026-12-12.md) | Primer enlace USB probado físicamente. |
| [Panel de hardware](../pruebas_hardware/modo_hardware/README.md) | Arranque del D500 y puente RA1, panel y prueba de desconexión. |
| [Ensayo del detector con D500](../pruebas_hardware/estacion/RESULTADO_DETECTOR_D500.md) | Resultados de los tres bags con el detector Lua de simulación. |
| [Plan general](Planning_proyecto_robotica.md) | Objetivos, interfaces y etapas del proyecto. |

Las fuentes de diseño están en [reparto v3.0](../contexto_3/Borrador_robotica.pdf), [avance del paper](../contexto_3/robotica_aplicada.pdf) y [esquemático](../contexto_3/Robot%204WD%20y%204%20GDL.pdf). El plan contiene notas históricas de disponibilidad y atribución. Para la situación más reciente se usan los registros de banco y las decisiones descritas aquí.

## Objetivo y flujo previsto

La base 4WD transportará un brazo de cuatro grados de libertad y una garra para tomar un tubo en la estación A y depositarlo en B. La Raspberry Pi ejecuta ROS 2 Humble y coordina misión, navegación, procesamiento del D500, trayectorias, interfaz y registro. El ESP32-S3 adquiere los sensores y ejecutará los controles locales.

```text
Raspberry Pi                                  ESP32-S3
Misión → trayectoria de base → LQR → v, ω → cinemática → PI × 4 → ruedas
   ↑                              encoders + IMU ← sensores
   └── EKF previsto ← observaciones válidas del LiDAR

Misión → IK → trayectoria quíntica → referencias → PCA9685 → servos + garra
```

El diagrama de diseño contempla LQR y EKF a 50 Hz. Sus entradas, modelo, ruidos, cadencias y validación permanecen pendientes. El periodo efectivo del enlace y los lazos locales debe medirse antes de fijarlo para control. En la simulación actual existe una máquina de estados, trayectoria quíntica e IK. La navegación Lua usa un controlador de giro, avance y orientación y una odometría cinemática.

El contrato contiene una actualización del 13 de diciembre que atribuye a Royer la decisión de seguir la trayectoria del brazo **sin realimentación externa de posición** y usar PI en las ruedas. Bajo esa decisión, los valores ordenados al brazo son referencias y no mediciones articulares. El diagrama anterior mostraba potenciómetros y PD con compensación gravitatoria. Esa parte queda como propuesta anterior por reconciliar con el diseño vigente, los sensores que se instalen y los ensayos del equipo. [Contrato de aplicación](CONTRATO_RASPBERRY_ESP32.md)

## Componentes y parámetros

| Elemento | Diseño o estado registrado |
|---|---|
| Raspberry Pi | Raspberry Pi 4B prevista en esquema y paper. ROS 2 Humble y acceso SSH usados en la prueba. Confirmar modelo físico completo. |
| ESP32 | Chip ESP32-S3 identificado por firmware en banco. La ilustración del esquema muestra una placa rotulada ESP32-S3-CAM. Confirmar modelo y variante física antes de fijar el pinout final. |
| LiDAR | D500 con sensor STL-19P. Driver `ldlidar_stl_ros2`, producto configurado `LDLiDAR_LD19`, velocidad serie 230400, tema `/scan` y marco `base_laser` en el banco. |
| Base | Cuatro JGA25-370 con encoder, según el paper, y dos puentes TB6612FNG. PWM independiente por rueda y dirección compartida por lado en el dibujo. |
| Brazo y garra | Cuatro servos articulares, un servo MG90S de garra y módulo PCA9685 para generar sus pulsos. El dibujo muestra cuatro potenciómetros externos. Su uso en la versión vigente del brazo está por confirmar. |
| IMU | MPU6050 en el esquema, con bus I²C compartido con el PCA9685. Confirmar orientación y dirección física en el montaje. |
| Alimentación | LiPo 3S, 11,1 V nominal, confirmada por Royer. El esquema muestra XL4005 de 5 V, XL4016 de 6 V y AMS1117 de 3,3 V. |
| Parada y monitoreo | Pulsador PE, fusible e interruptor de 10 A y divisores de 33 kΩ/10 kΩ para `BAT` y `PE`, de acuerdo con el dibujo. Verificar las conexiones reales y qué ramas corta la parada. |
| Geometría física | Vía medida `0.325 m`. El radio efectivo y el factor de deslizamiento requieren medición y calibración. |
| Geometría de simulación | La misión Lua con bordes usa vía `0.1956 m` y radio `0.0386 m`. El modelo provisional y MATLAB usan `0.165 m` de vía. El paper describe `0.359 m`. La vía física acordada es 0.325 m. |

El paper contiene una mención a batería 2S en la tabla de componentes y a 3S en la sección electrónica. La decisión más reciente confirma 3S.

## Señales y mapa de pines

Las siguientes asignaciones son la lectura del esquemático acordada en la conversación y, para sensores, la configuración del diagnóstico 0.2.0. El dibujo identifica redes con colores y etiquetas pequeñas. Verificar continuidad y serigrafía de la placa física antes de energizar o dar por definitivos los GPIO, sobre todo el orden A/B de cada encoder.

| Función | Señal | GPIO ESP32-S3 |
|---|---|---:|
| PWM rueda delantera izquierda | `TB_DI` | 11 |
| PWM rueda trasera izquierda | `TB_TI` | 12 |
| PWM rueda delantera derecha | `TB_DD` | 13 |
| PWM rueda trasera derecha | `TB_TD` | 14 |
| Dirección lado izquierdo | `TB_I_IN1` / `TB_I_IN2` | 15 / 16 |
| Dirección lado derecho | `TB_D_IN1` / `TB_D_IN2` | 17 / 18 |
| Habilitación común de puentes | `TB_STBY` | 21 |
| Bus I²C del PCA9685 y MPU6050 | `SDA` / `SCL` | 8 / 9 |
| Habilitación de salidas del PCA9685 | `OE` | 10 |
| Potenciómetros externos | `q1 / q2 / q3 / q4` | 1 / 2 / 3 / 4 |
| Monitor de batería / parada | `BAT / PE` | 5 / 6 |
| Encoder DI, orden configurado A/B | `EN_DI` | 38 / 39 |
| Encoder TI, orden configurado A/B | `EN_TI` | 40 / 41 |
| Encoder DD, orden configurado A/B | `EN_DD` | 42 / 47 |
| Encoder TD, orden configurado A/B | `EN_TD` | 48 / 7 |

`GPIO3` admite lectura analógica y puede influir en la selección JTAG al arrancar según la configuración del chip. Probar el arranque y reinicio con `q3` en varias posiciones y con salidas deshabilitadas. Los `GPIO19/20` corresponden al USB nativo del ESP32-S3. Confirmar qué conector se usó y su ruta interna en la placa física. La ruta USB observada en el banco es una identidad del adaptador y no determina por sí sola el modelo completo de la placa.

En el banco del 12 de diciembre, el ESP32 apareció en `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5C83119453-if00` y el D500 en `/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0`. Estas rutas se deben comprobar de nuevo si se cambian el equipo o los adaptadores.

## Contratos y datos

### Convenciones de aplicación

| Concepto | Convención |
|---|---|
| Ruedas | `DI, TI, DD, TD`. Positivo indica contribución al avance tras verificar los signos reales. |
| Articulaciones | `q1, q2, q3, q4` en orden cintura, hombro, codo y muñeca. Zeros y sentido se definen respecto al URDF y al montaje real. |
| Marcos | `base_link` con `+X` al frente, `+Y` a la izquierda y `+Z` hacia arriba. Giro positivo alrededor de `+Z`. Transformaciones físicas por medir. |
| Unidades | Metro, segundo, radián, m/s, rad/s y voltio. Los ADC crudos se publican como cuentas, con validez explícita. |
| ROS 2 | `/scan` para el LiDAR. `/odom` y `/joint_states` requieren fuentes y conversiones válidas antes de publicar mediciones físicas. |

### Protocolo RA1 de banco

RA1 usa ASCII por USB serie a 115200 baudios, CRC-16, sesión y secuencia. Incluye identificación, latido y confirmación de una consigna adimensional temporal. La placa de banco guarda el valor en RAM. La prueba física confirmó una consigna, su caducidad, la pérdida del USB y la reconexión sin repetir una orden anterior. El panel de banco usa `/esp32_banco/estado`. La coexistencia de `/scan` durante el corte fue comunicada por Royer. [Registro y protocolo RA1](../pruebas_hardware/esp32_banco/README.md)

### Protocolo binario de diagnóstico v1, firmware 0.2.0

La trama es `versión:u8, tipo:u8, sesión:u32, secuencia:u32, longitud:u8, carga, CRC:u16` en little endian, codificada con COBS y terminada en `00`. El CRC es CRC-16/CCITT-FALSE sobre cabecera y carga. El firmware y el puente usan USB serie a 115200, 8N1.

| Mensaje | Flujo | Contenido |
|---|---|---|
| `HELLO` | Pi → ESP32 | Máscaras de encoders, potenciómetros y entradas BAT, PE e IMU seleccionadas. |
| `READY` | ESP32 → Pi | Versión del firmware y confirmación de la secuencia de `HELLO`. |
| `FB_STATUS` | ESP32 → Pi | Tiempo de arranque, máscara y cuentas ADC de BAT y PE. |
| `FB_BASE` | ESP32 → Pi | Tiempo, máscara, cuatro contadores de encoder y `gyro_z_raw`. |
| `FB_ARM` | ESP32 → Pi | Tiempo, máscara y cuatro cuentas ADC de potenciómetros seleccionados. |

El perfil queda fijado por sesión. El puente envía `HELLO` cada 250 ms y ambos lados vigilan un plazo de 1,5 s. La adquisición nominal de base y brazo es cada 50 ms, y estado cada 500 ms. Las marcas son del reloj del ESP32 y se desbordan. Un canal no seleccionado se representa como no disponible. La selección de un ADC no demuestra que el sensor esté cableado ni calibrado. [Trama y comandos de diagnóstico](../pruebas_hardware/esp32_diagnostico/README.md)

### Interfaz de actuación prevista

El borrador incluye `CMD_BASE(v, ω)`, `CMD_ARM` con referencias temporizadas para articulaciones y garra, confirmaciones `ACK` y estados de fallo. La definición binaria de estos mensajes, cadencias, tiempos límite y habilitación sigue pendiente. Se requiere una orden nueva de habilitación tras pérdida o reinicio, con las condiciones del robot verificadas. El estado del brazo tras pérdida de enlace se debe acordar según el montaje y las pruebas con carga.

RA1 y el protocolo de diagnóstico binario son programas y puentes distintos. Al flashear uno de ellos, la placa ejecutará ese firmware. El panel de banco existente está conectado a `/esp32_banco/estado` de RA1. El puente 0.2.0 publica `/esp32_diag/estado`, `/esp32_diag/base` y `/esp32_diag/brazo`. La integración del panel con los nuevos temas requiere adaptación.

## Evidencia conseguida

| Ensayo | Resultado registrado | Pendiente |
|---|---|---|
| D500 físico | Publicó `/scan` y se guardaron tres bags de estación. La estimación previa informó 4,83 cm de desplazamiento frente a 5 cm medidos. | Medición y montaje definitivos del sensor. |
| Enlace RA1 en placa | ESP32-S3 conectado, `42` con ACK y caducidad, pérdida USB, sesión nueva y rechazo de la sesión anterior. `-42` quedó confirmado tras reconexión. | Completar modelo exacto de placa y versiones de flasheo. |
| Panel en Raspberry | Captura con D500 y ESP32 conectados. Royer informó de enlace perdido al desconectar y recuperación al reconectar con LiDAR activo. | La caducidad al detener todo el arranque se observó en WSL, falta observarla en la Raspberry. |
| Detector con bags | El controlador Lua bloqueó las 449 ventanas de vista parcial, así como las de las vistas completas, por anchura insuficiente. Se verificó un control positivo sintético. | Identificar frente y referencia lateral de forma fiable para la estación física. |
| Diagnóstico 0.2.0 | Según su guía, el sketch compiló a objeto Xtensa y se probó con adaptadores y puente ROS por pseudoterminal en WSL. | Enlazado, carga con perfil de placa y prueba con sensores físicos. |

La medición de 4,83 cm corresponde al análisis previo de las dos paredes. La prueba posterior aplicó la rama de atraque del modelo a ventanas de 40 barridos. Sus supuestos y resultados están en el informe enlazado.

## Código de referencia y desarrollo

La carpeta [códigos ESP32 y Raspberry](../codigos_esp32_raspberry/) contiene `brazo_agarre.ino` y un firmware 4WD con cabeceras de encoders, IMU, brazo y protocolo. Royer informó que algunos movimientos de motores y efector fueron comprobados con ese material.

El sketch de brazo sirve como referencia para PCA9685, secuencia de garra y perfil de trayectoria. Su inicialización mueve servos y sus pines y pulsos deben contrastarse con el montaje. El firmware 4WD contiene lectura de encoders, IMU, filtros y estructura de lazos. Sus asignaciones, vía de 165 mm, PWM directo de servos y dirección independiente por rueda difieren del esquema adoptado. Su protocolo UART XOR tiene una vigilancia común para órdenes de base y brazo y acepta tramas repetidas. Una prueba local del analizador confirmó esos comportamientos. El contrato y el esquema vigentes gobiernan las adaptaciones.

## Secuencia de trabajo y pendientes

1. **Diagnóstico sin actuación.** Verificar el perfil de la placa y enlazar la versión 0.2.0 en Arduino IDE. Probar conexión y reconexión con el ESP32 y los canales sin seleccionar. El sketch establece `STBY` bajo y `OE` alto después de arrancar. Mantener desconectada la potencia de motores y servos durante el encendido y reinicio.
2. **Sensores.** Con el montaje disponible, comprobar cableado y tensión de cada entrada, A/B y signo de cada encoder, cuentas por vuelta de rueda, eje de IMU, tensión de BAT/PE y comportamiento de `GPIO3`. Seleccionar un sensor por vez y luego el conjunto, siguiendo el procedimiento de diagnóstico.
3. **Contrato de actuación y potencia.** Definir límites, vigencias, rearme y mensajes de mando. Verificar efecto de la parada física, fuente y límites de corriente de los motores, alimentación y continuidad de `VCC` en los TB6612FNG, niveles de `STBY` y `OE` en arranque y reinicio. Confirmar mapeo y calibración de canales del PCA9685, así como pulsos, sentido y límites de cada servo.
4. **Controles y pruebas individuales.** Con geometría y encoders calibrados, implementar y verificar PI de ruedas con referencias separadas y dirección común por lado. Definir el perfil y los límites de brazo y garra según la decisión de trayectoria sin realimentación externa. Registrar por separado referencias, lecturas disponibles, errores y condiciones de prueba.
5. **ROS 2 y misión.** Integrar el nuevo diagnóstico al panel, configurar las fuentes y validez de `/odom`, revisar el detector LiDAR, definir EKF y LQR y preparar la visualización del gemelo. Validar el seguimiento de la base y el brazo cuando existan mediciones reales adecuadas. La misión completa queda después de las pruebas del robot ensamblado.

La batería 3S, la vía de 325 mm y `POT_q3` en GPIO3 están registrados en el diseño actual. El pinout restante se confirma con la placa y el cableado. Los controles, las ganancias y los parámetros de calibración son pendientes de integración física.
