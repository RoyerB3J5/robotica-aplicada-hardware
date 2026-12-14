# Punto 3 · Diagnóstico de hardware en ROS 2

El arranque ejecuta el driver del D500 y el puente RA1. La ventana de diagnóstico se abre desde otra terminal. Los tres procesos usan ROS 2 Humble en la Raspberry. El panel consume `/scan` y `/esp32_banco/estado`, y el arranque desactiva la entrada de consignas del puente.

## WSL · Copiar archivos

Usa la IP actual de la Pi. Si todavía están corriendo el D500 y el puente del punto 2, detenlos con Ctrl+C en sus respectivas terminales antes de iniciar este arranque.

```bash
cd ~/proyecto_ra
PI=robot_proy@192.168.18.208
ssh "$PI" 'mkdir -p ~/pruebas_hardware/{modo_hardware,esp32_banco}'
scp pruebas_hardware/modo_hardware/{banco.launch.py,panel.py} \
  "$PI:pruebas_hardware/modo_hardware/"
scp pruebas_hardware/esp32_banco/puente.py "$PI:pruebas_hardware/esp32_banco/"
```

## Raspberry · Arranque

Conecta el D500 y el ESP32 ya flasheado en sus puertos del banco. En la primera sesión SSH:

```bash
source /opt/ros/humble/setup.bash
source ~/lidar_ws/install/setup.bash
cd ~/pruebas_hardware
ros2 launch modo_hardware/banco.launch.py
```

El arranque usa las rutas USB verificadas en el punto 2. Si cambiaron, pasa `puerto_lidar:=/dev/serial/by-id/...` o `puerto_esp32:=/dev/serial/by-id/...` al comando. Deja esta terminal abierta para ver los eventos del puente.

## Raspberry · Ventana del panel

En una segunda sesión SSH, abierta desde **WSL con `ssh -X robot_proy@192.168.18.208`**, ejecuta:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/pruebas_hardware
/usr/bin/python3 modo_hardware/panel.py
```

Usa el mismo `ROS_DOMAIN_ID` en ambas sesiones si configuraste uno. El panel requiere `python3-pyqt5` en la Pi. Para abrir la ventana por SSH también se requiere `xauth` y reenvío X11 habilitado en el servidor SSH, además de una pantalla X disponible en la laptop. Si prefieres abrirlo en el escritorio de la Pi, ejecuta el mismo bloque en una terminal gráfica local.

## Comprobación en el banco

1. Comprueba que el panel muestra el D500 en vivo y el ESP32 como conectado. Ruedas, odometría y articulaciones deben figurar como «Sin medición».
2. Desconecta solo el ESP32. El panel debe mostrar «Enlace perdido» y seguir dibujando el escaneo. Reconéctalo al mismo puerto. El estado debe volver a «Conectado».
3. Si se detiene el arranque, el panel debe eliminar el escaneo anterior y marcar las dos fuentes como caducadas. Los plazos son 1 s para `/scan` y 1,5 s para `/esp32_banco/estado`, medidos desde la recepción en el panel.

En Humble local se ejercitó el lanzamiento con un sustituto del driver, la ausencia de una suscripción de consignas, la recepción de `LaserScan` y estado RA1, el aviso de enlace perdido y la caducidad en el panel.

El 13 de diciembre de 2026 Royer compartió una captura de la ventana por SSH con el D500 en vivo, el ESP32-S3 conectado y las mediciones ausentes indicadas. Comunicó que al desconectar el ESP32 el panel mostró enlace perdido, el LiDAR continuó funcionando y al reconectarlo volvió a mostrar conectado. La prueba de caducidad al detener el arranque se ejecutó en WSL y queda pendiente de observación en la Raspberry.
# Panel con puente de diagnóstico 0.2.0

El panel mantiene RA1 como opción predeterminada. Para usar el puente 0.2.0, con el D500 y el puente de diagnóstico ya iniciados en terminales separadas, ejecutar en otra terminal de la Raspberry con sesión gráfica disponible:

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
cd ~/pruebas_hardware
RA_PANEL_PROTOCOLO=DIAG /usr/bin/python3 modo_hardware/panel.py
```

Este modo escucha `/esp32_diag/estado` exclusivamente; no conecta el puente ni carga el firmware por sí mismo. Se puede volver al banco RA1 iniciando el panel sin esa variable. No ejecutar ambos puentes sobre el mismo puerto. La adaptación requiere una prueba en la Raspberry; continúa mostrando ruedas, odometría y articulaciones como sin medición.

