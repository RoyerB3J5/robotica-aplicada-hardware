# Guía de conexión e instalación para el banco de hardware

Esta guía acompaña la entrega de diagnóstico; no convierte el proyecto en un robot listo para mover actuadores. El 14 de diciembre se comprobó Ubuntu Server 22.04.5 de 64 bits, SSH y Wi-Fi en la Raspberry reinstalada. La instalación de ROS y las pruebas descritas aquí deben repetirse en el sistema nuevo: no se ha comprobado todavía toda la secuencia tras la reinstalación.

## 1. Conectarse a la Raspberry

Enciende la Raspberry con su microSD y una fuente adecuada. Para el primer arranque de una instalación nueva, espera al menos 10 minutos con alimentación estable. Puedes conectar la Raspberry por Ethernet al router y la laptop al Wi-Fi del mismo router; también pueden estar ambas por Wi-Fi. Una red de invitados o punto de acceso que aísle clientes puede impedir la conexión.

Busca `proyecto-ra` en los clientes del router. En el banco se observó `192.168.18.208` por Ethernet y `192.168.18.213` por Wi-Fi: son ejemplos que pueden cambiar. El Ethernet registrado tiene MAC `2c:cf:67:34:db:60`. En una terminal de la laptop:

```bash
ssh robot_proy@IP_ACTUAL
```

La contraseña del usuario se entrega por un canal privado. Alternativamente, prueba `ssh robot_proy@proyecto-ra.local` si la red resuelve nombres mDNS. El primer acceso pide confirmar la huella de la clave del servidor. Tras reinstalar puede aparecer `REMOTE HOST IDENTIFICATION HAS CHANGED`: verifica la huella nueva directamente en la Raspberry por un canal confiable y la identidad del equipo; entonces elimina la clave anterior con `ssh-keygen -R IP_ACTUAL` y vuelve a conectar. No desactives la comprobación de claves.

`No route to host` indica que no se logró alcanzar la dirección; revisa IP y conexión. `Connection refused` indica que se alcanzó un equipo pero no aceptó SSH: espera el primer arranque y comprueba el servicio. `Permission denied` aparece en la autenticación: revisa usuario y método. El router puede mantener entradas antiguas como Offline.

## 2. Agregar redes Wi-Fi antes de trasladar la Raspberry

En este sistema la interfaz es `wlan0` y la configuración está en `/etc/netplan/50-cloud-init.yaml`. Mantén Ethernet conectado mientras editas. No pegues contraseñas en chats, capturas ni repositorios. En la Raspberry:

```bash
sudo nano /etc/netplan/50-cloud-init.yaml
```

Dentro de `wifis` → `wlan0` → `access-points`, añade cada nombre exacto al mismo nivel que las redes existentes. Conserva Ethernet, `dhcp4` y el resto del archivo. Ejemplo parcial; no reemplaces el archivo completo:

```yaml
      access-points:
        "NOMBRE_DE_RED":
          password: "CONTRASENA_PRIVADA"
        "OTRA_RED":
          password: "OTRA_CONTRASENA"
```

Usa espacios, no tabulaciones. Guarda con Ctrl+O, Enter y Ctrl+X. Las contraseñas con caracteres especiales requieren comillas YAML válidas. Prueba y acepta con Enter si todo funciona:

```bash
sudo chmod 600 /etc/netplan/50-cloud-init.yaml
sudo netplan try
ip -br addr show wlan0
```

Prueba una segunda sesión SSH usando la IP de `wlan0` antes de desconectar Ethernet. `wlan0 DOWN` o `NO-CARRIER` significa que aún no está asociada; tener Ethernet conectado no impide usar Wi-Fi. Para diagnosticar sin imprimir contraseñas:

```bash
sudo wpa_cli -i wlan0 status
sudo wpa_cli -i wlan0 scan
sleep 15
sudo wpa_cli -i wlan0 scan_results
sudo wpa_cli -i wlan0 list_networks
```

El SSID guardado debe coincidir exactamente con uno visible; por ejemplo, `RED` y `RED 5G` son distintos. Si una red nueva no se preparó antes, usa Ethernet para conectarte y configurarla. Para apagar correctamente ejecuta `sudo poweroff` y espera a que se apague antes de cortar alimentación.

## 3. Preparar Ubuntu y ROS 2 Humble

En una sesión SSH de la Raspberry comprueba `cat /etc/os-release` y `uname -m`: los siguientes pasos son para Ubuntu 22.04 Jammy y `aarch64`. Mantén alimentación y conexión estables. La instalación usa Internet y espacio libre; `df -h /` permite comprobarlo.

```bash
sudo apt update
sudo apt upgrade
sudo apt install -y software-properties-common curl git build-essential cmake \
  python3-serial python3-pyqt5 python3-yaml xauth
sudo add-apt-repository universe
sudo apt update
```

Lee las operaciones propuestas por `apt upgrade` antes de confirmarlas. La guía ROS recomienda actualizar el sistema antes de instalar dependencias en Jammy. Configura el repositorio oficial siguiendo sus [instrucciones actuales](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html); a fecha de esta guía:

```bash
export ROS_APT_SOURCE_VERSION=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest | awk -F/ '{print $NF}')
curl -fL -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update
sudo apt install ros-humble-ros-base ros-dev-tools
```

La base ROS incluye comunicación y herramientas sin escritorio. En cada terminal de la Raspberry:

```bash
source /opt/ros/humble/setup.bash
ros2 --help
/usr/bin/python3 -c 'import rclpy, serial; from PyQt5 import QtCore; print("Dependencias Python OK")'
```

Si se necesita el panel gráfico en la laptop, SSH normal no transporta la ventana: se necesita `ssh -X`, X11 habilitado en el servidor SSH y una pantalla X funcional en la laptop, o una sesión gráfica local. Esto debe comprobarse con el equipo concreto. CoppeliaSim y la simulación tienen requisitos aparte: [guía de simulación](ENTREGA_SIMULACION_ROS2.md).

## 4. Obtener el código y preparar el LiDAR D500

El repositorio de entrega no contiene el driver D500 ni artefactos compilados. En la Raspberry:

```bash
cd ~
git clone https://github.com/RoyerB3J5/robotica-aplicada-hardware.git
mkdir -p ~/lidar_ws/src
cd ~/lidar_ws/src
git clone https://github.com/ldrobotSensorTeam/ldlidar_stl_ros2.git
source /opt/ros/humble/setup.bash
cd ~/lidar_ws
colcon build --symlink-install
source ~/lidar_ws/install/setup.bash
ros2 pkg executables ldlidar_stl_ros2
```

El código fuente del fabricante puede cambiar; registra `git -C ~/lidar_ws/src/ldlidar_stl_ros2 rev-parse HEAD`. La copia del controlador que se probó antes de reinstalar quedó respaldada fuera del repositorio; no se ha comparado con la versión actual del fabricante. Si la compilación falla, conserva el mensaje. No se afirma validación física con esta instalación nueva.

Con D500 conectado, identifica su adaptador y comprueba permisos:

```bash
ls -l /dev/serial/by-id/
groups
```

Si el dispositivo pertenece a `dialout` y no tienes acceso: `sudo usermod -aG dialout "$USER"`, cierra y vuelve a abrir la sesión SSH. No uses `chmod 777`. Con la ruta identificada, sustituye `RUTA_DEL_LIDAR`:

```bash
source /opt/ros/humble/setup.bash
source ~/lidar_ws/install/setup.bash
ros2 run ldlidar_stl_ros2 ldlidar_stl_ros2_node --ros-args \
  -p product_name:=LDLiDAR_LD19 -p port_name:=RUTA_DEL_LIDAR \
  -p port_baudrate:=230400 -p topic_name:=scan -p frame_id:=base_laser \
  -p laser_scan_dir:=true -p enable_angle_crop_func:=false
```

En otra sesión con ROS cargado: `ros2 topic hz /scan` y `ros2 topic echo /scan --once`. `Ctrl+C` detiene cada proceso. Identifica de nuevo los puertos tras cambiar adaptadores o conexiones.

## 5. ESP32 y panel de diagnóstico

En la laptop de programación instala Arduino IDE y el soporte de placas [Arduino-ESP32 de Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html). Identifica el modelo real de placa y puerto; elige el perfil y opciones que correspondan. Abre `esp32/firmware/esp32_diagnostico/esp32_diagnostico.ino` de esta entrega, conserva las cabeceras junto al sketch y carga el firmware de diagnóstico 0.2.0. La versión concreta de core y perfil que funcionó en el banco debe registrarla el equipo; no está fijada en esta entrega. Mantén desconectada la potencia de motores y servos durante las pruebas de diagnóstico.

En la Raspberry, con el ESP32 conectado por USB e identificado por `/dev/serial/by-id/`, sustituye `RUTA_DEL_ESP32`:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/robotica-aplicada-hardware/raspberry
/usr/bin/python3 -u puente_diagnostico.py --ros-args -p puerto:=RUTA_DEL_ESP32
```

Con el LiDAR y el puente activos, en otra sesión gráfica compatible y con el mismo entorno ROS:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/robotica-aplicada-hardware/raspberry
RA_PANEL_PROTOCOLO=DIAG /usr/bin/python3 modo_hardware/panel.py
```

Para observar sin interfaz gráfica, usa en otra sesión `ros2 topic echo /esp32_diag/estado --once`, con el mismo `ROS_LOCALHOST_ONLY`. Los perfiles de sensores, los puertos y las pruebas están en [diagnóstico ESP32](DIAGNOSTICO_ESP32.md) y [traspaso](../TRASPASO.md); algunas rutas históricas allí se refieren a la copia original, no a este clon. RA1 y DIAG son protocolos distintos: no ejecutar dos puentes sobre el mismo puerto. El launch RA1 incluido usa rutas históricas y no inicia DIAG automáticamente.

El panel físico muestra diagnóstico; controles manuales y de misión no están habilitados. Las calibraciones, el control de motores/servos y la integración completa siguen pendientes. Una lectura de sensor o una prueba de simulación no valida el funcionamiento físico del robot.
