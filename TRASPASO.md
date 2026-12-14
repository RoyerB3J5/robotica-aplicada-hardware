# Traspaso para continuar la integración

## Estado

El usuario informó enlace del diagnóstico 0.2.0 con ESP32-S3 y Raspberry. La lectura física de cada sensor sigue pendiente. La versión `esp32/firmware/esp32_diagnostico/` conserva el sketch de diagnóstico; el firmware de `esp32/firmware_preparacion/` incluye cabeceras PI y servo sin ejecutarlas y no fue compilado ni probado en placa. Ninguno implementa la actuación completa.

El panel de `raspberry/modo_hardware/panel.py` usa `RA_PANEL_PROTOCOLO=DIAG` para `/esp32_diag/{estado,base,brazo}` y `/scan`. Muestra valores de diagnóstico brutos, con caducidad y limpieza ante reconexión; una entrada seleccionada no confirma que el sensor esté conectado. El panel de misión de simulación no está integrado a hardware. Botones de misión, manual y brazo en el panel físico están deshabilitados y no envían comandos.

La pestaña **Pruebas individuales** permite seleccionar un sensor y ver su lectura e instrucciones. El perfil del sensor debe seleccionarse al arrancar el puente, como indica la pestaña; el panel no modifica ese perfil. El ensayo requiere observación humana y una lectura no determina automáticamente que el sensor funciona. Incluye un selector de actuadores con botón deshabilitado: no existe aún protocolo de actuación ni prueba de motores desde el panel. Las entradas de potenciómetros son opcionales y solo se usan si se instalan y verifican.

El panel también presenta una lista informativa de datos faltantes para el actuador seleccionado, tomada de `documentacion/configuracion_robot/levantamiento.json`. No es una autorización ni una comprobación física. Ver `documentacion/PRUEBAS_INDIVIDUALES_ACTUADORES.md` para el detalle del trabajo pendiente.

Acceso remoto desde otra ubicación: ver `documentacion/ACCESO_RASPBERRY_WIFI.md`. Los cuatro DS3218 articulares son de 180°, según confirmó Royer; los límites mecánicos y pulsos reales siguen pendientes.

## Pruebas locales en WSL

```bash
cd ~/proyecto_ra/entrega_robot_hardware/esp32/control_preparatorio
g++ -std=c++11 -Wall -Wextra -Werror probar_pi.cpp -o /tmp/ra_pi && /tmp/ra_pi
g++ -std=c++11 -Wall -Wextra -Werror probar_servo.cpp -o /tmp/ra_servo && /tmp/ra_servo
cd ~/proyecto_ra/entrega_robot_hardware/raspberry/calculos_preparatorios
python3 -m unittest -v
source /opt/ros/humble/setup.bash
cd ../modo_hardware
/usr/bin/python3 -m unittest -v test_panel_diagnostico
/usr/bin/python3 -m unittest -v test_requisitos_prueba
```

La prueba del panel requiere ROS 2 Humble y PyQt5 y usa la plataforma Qt offscreen. No conecta hardware y no sustituye pruebas de pérdidas USB reales o `/scan` en Raspberry.

## Instalar copia de diagnóstico en Raspberry

En WSL, sustituir `IP_ACTUAL` por la dirección comprobada de la Raspberry:

```bash
cd ~/proyecto_ra/entrega_robot_hardware
PI=robot_proy@IP_ACTUAL
ssh "$PI" 'mkdir -p ~/entrega_robot_hardware'
scp -r raspberry "$PI:~/entrega_robot_hardware/"
ssh "$PI" 'mkdir -p ~/entrega_robot_hardware/documentacion'
scp -r documentacion/configuracion_robot "$PI:~/entrega_robot_hardware/documentacion/"
```

Con firmware diagnóstico ya cargado, ESP32 y D500 conectados, ROS 2 Humble y el driver D500 instalados, arrancar el driver del D500 por el procedimiento existente. En otra terminal de Raspberry, comprobar `ls -l /dev/serial/by-id/`, sustituir `RUTA_ACTUAL` por el dispositivo ESP32 observado y ejecutar:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/entrega_robot_hardware/raspberry
/usr/bin/python3 -u puente_diagnostico.py --ros-args -p 'puerto:=RUTA_ACTUAL'
```

En una terminal gráfica distinta de Raspberry (o SSH con X11 funcional):

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/entrega_robot_hardware/raspberry
RA_PANEL_PROTOCOLO=DIAG /usr/bin/python3 modo_hardware/panel.py
```

Seleccionar sensores en el puente solo tras comprobar cableado y tensiones, según `documentacion/DIAGNOSTICO_ESP32.md`. Para usar el protocolo RA1, emplear sus guías originales y arrancar el panel sin la variable. No ejecutar dos puentes en el mismo puerto. El launch del banco RA1 tiene rutas de la instalación original y no lanza DIAG.

## Pendientes de implementación y validación

Consultar `documentacion/CONTRATO_RASPBERRY_ESP32.md` y `documentacion/configuracion_robot/README.md`. Faltan identidad física y pinout de placa, driver, calibraciones encoder/IMU, periodo, ganancias, inversión con dirección común, límites eléctricos y de actuación, asignaciones PCA9685 y calibración de cuatro DS3218 y la garra, protocolo de mando, vigilancia y rearme, parada física y retención segura del brazo. Sin sensores externos de posición, la referencia articular no confirma la posición real. La alimentación debe permanecer separada durante el diagnóstico.

La integración del panel completo de simulación, la estimación EKF, LQR y el detector de estación real siguen pendientes. Ensayar componente por componente y registrar evidencia antes de habilitar manual o misión. La imagen de simulación y sus registros no certifican el robot físico.
