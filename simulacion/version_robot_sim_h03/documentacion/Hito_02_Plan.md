# Hito 02 · Base móvil y mando manual en simulación

**Aprobado** · Ventana de referencia de los días 2–4 del [plan general](Planning_proyecto_robotica.md). Los [pasos 1 y 2](Hito_02_Pasos_1_y_2.md), el [paso 3](Hito_02_Paso_3.md) y el [paso 4](Hito_02_Paso_4.md) cuentan con registros. El usuario confirmó visualmente el movimiento de la base y el funcionamiento general del panel el 28 de noviembre de 2026. Las limitaciones y verificaciones pendientes se detallan en cada registro.

## Objetivo y punto de partida

Arrancar una escena de CoppeliaSim con la base 4WD provisional, el brazo y las estaciones A y B. Desde ROS 2, manejar la base y una articulación, recibir las mediciones virtuales y verlas en un primer panel manual. El hito anterior ya verificó la importación del brazo, la ida y vuelta de una consigna de cintura y la publicación de un LaserScan virtual. [Registro del paso 4](Hito_01_Paso_4.md)

Usaremos CoppeliaSim Edu 4.7 y ROS 2 Humble en WSL. Conservaremos el [banco del brazo](../ros2_ws/src/brazo_4gdl_coppelia/README.md) como prueba reproducible de referencia. La escena nueva habilitará la física para estudiar respuesta de ruedas, articulaciones y contacto con el suelo.

## Orden de trabajo propuesto

| Paso | Qué se hará | Evidencia de aceptación |
|---|---|---|
| 1. Escena y geometría | Montar el [brazo validado](../dibujo_brazo/brazo_4gdl.urdf) sobre un chasis sencillo con cuatro ruedas. Añadir suelo, estaciones A y B y un LiDAR virtual montado en la base. Configurar marcos de chasis, brazo, TCP y sensor, y revisar los ejes de las ruedas. | La escena arranca desde cero con el conjunto visible y estable. El TCP conserva su relación con el montaje del brazo y el escaneo corresponde a la geometría delante del sensor. |
| 2. Control de una rueda y una articulación | En ensayos separados, cerrar un lazo de velocidad sobre una rueda y un lazo de posición sobre una articulación. Aplicar referencias acotadas con física activa y registrar referencia, medición y error. | Una rueda y una articulación responden a consignas positivas y negativas. Las curvas muestran el transitorio y permiten comprobar el error de seguimiento y el efecto de la saturación. Para esta prueba se usarán ganancias iniciales de simulación. |
| 3. Movimiento de la base y estados ROS 2 | Convertir velocidad lineal y angular en referencias de rueda por lado. Aplicarlas en la planta simulada y publicar estados medidos desde CoppeliaSim. Integrar escaneo y una parada al enviar cero o al caducar el mando. | Una secuencia de recta, giro y parada produce el sentido de movimiento esperado. Se observa la velocidad medida y se comprueba que el vehículo se detiene al soltar el mando o al dejar de recibirlo. |
| 4. Panel manual y demostración | Preparar una primera vista con indicador de simulación, avance, retroceso, giro, mando de una articulación y parada. Mostrar consigna, valores medidos y estado de conexión. Ejecutar la demo desde un arranque limpio y guardar las curvas. | Desde el panel se puede mover y parar el robot virtual, cambiar la posición de una articulación con la base detenida y verificar ambos movimientos en CoppeliaSim. El arranque y la grabación pueden repetirse. |

## Propuestas técnicas para validar

- **Modelo provisional del carro.** Tomar del [modelo MATLAB](../contexto_2/0_comun/parametros_robot.m) el largo de 0,20 m, ancho de 0,14 m, altura de montaje de 0,12 m, vía de 0,165 m, distancia entre ejes de 0,14 m y radio de rueda de 0,03 m. Son dimensiones nominales para armar la escena. El ancho de chasis difiere del consignado en el Excel del proyecto. Dejar las dimensiones en una configuración y ajustarlas al recibir el carro definitivo. Las ubicaciones de sensores y estaciones y los parámetros de contacto se revisarán con las medidas reales.
- **Control y mediciones.** ROS 2 entrega consignas de base y brazo. El lazo de bajo nivel de simulación lee la velocidad de la rueda y la posición articular del motor virtual. Registrar mediciones del simulador para distinguir el seguimiento real del valor ordenado. El número de canales físicos sigue sujeto al cableado del carro.
- **Interfaz ROS 2.** Proponer /cmd_vel para velocidad lineal y angular, /joint_states para estados de articulaciones y /scan para el escaneo. Verificar qué mensajes admite la instalación de simROS2. Si falta JointState, usar un adaptador ROS que traduzca las mediciones del simulador al mensaje estándar. Separar los tópicos de prueba de los de una futura sesión física.
- **Modo manual.** Limitar las referencias a valores bajos y configurar una caducidad local en la simulación. Comprobar la parada y mantener el brazo en una postura fija de ensayo cuando se mueve la base. La postura definitiva de transporte se validará con interferencias y límites del montaje.
- **Panel.** La primera versión puede ser una página local operada desde la PC. Mantener visible el simulador para que el operador vea el movimiento durante la prueba. Las poses guardadas, la pinza operativa, la misión automática, la detección de estación y el atraque quedan en las etapas que les asigna el plan general.

## Banco físico en paralelo

| Tarea | Resultado esperado |
|---|---|
| Raspberry Pi y D500 STL‑19P | Verificar la conexión y el driver que corresponda al modelo. Obtener el primer /scan físico, medir su frecuencia y guardar muestras ante una pared a distancia conocida. |
| ESP32 e IMU | Cuando estén disponibles, verificar eje y signo del giroscopio, sesgo en reposo y recepción de su lectura en ROS 2 con unidades acordadas. |
| Puente UART | Acordar con Mauri el formato de trama, unidades y caducidad. Si el contrato está disponible antes del firmware definitivo, comprobar el intercambio contra un emulador. |

## Criterio de cierre

Una demo reproducible en la que el carro simulado avance, gire y se detenga, el brazo responda al mando de una articulación y el panel muestre mediciones. Guardar las curvas de seguimiento de rueda y articulación y un ejemplo de escaneo. El ensayo físico se registra por separado conforme estén disponibles los componentes.
