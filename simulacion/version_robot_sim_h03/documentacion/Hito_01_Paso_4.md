# Hito 01 · Paso 4 completado

Se validó el enlace entre CoppeliaSim Edu 4.7 y ROS 2 Humble mediante simROS2. CoppeliaSim importó el brazo de cuatro articulaciones, recibió una consigna de 0,4 rad para la cintura y devolvió su posición junto con un mensaje LaserScan de cinco rayos. Dos arranques independientes devolvieron RESULTADO OK.

Royer confirmó visualmente el giro de la cintura al enviar consignas desde una segunda terminal y recibió cinco distancias cercanas a 1 m. La pared está a 1 m y los rayos oblicuos recorren una distancia ligeramente mayor. El banco usa posiciones articulares directas con la dinámica desactivada.

La siguiente entrega en simulación incorpora la base provisional y las estaciones A y B. En paralelo queda la primera lectura del LiDAR D500 (STL-19P) en la Raspberry Pi y la prueba de IMU cuando esté disponible la conexión al ESP32.

[Instrucciones y resultados del banco](../ros2_ws/src/brazo_4gdl_coppelia/README.md)
