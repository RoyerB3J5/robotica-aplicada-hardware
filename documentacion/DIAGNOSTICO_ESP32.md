# Firmware de diagnóstico 0.2.0 · ESP32-S3 y Raspberry Pi

El sketch pone `STBY` en bajo y `OE` en alto después de arrancar. Solo intercambia identificación, estado y lecturas de sensores. Mantén desconectada la alimentación de motores y servos, incluido el intervalo de encendido y reinicio. La lógica del ESP32 va por USB en la prueba inicial.

## Hoy · ESP32 solo

1. En Arduino IDE abre `firmware/esp32_diagnostico/esp32_diagnostico.ino`. Usa el perfil y el conector USB que funcionaron en el banco anterior. Deja las cabeceras junto al `.ino`. Pulsa **Subir** una vez.
2. Cierra el monitor serie y conecta el ESP32 a la Raspberry. Si otro puente usa ese puerto, detenlo con Ctrl+C.
3. Desde WSL copia la versión nueva del puente. Ajusta la IP si cambió.

```bash
cd ~/proyecto_ra
PI=robot_proy@192.168.18.208
ssh "$PI" 'mkdir -p ~/pruebas_hardware/esp32_diagnostico' &&
  scp pruebas_hardware/esp32_diagnostico/puente.py \
    "$PI:pruebas_hardware/esp32_diagnostico/"
```

En la **Raspberry**, verifica la ruta del ESP32 con `ls -l /dev/serial/by-id/`. Si coincide con la del banco anterior, arranca aquí el puente:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/pruebas_hardware/esp32_diagnostico
PUERTO=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5C83119453-if00
/usr/bin/python3 -u puente.py --ros-args -p "puerto:=$PUERTO"
```

Espera `ESP32 conectado, firmware 0.2.0`. Desenchufa el USB y verifica `Enlace perdido`. Reconéctalo y espera `ESP32 conectado` otra vez, con el mismo proceso del puente. En esta prueba los sensores aparecen como `null` porque el perfil por defecto deja todos sin seleccionar.

En una segunda sesión de la Raspberry, ejecuta una vez:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 topic echo /esp32_diag/estado --once
```

El estado muestra `movimiento_habilitado: false` y `automatico_habilitado: false`. Para comprobar las lecturas usa la misma terminal con `ros2 topic echo /esp32_diag/base` o `ros2 topic echo /esp32_diag/brazo`. Pulsa Ctrl+C para salir de la observación.

## Mañana · Un sensor a la vez y luego en conjunto

Deja la placa con este mismo firmware. Para cablear cada sensor, corta primero la alimentación de la placa y verifica sus conexiones con el esquema. Para seleccionar un perfil distinto basta con detener y volver a iniciar **el puente** en su misma terminal. Conserva `PUERTO` y el entorno ROS.

| Ensayo | Añade al comando de arranque del puente | Observa en la otra terminal |
|---|---|---|
| Encoder de rueda delantera izquierda | `-p encoders:=DI` | `/esp32_diag/base`. Al girar a mano esa rueda, cambia `cuentas.DI`. Verifica que al invertir el giro cambie el sentido del conteo. Repite con `TI`, `DD` y `TD`. |
| Potenciómetro `q1` | `-p potenciometros:=q1` | `/esp32_diag/brazo`. Al mover la articulación a mano, varía la primera posición de `pot_adc`. Repite por separado con `q2`, `q3` y `q4`. Con `q3` comprueba también el reinicio en distintas posiciones. |
| IMU MPU6050 | `-p imu:=true` | `/esp32_diag/base`. `gyro_z_raw` debe dejar de ser `null` y responder al giro alrededor del eje Z del módulo. |
| Monitores BAT y PE | `-p bat:=true` o `-p pe:=true` | `/esp32_diag/estado`. Activa estas entradas tras comprobar el circuito y su tensión en el pin. Los resultados son cuentas de ADC. |
| Todos los encoders, potenciómetros e IMU ya comprobados | `-p encoders:=DI,TI,DD,TD -p potenciometros:=q1,q2,q3,q4 -p imu:=true` | `/esp32_diag/base` y `/esp32_diag/brazo`. Mueve a mano un eje por vez y verifica que cambie su canal. Comprueba que la telemetría y el enlace se mantienen. |

Por ejemplo, para el primer encoder:

```bash
/usr/bin/python3 -u puente.py --ros-args -p "puerto:=$PUERTO" -p encoders:=DI
```

Cuando todos los sensores hayan pasado individualmente puedes arrancar un único puente con el perfil combinado. Los campos configurados permiten observar lecturas brutas. La prueba a mano confirma que cada canal responde. Los conteos por vuelta, los factores de escala, el cero, la orientación y los límites siguen siendo datos de calibración del montaje.

## Antes de las pruebas con movimiento

El firmware de esta carpeta cubre la prueba conjunta de sensores. Para probar actuadores con potencia, confirma primero la parada física y qué corta, los niveles de `STBY` y `OE` durante reinicio, y las referencias admitidas por cada dispositivo. Para ruedas se debe confirmar sentido de giro y respuesta del encoder con la base asegurada. Para servos se necesitan los límites de pulsos por canal y el procedimiento de arranque sin carga. La prueba del robot en movimiento queda para después de verificar cada componente.

## Formato de diagnóstico v1

115200, 8N1. Cada trama usa COBS y termina en `00`. Antes de codificar se compone de `versión:u8, tipo:u8, sesión:u32, secuencia:u32, longitud:u8, carga, CRC:u16`. Los campos multibyte van en little endian. CRC-16/CCITT-FALSE con inicial `0xFFFF` sobre cabecera y carga. La Pi genera la sesión al abrir el puerto. Las secuencias de la Pi y el ESP32 son independientes y empiezan en 1.

| Tipo hex | Dirección | Carga |
|---|---|---|
| `01 HELLO` | Pi → ESP32 | Tres `u8` con máscaras de encoders, potenciómetros y extras. Extras usa los bits 0 para BAT, 1 para PE y 2 para IMU. El firmware también acepta una carga vacía de un puente 0.1.0 y aplica los valores de `sensores.h`. |
| `02 READY` | ESP32 → Pi | Versión del firmware en tres `u8` y eco de la secuencia de `HELLO` en `u32`. |
| `03 FB_STATUS` | ESP32 → Pi | Tiempo desde arranque `u32` en ms, máscara `u8` y dos `u16` para BAT y PE. Bits 0 y 1 indican entradas seleccionadas. |
| `04 FB_BASE` | ESP32 → Pi | Tiempo `u32` en ms, máscara `u8`, cuatro `i32` de encoder (DI, TI, DD, TD) y `i16` de giroscopio Z. Bits 0–3 indican entradas seleccionadas y bit 4 una lectura válida de la IMU. Las cuentas se acumulan módulo 2^32. |
| `05 FB_ARM` | ESP32 → Pi | Tiempo `u32` en ms, máscara `u8` y cuatro `u16` de ADC (q1…q4). Bits 0–3 indican entradas seleccionadas. |

El perfil queda fijo durante cada sesión. La Pi manda un `HELLO` nuevo cada 250 ms. Ambos lados caducan tras 1,5 s sin la solicitud o respuesta esperada. La Pi concede hasta 4 s al abrir el puerto para el arranque inicial. Base y brazo se muestrean nominalmente cada 50 ms y el estado cada 500 ms. Los tiempos en ms son del ESP32 y pueden desbordarse.

## Verificación de 0.2.0

El archivo del sketch compiló a objeto con el compilador Xtensa y las cabeceras de Arduino-ESP32 3.3.12, con USB CDC activado y desactivado. En WSL se ejecutó el sketch con adaptadores de USB, GPIO e I²C y el puente ROS 2 Humble por un pseudoterminal. Pasaron los perfiles vacío, parcial y combinado, la publicación de canales seleccionados, los permisos en falso y la desconexión. Queda por verificar el enlazado y la carga desde Arduino IDE con la placa seleccionada, además de la respuesta de cada sensor físico.
