# Punto 2 · Banco USB Raspberry Pi ↔ ESP32

El plan propone un ESP32-S3. El modelo exacto de placa, el chip y el puerto en la Raspberry se anotan durante el ensayo físico. Los sketches de referencia de CheapRobotArm accionan servos y pertenecen a otra integración. El firmware de Mauri y su contrato siguen pendientes, por lo que este banco usa el protocolo provisional RA1.

El [sketch de banco](firmware/esp32_banco/esp32_banco.ino) usa únicamente el puerto serie que provee la configuración de la placa. Guarda una consigna adimensional en RAM y la borra al vencer. El [puente](puente.py) usa los temas `/esp32_banco/consigna` y `/esp32_banco/estado` de tipo `std_msgs/msg/String` con contenido JSON. El estado indica `automatico_habilitado: false`, `movimiento_habilitado: false` y `sensores: "no_disponibles"` durante todo el ensayo. El D500 conserva su driver y su propio puerto.

## 1. WSL · Reproducir el ensayo local y copiar el puente

Usa un dominio ROS libre. La prueba compila el sketch con un adaptador local de Arduino, lo conecta al puente por un pseudoterminal y reproduce el rosbag histórico `esquina_vista_parcial` en el dominio aislado.

```bash
cd ~/proyecto_ra
source /opt/ros/humble/setup.bash
ROS_DOMAIN_ID=186 ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1 \
  /usr/bin/python3 -u pruebas_hardware/esp32_banco/prueba_local/verificar.py
```

Si la Raspberry tiene SSH habilitado, copia el puente con el usuario y host actuales. También puedes copiar el archivo al mismo directorio por un medio local.

```bash
cd ~/proyecto_ra
read -rp 'Usuario y host actuales de la Raspberry (usuario@host): ' PI
ssh "$PI" 'mkdir -p "$HOME/proyecto_ra/pruebas_hardware/esp32_banco"' &&
  scp pruebas_hardware/esp32_banco/puente.py \
    "$PI:proyecto_ra/pruebas_hardware/esp32_banco/"
```

## 2. Conectar y flashear el ESP32

1. Con el ESP32 desconectado, identifica la marca y el modelo de la placa por la serigrafía o documentación del fabricante. Anota también el módulo y el conector USB que vas a usar. La identidad reportada por el sketch corresponde al chip.
2. **Conecta ahora el ESP32 al equipo de flasheo** por un cable USB de datos. Para este ensayo la placa debe tener únicamente el cable USB conectado. Puedes usar Arduino IDE en Windows. Desde WSL abre la carpeta del sketch con el siguiente comando y abre `esp32_banco.ino` en el IDE.

   ```bash
   cd ~/proyecto_ra
   explorer.exe "$(wslpath -w "$PWD/pruebas_hardware/esp32_banco/firmware/esp32_banco")"
   ```

3. En Arduino IDE usa el core Arduino-ESP32 y selecciona el perfil y puerto del modelo identificado. Usa el conector y modo de carga de esa placa. Para ESP32-S3 por USB nativo habilita **USB CDC On Boot** y usa el modo CDC que corresponda al conector según el fabricante. Para un conector con puente USB–UART, configura `Serial` para UART0 cuando el perfil permita elegir. Registra la versión del core, el perfil y las opciones seleccionadas. [Guía de USB CDC de Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/cdc_dfu_flash.html) · [Opciones de placa Arduino-ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/guides/tools_menu.html)
4. **Flashea en este momento**, tras identificar la placa y el puerto. Espera a que termine la escritura. Cierra el monitor serie y desconecta el cable del equipo de flasheo. Mantén el ESP32 desconectado de la Raspberry hasta tomar el inventario inicial del siguiente paso.

## 3. Raspberry · Identificar el puerto antes de arrancar el puente

Conecta el D500 a la Raspberry en el puerto habitual y deja el ESP32 desconectado por ahora. En el chat «Configura SSH para Raspberry Pi» se usó `ssh robot_proy@192.168.18.208` desde la laptop. Si el router reasignó la IP, usa la actual. En una sesión SSH dedicada, ejecuta el mismo comando del ensayo:

```bash
source /opt/ros/humble/setup.bash
source ~/lidar_ws/install/setup.bash

LIDAR='/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0'
ros2 run ldlidar_stl_ros2 ldlidar_stl_ros2_node --ros-args \
  -p product_name:=LDLiDAR_LD19 \
  -p port_name:="$LIDAR" \
  -p port_baudrate:=230400 \
  -p topic_name:=scan \
  -p frame_id:=base_laser \
  -p laser_scan_dir:=true \
  -p enable_angle_crop_func:=false
```

Deja esa sesión abierta. Si el driver ya está corriendo y `/scan` llega en vivo, continúa directamente con el inventario. Usa el mismo `ROS_DOMAIN_ID` del driver en las nuevas sesiones. Conserva los registros físicos en el directorio que imprime el bloque siguiente.

```bash
source /opt/ros/humble/setup.bash
cd ~/proyecto_ra/pruebas_hardware/esp32_banco
/usr/bin/python3 -c 'import rclpy, serial; print("pySerial", serial.VERSION)'
RUN=$(mktemp -d "$HOME/registro_esp32_banco_XXXXXXXX")
printf 'Registro de banco: %s\n' "$RUN"
inventario() {
  ls -l /dev/serial/by-id /dev/serial/by-path /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
}
inventario | tee "$RUN/usb_antes.txt"
ros2 topic info /scan --verbose | tee "$RUN/scan_publicador.txt"
```

Si falta pySerial, instala `python3-serial` con `sudo apt install python3-serial`. El comando `ros2 topic info` debe mostrar el publicador del D500.

**Conecta ahora el ESP32 ya flasheado a la Raspberry** con el cable de datos. Compara ambos inventarios. El puerto del D500 debe seguir presente. Elige la ruta nueva del ESP32 en `/dev/serial/by-id/` si es única. Si no hay identidad única, usa `/dev/serial/by-path/` y reconecta al mismo conector físico. Si solo existe un `ttyACM*` o `ttyUSB*` nuevo y usas esa ruta, repite el inventario al reconectar y reinicia el puente si cambió.

```bash
inventario | tee "$RUN/usb_despues.txt"
diff -u "$RUN/usb_antes.txt" "$RUN/usb_despues.txt"
read -rp 'Ruta identificada del ESP32: ' PUERTO
udevadm info --query=property --name="$PUERTO" | tee "$RUN/esp32_udev.txt"
ls -l "$(readlink -f "$PUERTO")"
test -c "$PUERTO" && test -r "$PUERTO" && test -w "$PUERTO" &&
  printf 'Puerto accesible: %s\n' "$PUERTO"
read -rp 'Modelo de placa / módulo / core Arduino-ESP32 / perfil y opciones: ' PLACA
{
  date --iso-8601=seconds
  printf 'Placa y flasheo: %s\nPuerto seleccionado: %s\n' "$PLACA" "$PUERTO"
  printf 'Raspberry: '
  tr -d '\000' </proc/device-tree/model
  printf '\nROS_DISTRO=%s ROS_DOMAIN_ID=%s\n' "$ROS_DISTRO" "$ROS_DOMAIN_ID"
  uname -m
  sha256sum puente.py
} | tee "$RUN/equipo.txt"
```

Si el puerto confirmado pertenece al grupo `dialout` y tu usuario carece de acceso, añade tu usuario con `sudo usermod -aG dialout "$USER"` y vuelve a iniciar sesión. Antes de continuar, comprueba otra vez el puerto y conserva la ruta del registro.

## 4. Raspberry · Ejecutar y registrar el punto 2

### Terminal A · Puente

En la terminal del inventario, con `RUN` y `PUERTO` ya definidos:

```bash
set -o pipefail
/usr/bin/python3 -u puente.py --ros-args -p "puerto:=$PUERTO" 2>&1 \
  | tee "$RUN/puente.log"
```

Espera `enlace_confirmado` con `chip`, `sesion` y `secuencia_activa: 0`. El puente confirma el enlace tras recibir identificación y respuesta a un latido.

### Terminal B · /scan en vivo

Déjala corriendo durante todo el ensayo de la terminal C. Usa el mismo entorno ROS del driver y la ruta de registro de la terminal A.

```bash
source /opt/ros/humble/setup.bash
read -rp 'Directorio de registro del ensayo: ' RUN
PYTHONUNBUFFERED=1 ros2 topic hz /scan --window 20 \
  | awk '{print strftime("%Y-%m-%dT%H:%M:%S%z"), $0; fflush()}' \
  | tee "$RUN/scan_hz.log"
```

Comprueba que sigue mostrando recepciones antes y durante el corte del ESP32 y después de la reconexión. Mantén el D500 enchufado y evita reproducir un rosbag en este ensayo.

### Terminal C · Consigna y desconexión

```bash
source /opt/ros/humble/setup.bash
read -rp 'Sesión del evento enlace_confirmado (solo los 16 caracteres): ' SESION
ros2 topic pub --once /esp32_banco/consigna std_msgs/msg/String \
  "{data: '{\"sesion\":\"$SESION\",\"valor\":42}'}"
```

1. En A, guarda la correspondencia entre `envio` y `ack` para el valor `42`. Deben compartir secuencia. Observa que `secuencia_activa` toma esa secuencia y vuelve a `0` alrededor de un segundo después mientras el enlace sigue conectado. `consigna_confirmada` conserva el último ACK de la sesión como historial.
2. **Desconecta solo el cable del ESP32 de la Raspberry.** A debe registrar `enlace_perdido` por `error_puerto` o `sin_latido` y limpiar la sesión y la confirmación. B debe seguir recibiendo `/scan`.
3. **Reconecta el ESP32 al mismo conector.** A debe recuperar `enlace_confirmado` con otra sesión, `secuencia_activa: 0` y `consigna_confirmada: null`. Repite el comando anterior conservando `SESION` de la primera conexión. Debe aparecer `consigna_rechazada_sesion_o_enlace` sin ACK de esa orden.
4. Introduce la nueva sesión y envía una consigna nueva. Comprueba ACK, caducidad y el estado final conectado, con ambos permisos en `false` y `secuencia_activa: 0`.

```bash
read -rp 'Nueva sesión del evento enlace_confirmado: ' SESION
ros2 topic pub --once /esp32_banco/consigna std_msgs/msg/String \
  "{data: '{\"sesion\":\"$SESION\",\"valor\":-42}'}"
ros2 topic echo --once /esp32_banco/estado
```

Detén A y B con Ctrl+C al finalizar y conserva el directorio `RUN`. El punto 2 se cierra con ACK en la placa identificada, caducidad, recuperación sin reenvío y coexistencia del `/scan` del D500. Guarda también la identidad y las opciones de flasheo del sketch, así como el registro de la sesión anterior rechazada.

## Contrato provisional RA1

USB serie a 115200, 8N1. Trama ASCII `RA1,TIPO,SESION,SEQ,DATO,CRC\n` con LF y un máximo de 127 bytes antes de LF. `CRC` es CRC-16/CCITT-FALSE sobre el texto anterior a la última coma (polinomio `0x1021`, inicial `0xFFFF`, cuatro hexadecimales en mayúsculas). La sesión es un identificador aleatorio de 16 hexadecimales en minúsculas que cambia al abrir el puerto. Dentro de una sesión `PING` y `SET` comparten una secuencia decimal creciente de `1` a `2147483647`.

| Dirección | Tipo | SEQ | DATO |
|---|---|---|---|
| Pi → ESP32 | `HELLO` | `0` | `-`, inicia una sesión o confirma la actual |
| ESP32 → Pi | `READY` | `0` | Modelo del chip, confirma la sesión |
| Pi → ESP32 | `PING` | Secuencia nueva | `-` |
| ESP32 → Pi | `PONG` | Secuencia del `PING` | Secuencia de la última consigna aún vigente, o `0` |
| Pi → ESP32 | `SET` | Secuencia nueva | Entero decimal canónico adimensional entre −100 y 100, después del primer latido |
| ESP32 → Pi | `ACK` | Secuencia del `SET` | Mismo valor, aceptado en RAM |

El puente comprueba sesión, secuencia, CRC y valor antes de aceptar un ACK. Emite un `PING` cada 250 ms si ya recibió la respuesta anterior. Los 1,5 s de plazo de latido dejan margen para seis intervalos nominales en el banco. Se miden con relojes monótonos, desde el último `PONG` válido en la Pi y desde el último `PING` válido en el ESP32. Sin latido, el ESP32 elimina la sesión y la consigna. La consigna caduca en el ESP32 a los 1.000 ms incluso si continúan llegando latidos. El puente descarta el ACK pendiente a los 1,5 s, sin reenviar. Ante pérdida del puerto o de latido, limpia el estado y reintenta con una sesión nueva. Las solicitudes ROS deben indicar la sesión vigente. La suscripción tiene durabilidad volátil y el puente no conserva consignas para reenvío.

## Registro local · 12 de diciembre de 2026

[Salida del ensayo en WSL con ROS 2 Humble](prueba_local/resultado_humble.log). El sketch se compiló para el adaptador C++ de prueba y se ejecutó detrás de un pseudoterminal.

| Verificación | Resultado local |
|---|---|
| Conexión | Identificación `EMU-ESP32` y primer `PONG` en el dominio aislado |
| Consigna | Envío de `42` y ACK en secuencia `2`. Se observó la secuencia activa y su retorno a cero |
| Pérdida | Emulador en pausa produjo `sin_latido`. El cierre del pseudoterminal produjo `error_puerto` |
| Reconexión | Sesión nueva en ambos casos. El puente borró la confirmación anterior y rechazó una orden de la sesión anterior. La orden nueva `-42` recibió ACK y caducó |
| Coexistencia | Se recibieron 54 escaneos con sellos distintos al reproducir el bag histórico, con recepciones antes y después del corte |
| Estado | Automático y movimiento permanecieron deshabilitados. Sensores del ESP32 informados como no disponibles |

El ensayo posterior en Raspberry con ESP32-S3 real cumplió el criterio funcional del punto 2. Royer informó que el D500 continuó publicando durante el ensayo. Se conserva la [evidencia compartida y los datos de identificación pendientes](REGISTRO_PLACA_2026-12-12.md).
