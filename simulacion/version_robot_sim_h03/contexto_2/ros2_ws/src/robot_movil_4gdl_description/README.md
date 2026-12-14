# robot_movil_4gdl_description

Paquete ROS 2 con la descripción (xacro) del robot móvil 4WD skid-steer + brazo RRRR de 4 GDL.
Los parámetros salen de `0_comun/parametros_robot.m` (todos ASUMIDOS; actualízalos con tu CAD).

## Estructura (inspirada en la organización típica de paquetes ROS, no copiada de nadie)
```
robot_movil_4gdl_description/
├── urdf/robot_movil_4gdl.urdf.xacro   # carro + brazo + tcp
├── launch/display.launch.py           # robot_state_publisher + GUI de joints + RViz
└── rviz/display.rviz
```
Paquetes que conviene crear después: `_control` (ros2_control / controladores),
`_moveit_config` (MoveIt 2, grupo "brazo" base=torreta, tip=tcp), `_gazebo`.

## Correr (Ubuntu 22.04 + ROS 2 Humble, o WSL2)
```bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_movil_4gdl_description display.launch.py
```

## Cadena cinemática
`base_footprint → base_link → {4 ruedas continuas}`
`base_link → q1_cintura(z) → torreta → q2_hombro → eslabon2 → q3_codo → eslabon3 → q4_muneca → eslabon4_pinza → tcp`

Los ejes de cabeceo son `0 -1 0` para que q2 sea el ángulo sobre la horizontal
(igual que `brazo_cin_directa.m`). Con q = 0 el brazo queda horizontal hacia +x;
con q2 = 90° y q3 = q4 = 0 queda vertical con alcance d1+L2+L3+L4 = 0.25 m.

## Pasar a tu CAD real
1. En SolidWorks: guarda cada pieza/ensamble (S0..S5, chasis, rueda, efector) como STL en metros.
2. Copia los STL a `meshes/` (añade `meshes` al `install(DIRECTORY ...)` del CMakeLists).
3. Sustituye `<box>`/`<cylinder>` del `<visual>` por
   `<mesh filename="package://robot_movil_4gdl_description/meshes/xxx.stl"/>`
   (deja las primitivas en `<collision>`, es más rápido).
4. Copia masas, CM e inercias de *Propiedades físicas* de SolidWorks a `<inertial>`.

## Pendiente
- Pinza: ahora está fusionada en `eslabon4_pinza`; agregar 1–2 articulaciones de dedos si las usas.
- Cálculo de estabilidad/torques: ya existe en MATLAB (`3_integracion/robot_estabilidad.m`, `2_brazo/brazo_dinamica_*`); usarlo para validar contra Gazebo.
