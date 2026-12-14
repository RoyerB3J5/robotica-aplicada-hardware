# Descripción del brazo de 4 GDL

El paquete instala el URDF y sus 26 mallas en su directorio `share`. Las
referencias `package://brazo_4gdl_description/meshes/` funcionan desde la
instalación. La fuente del modelo actual es `dibujo_brazo_2`: las cuatro
articulaciones del brazo y el TCP conservan sus marcos, ejes y límites; se
han añadido dos articulaciones y mallas de dedos para la garra.

El URDF declara `garra_dedo_B` como seguidor de `garra_dedo_A` con razón -1.
Esto describe la relación mecánica, pero no garantiza que CoppeliaSim aplique
`mimic`: los bancos del Hito 02 importan ambos dedos sin un controlador de
pinza ni coordinación de sus movimientos. La garra, sus colisiones y su
interacción con el tubo requieren validación adicional. Los archivos de
`install` deben regenerarse con la compilación para reflejar esta versión.

## Compilación y ejecución

En una terminal de Ubuntu 22.04 en WSL con ROS 2 Humble:

```bash
source /opt/ros/humble/setup.bash
cd /home/royerbj/proyecto_ra/ros2_ws
colcon build --packages-select brazo_4gdl_description --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
ros2 launch brazo_4gdl_description visualizar.launch.py
```

Se fija el Python del sistema porque en el entorno probado CMake seleccionó
`~/.local/bin/python3`, que no tenía `catkin_pkg`. Por defecto arrancan los
controles articulares y RViz. Para ejecutar sin interfaz gráfica:

```bash
ros2 launch brazo_4gdl_description visualizar.launch.py gui:=false rviz:=false
```

Los argumentos `gui` y `rviz` se pueden configurar independientemente. El
registro de las comprobaciones y sus límites está en
[Hito 01](../../../documentacion/Hito_01_Pasos_1_y_2.md).

El mantenedor y la licencia indicados en `package.xml` son provisionales y
están pendientes de definición por el equipo.
