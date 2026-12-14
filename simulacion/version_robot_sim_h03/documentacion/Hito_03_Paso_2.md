# Hito 03 · Paso 2 — Mando manual de las cuatro articulaciones

**Estado: realizado para el mando manual de las cuatro articulaciones.** El 29 de noviembre de 2026 Royer confirmó que probó esta parte y funcionó bien. Este paso se implementó separado del control de pinza: los dedos de `dibujo_brazo_2` se integraron y su apertura/cierre y sujeción simulada se añadieron después en el paso 3.

## Alcance implementado

- El controlador de CoppeliaSim recibe una referencia en radianes para cada articulación por `/ra_sim/q1_cmd` hasta `/ra_sim/q4_cmd`, de tipo `std_msgs/msg/String`, y publica `/ra_sim/q1_estado` hasta `/ra_sim/q4_estado`: `segundos,nanosegundos,posición,velocidad,objetivo_aceptado`. Mantiene los tópicos anteriores de cintura. El adaptador ROS publica `JointState` individual con nombre URDF y marcas de simulación para las cuatro juntas y las ruedas.
- Rechaza valores no numéricos, no finitos o fuera de ±1.5708 rad, mandos con la base activa o en movimiento y mandos durante rearme. La referencia de posición del simulador avanza hacia el objetivo a un máximo de 0.35 rad/s. Es una limitación de la referencia, no una garantía medida de velocidad real ni una configuración para el robot físico.
- El controlador bloquea referencias de base mientras cualquiera de las cuatro juntas esté alejada más de 0.03 rad de su objetivo o tenga velocidad mayor a 0.05 rad/s. En pausa mantiene la posición medida, detiene ruedas y al reanudar exige un cero nuevo para rearmar.
- El panel presenta por articulación posición medida, objetivo aceptado y una consigna manual entre ±1.57 rad. Permite solicitar una articulación a la vez y bloquea los controles mientras no se confirma la referencia o el brazo o la base estén en movimiento. El CSV agrega posición, velocidad y objetivo aceptado por junta.

## Pruebas realizadas

- Compilación sintáctica de `panel.py` y `nodo.py`: correcta.
- Prueba ligera de panel con datos simulados (`panel/probar_brazo.py`): comprobó rechazo en panel con base en movimiento, espera de aceptación antes de otra orden, bloqueo de avance con brazo no estabilizado y habilitación tras estabilizarlo. No ejecutó el controlador Lua ni CoppeliaSim.
- Prueba ya existente de teclado (`panel/probar_teclado.py`): pasó con Qt fuera de pantalla.
- El 29 de noviembre de 2026 Royer informó que probó el mando de las cuatro articulaciones y que funcionó bien, sin problemas. No detalló individualmente las mediciones ni los resultados de los interbloqueos. Quedan sin acreditar las pruebas con carga, la postura de viaje y las trayectorias completas.

## Procedimiento visual de referencia

1. Cerrar instancias anteriores de CoppeliaSim y panel. En terminal 1:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base
bash ejecutar.sh --visual
```

2. En terminal 2:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_02/base
bash panel/ejecutar.sh
```

3. Comprobar que el panel indique conexión y muestre las cuatro articulaciones. Con base detenida, mandar una junta por vez: cintura `+0.15`, hombro `+0.15`, codo `-0.15`, muñeca `+0.15` rad; en cada caso esperar a que la medida se aproxime a la aceptada y observar que se mueva la junta correspondiente. Antes de probar otra, regresar la junta anterior a `0.00` y esperar a que se estabilice. Si una junta no se mueve, tiene oscilaciones o hay contacto, parar y reportarlo sin continuar.
4. Durante un movimiento de brazo, comprobar que los botones de base no permitan avanzar; con la base avanzando mediante pulsación sostenida, comprobar que los botones de envío articular estén deshabilitados. Soltar el mando para detener el carro. No ejecutar esta verificación cerca de los bloques o en postura extendida.
5. Reportar si las medidas siguen sus objetivos y si hubo errores. El panel muestra la ruta del CSV temporal. Si algo falla, guardar también la ruta de registros que muestra la terminal del simulador.

## Límites y trabajo restante

Esta entrega no confirma explícitamente un rechazo mediante mensaje: el panel infiere aceptación a partir del objetivo publicado y avisa si no se confirma dentro de dos segundos. No hay timeout de llegada de articulación en el controlador, aceleración limitada ni criterio de estabilidad durante varias muestras; tampoco se han medido tiempos, sobreimpulso o fuerza. Estos requisitos más amplios permanecen pendientes para las trayectorias y la misión automática; no se infiere su verificación a partir de la prueba manual. La salida de `JointState` entrega cada junta por separado, no una muestra atómica de cuatro juntas. No hay control físico ni prevención de choques de brazo con la escena.
