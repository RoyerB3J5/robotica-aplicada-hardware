# Hito 01: pasos 1 y 2

## Entorno y paquete

Se verificó el entorno Ubuntu 22.04 en WSL con ROS 2 Humble, `colcon`, CMake,
`make`, RViz2, interfaz gráfica y `check_urdf`. El paquete
`brazo_4gdl_description` contiene el URDF y las 22 mallas referenciadas. Se
confirmaron los SHA-256 de las mallas; el URDF coincide con el original salvo
por la adaptación de las rutas de mallas a `package://`.

La primera compilación falló porque CMake seleccionó `~/.local/bin/python3`,
sin `catkin_pkg`. Se compiló correctamente seleccionando el Python del sistema:

```bash
source /opt/ros/humble/setup.bash
cd /home/royerbj/proyecto_ra/ros2_ws
colcon build --packages-select brazo_4gdl_description --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
ros2 launch brazo_4gdl_description visualizar.launch.py
```

Se compiló el código del workspace con artefactos en `/tmp`. El lanzamiento se verificó desde ese directorio, usando el paquete instalado. `check_urdf` también validó el modelo.

## Comprobaciones de ejecución

En ejecución sin interfaz se publicaron las cuatro juntas en cero y la
transformación `base_link` → `tcp` dio z = 0,438 m redondeado; el valor nominal
es 0,4376 m. Arrancaron RViz y los controles deslizantes, y RViz informó
OpenGL 4.1. Estas comprobaciones de arranque no constituyen una inspección
visual del modelo ni una prueba de movimiento mediante los controles.

Con el URDF instalado, se publicó una consigna de 0,25 rad en `/joint_states` para cada articulación por separado, manteniendo las otras tres en cero. Se confirmó el ángulo correspondiente mediante TF en las cuatro articulaciones, usando un `ROS_DOMAIN_ID` aislado y sin hardware. Esta prueba es independiente del arranque de los controles deslizantes y RViz.

KDL emitió un aviso por la inercia en el enlace raíz, conservada del modelo
original. La publicación de TF funcionó durante la comprobación.

## Trabajo pendiente

Los pasos 3 y 4 comprenden la comparación con MATLAB y la integración con el
simulador. Las pruebas de hardware corresponden a etapas futuras. El
mantenedor y la licencia del paquete son provisionales y quedan por definir.
