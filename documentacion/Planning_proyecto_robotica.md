# Plan de desarrollo e integración del manipulador móvil 4WD con brazo de 4 GDL

**Robótica Aplicada · Ingeniería Mecatrónica · Universidad Nacional de Trujillo**  
**Responsable del frente ROS 2, simulación e interfaz** · Royer (Boni)  
**Documento inicial** · 27 de noviembre de 2026

**Actualización del 4 de diciembre de 2026.** El [contraste con el avance del paper](Revision_paper_2026-12-04.md) recoge los parámetros nominales del diseño y las discrepancias con la versión integrada. El próximo trabajo es ELE‑08 en Raspberry Pi con el D500 y, después, evaluación de la detección de estación con escaneos reales grabados.

## 1. Objetivo y alcance

Desarrollar el software que permita a una base 4WD con brazo de cuatro articulaciones y pinza recoger un tubo de ensayo de una gradilla en la estación A, transportarlo y colocarlo en la estación B. La misión se operará desde una interfaz tipo *teach pendant* y registrará la respuesta del control, los eventos y el resultado de cada ciclo.

La **primera entrega funcional es la misión completa en simulación**, ejecutable desde la interfaz y con mediciones reproducibles. La integración física se prepara en paralelo y se valida por etapas a medida que estén disponibles el chasis, el brazo, los actuadores y el firmware. La demostración simulada tiene su propio procedimiento de arranque, escena y evidencia, de modo que pueda presentarse aunque la integración física siga en curso.

### Entregables

- Paquetes ROS 2 en el workspace de la raíz, con descripción del robot, lógica de misión, control de nivel superior y conexiones con simulación y hardware.
- Escena con base, brazo, pinza, tubo, estaciones A y B, y sensores virtuales. La base provisional se identifica como tal hasta incorporar las mallas y medidas del carro definitivo.
- Interfaz de operador para movimiento manual, poses, ciclo automático y diagnóstico.
- Puente serial Raspberry Pi–ESP32, configuración del LiDAR y procedimiento de calibración articular. Pruebas de banco y puesta en marcha física según disponibilidad.
- Instrucciones de arranque, parámetros utilizados, registros de pruebas, gráficas y video del ciclo. Resultados físicos y simulados identificados por modo.

## 2. Estado inicial y archivos de referencia

| Recurso | Uso en el proyecto |
|---|---|
| [Workspace ROS 2 de la raíz](../ros2_ws/) | Destino del código nuevo. Al preparar este documento solo existe la carpeta src. |
| [Descripción del brazo](../dibujo_brazo/brazo_4gdl.urdf) y [mallas](../dibujo_brazo/meshes/) | Fuente geométrica del brazo elegida por el equipo. Las 22 mallas referenciadas existen. El TCP ya está definido y los dedos de la pinza aparecen fijos en el modelo. |
| [Parámetros MATLAB](../contexto_2/0_comun/parametros_robot.m), [cinemática del brazo](../contexto_2/2_brazo/brazo_cin_directa.m) y [misión de referencia](../contexto_2/3_integracion/robot_2_mision.m) | Referencias para geometría, controles, perfiles de rueda, trayectorias articulares, secuencia nominal y comparación de resultados. La misión de MATLAB calcula una pose de parada nominal con rumbo y distancia elegidos. |
| [Planta MATLAB y Simscape](../dibujo_brazo/crear_planta_brazo.m) | Referencia para importar el URDF y contrastar el TCP y los términos dinámicos del brazo. |
| [Reparto v3.0](../contexto/Borrador_robotica.docx), [Excel del equipo](../contexto/Robotica_aplicada.xlsx), [artículo](../contexto/Robotica%20aplicada%20paper%20%28Robot%20-%20movil%29.docx) y [esquema](../contexto/esquema.jpg) | Alcance, responsables, cronograma de 14 días relativos, objetivos experimentales e interfaces propuestas. |
| [Plan de avance](../contexto_2/PLAN_AVANCE.md), [guía del equipo](../contexto_2/GUIA_EQUIPO.md), [montaje del brazo](../contexto_2/Propuesta_brazo/CAD%20FIles/Brazo_4GDL/LEEME_montaje.md) y [registro de pruebas](../contexto_2/pruebas/registro_pruebas.csv) | Criterios de banco, dimensiones de montaje, calibración y control de evidencias. El CSV local contiene el encabezado. |
| Raspberry Pi y LiDAR disponibles | Primeras pruebas de ROS 2 y adquisición de escaneos reales. El esquema especifica Raspberry Pi 4B y LiDAR D500. Confirmar en banco el equipo y su conexión. |
| ESP32-S3, IMU y base definitiva | Confirmar disponibilidad de la placa y la IMU para la prueba de banco. Las mallas del carro quedan pendientes de entrega. |

Por acuerdo del proyecto, las referencias de software de contexto_2 se consultan junto con sus documentos. La descripción que se integrará proviene de dibujo_brazo y el workspace activo es el de la raíz. El informe de avance en PDF y el datasheet del multiplexor están representados localmente por punteros de Git LFS. Su contenido queda pendiente de lectura cuando se disponga de los PDF completos.

## 3. Arquitectura de control e interfaces

| Componente | Responsabilidad |
|---|---|
| Interfaz de operador | Solicita movimientos manuales, poses y acciones sobre la misión. Muestra estado, mediciones, alarmas y modo activo. |
| ROS 2 en la Raspberry Pi o PC de simulación | Gestiona modos manual y automático, planificación y seguimiento de la trayectoria, odometría, atraque, envío de referencias al brazo y registro. |
| ESP32-S3 en el prototipo | Ejecuta el lazo de velocidad de ruedas, el control de posición del brazo, el accionamiento de la pinza y la vigilancia de consignas caducadas. Lee encoders, potenciómetros e IMU según el esquema. |
| Adaptador de simulación | Aplica las referencias a la planta simulada y devuelve velocidades de rueda, ángulos articulares y datos virtuales. La misma lógica de misión y la misma interfaz operan en ambos modos. |

### 3.1 Base móvil y atraque

1. **Recorrido.** ROS 2 estima la pose con encoders y giroscopio (eje de giro del vehículo). El seguidor compara la pose estimada con la trayectoria y produce velocidad de avance y de giro. El primer caso será un recorrido conocido con rectas y giros. El parámetro de deslizamiento del modelo se calibra después con datos del piso real.
2. **Control de ruedas.** El ESP32 obtiene las referencias de velocidad para ambos lados. El esquema prevé cuatro motores DC con encoders. Cuatro PID independientes requieren cuatro canales de mando independientes. Si las ruedas de cada lado comparten mando, se implementa un lazo por lado y se acuerda cómo usar las lecturas disponibles.
3. **Adquisición de estación.** En una zona próxima al destino, la base reduce la velocidad. El atraque toma el mando cuando se reconoce de forma consistente el borde y la referencia lateral de la estación.
4. **Atraque.** El LiDAR aporta el error de pose respecto a la mesa para el lazo exterior. El borde frontal da distancia y orientación. La esquina o un borde lateral aporta la posición a lo largo de la mesa. El carro corrige mediante avances y giros. Los PID de rueda siguen usando encoders y la odometría sigue registrándose. Si la referencia se pierde, se detiene y vuelve a adquirirla antes de continuar.
5. **Permiso de manipulación.** La base debe estar detenida y dentro de tolerancia durante varias lecturas antes de habilitar el agarre. La base vuelve a moverse una vez que el brazo retorna a la postura de viaje aceptada.

Secuencia de misión propuesta: viaje a A → adquisición y atraque → toma → postura de viaje → viaje a B → adquisición y atraque → entrega → fin. En el primer ciclo nominal simulado se puede usar una pose de parada fija. El atraque y la selección de la pose por alcanzabilidad se incorporan y prueban después.

### 3.2 Brazo, referencias y calibración

- La convención común de ROS 2, el simulador y el puente es la del **URDF**, en radianes. La interfaz puede mostrar grados.
- Para los modelos actuales, en orden cintura, hombro, codo y muñeca, la conversión de MATLAB al URDF en grados es **[q1, 90° − q2, −q3, −q4]**. En radianes se usa π/2 para el desfase. La conversión se aplica una sola vez al importar referencias de MATLAB y se verifica comparando el TCP en posiciones vertical, horizontal y de trabajo.
- El cero de ROS 2 para el hombro corresponde al brazo vertical. El instructivo propone centrar el servo en su posición de 90° en esa postura. Registrar el cero, el sentido y la relación lectura–ángulo de cada potenciómetro. El potenciómetro de la cintura se mueve mediante engranajes en sentido inverso según el instructivo. La pinza se manda aparte.
- La postura plegada original de MATLAB se convierte a **[0°, −20°, +135°, −25°]** y rebasa el límite de codo de ±90° del URDF. Definir otra postura de viaje y verificar viabilidad, colisiones y visibilidad del LiDAR. El límite físico del hombro sigue por confirmar, pues el Excel y el URDF indican rangos distintos.
- El TCP vertical del modelo entregado está a **437,6 mm** de la base del brazo. La diferencia con los 436 mm aproximados del reparto y el Excel queda registrada para alinear documentación, cálculo y simulación.

### 3.3 Datos e integración

El contrato ROS 2 contempla como mínimo consigna de velocidad de base, referencias articulares y de pinza, estados articulares, odometría, escaneo, modo, fase de misión y diagnóstico. Usar mensajes estándar para los datos que ya tienen un equivalente, como /cmd_vel, /joint_states, /odom y /scan. Al integrar el carro, definir un marco de chasis, uno de montaje del brazo, uno del LiDAR y el TCP. El base_link del URDF aislado representa hoy la base del brazo.

Con el responsable del firmware se acuerdan formato y versión de trama, unidades, orden de campos, frecuencia, secuencia, verificación de integridad y timeout. Revisar por separado el mando de la base, el mando de brazo y pinza, y la telemetría. Seleccionar una sola fuente activa de consignas por sesión y verificar la reacción ante enlace perdido, datos caducados o cambio de modo. En el prototipo, la parada de emergencia física es independiente de la orden de parada de la interfaz.

## 4. Simulación y gemelo digital

**CoppeliaSim Edu 4.7 y ROS 2 Humble son el entorno validado para continuar la simulación.** El enlace mediante simROS2 pasó la prueba del brazo y el escaneo virtual en dos arranques independientes. Gazebo Sim queda como alternativa si más adelante se necesita otro simulador. [Registro del paso 4](Hito_01_Paso_4.md)

La simulación tendrá control. ROS 2 calcula referencias y coordina la misión. El equivalente simulado del ESP32 regula las ruedas y articulaciones sobre el modelo. Para la primera integración se admiten los controladores del simulador. Para demostrar el lazo se registra referencia, lectura y error en dinámica. Si se replica el algoritmo del ESP32, se documentan tiempo de muestreo, ganancias, saturaciones y diferencias con el modelo. Cualquier agarre por evento de sujeción se documenta como simplificación de simulación.

Para vincular el gemelo al robot físico, usar sus mediciones para reproducir el movimiento y comparar la respuesta con la planta simulada. La sincronización y el contraste se validan después de disponer de telemetría real. [Interfaz ROS 2 de CoppeliaSim](https://manual.coppeliarobotics.com/en/ros2Interface.htm) · [API remota](https://manual.coppeliarobotics.com/en/remoteApiOverview.htm) · [Integración ROS 2 de Gazebo](https://gazebosim.org/docs/all/ros2_integration/) · [gz_ros2_control](https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html)

## 5. Interfaz tipo teach pendant

Se propone una interfaz web local accesible desde PC o tablet. La comunicación con ROS 2 se hace a través de un nodo de operación que valida las solicitudes y devuelve estado.

| Vista | Funciones mínimas |
|---|---|
| Manual | Indicador visible de simulación o físico. Movimiento de base a baja velocidad, ajuste articular por pasos, pinza y postura de viaje. En físico, habilitación manual mientras se mantiene pulsado el mando. |
| Poses | Guardar, nombrar y recuperar poses. Mostrar consigna, posición medida y límites por articulación. |
| Misión | Iniciar, detener y reiniciar. Mostrar recorrido, búsqueda, atraque, listo para agarre, toma, entrega y motivo de bloqueo o fallo. |
| Diagnóstico | Estado de LiDAR, datos articulares y serial. Mostrar curvas de referencia, medición y error, además del estado de registro. |

## 6. Cronograma y condiciones de cierre

Los días son relativos al inicio del desarrollo. Se superponen cuando las tareas tienen entradas independientes.

| Ventana | Trabajo | Condición de cierre |
|---|---|---|
| **Días 1–2** | Preparar el paquete de descripción y el contrato ROS 2–ESP32. Comparar el TCP y verificar el enlace con el simulador. Encender la Raspberry, comprobar ROS 2 y probar el D500. Si están disponibles ESP32 e IMU, medir el sesgo en reposo y comprobar el eje y el signo al girarla a mano. | Brazo visible y articulado, prueba de enlace repetible y primer escaneo real guardado. Registrar las pruebas de banco disponibles. |
| **Días 2–4** | Escena con base provisional, estaciones, rueda y articulación controladas. Primera interfaz manual. En banco, llevar datos de IMU del ESP32 hasta ROS 2 y verificar unidades, frecuencia y continuidad. Desarrollar el puente UART contra un emulador mientras llega el firmware. | La interfaz manda consignas y recibe estados en simulación. La lectura de IMU se verifica de extremo a extremo cuando esté disponible. |
| **Días 4–7** | Generar referencias de base y brazo, elegir postura plegada, ensamblar la FSM, operar la pinza y completar toma y entrega con parada nominal. | Ciclo A → B ejecutable desde la interfaz, reiniciable y registrado con rosbag. |
| **Días 7–10** | Integrar odometría, referencia geométrica de estación, atraque y alcanzabilidad cuando estén disponibles. Pasar del emulador al firmware y probar una rueda y una articulación con el equipo. | Datos comparables con y sin atraque. Fallos de percepción y comunicación visibles y recuperables. |
| **Días 11–14** | Incorporar el carro definitivo cuando llegue, repetir pruebas, integrar hardware según disponibilidad y reservar tiempo para corregir regresiones y preparar evidencia. | Arranque desde cero, misión de demostración repetible, escena versionada, gráficos y video. Si el hardware está listo, incluir la comparación física. |

**Coordinación.** Royer lidera ROS 2, simulación, interfaz y puente del lado de la Raspberry. Mauri lidera firmware y los lazos del ESP32. Renzo R. aporta geometría del carro y trabaja en odometría, alcanzabilidad y atraque. César aporta los modelos matemáticos y las referencias de MATLAB. Gustavo entrega geometría del brazo y apoya su validación mecánica. Renzo C. coordina metrología, seguimiento de ensayos y documentación con el equipo.

## 7. Pruebas y evidencia

| Prueba | Qué se registra |
|---|---|
| Brazo y referencias | Comparación del TCP en MATLAB y URDF, respuesta por articulación, límites y postura plegada. |
| LiDAR de banco | Escaneos de pared a 0,5 m y 1 m, frecuencia y error respecto a distancia medida. El plan de avance propone ±10 mm para ELE-08. |
| Detección de estación en banco | Escaneos de tablero y esquina desde poses conocidas, con casos de visibilidad parcial. Medir distancia normal, orientación y desplazamiento lateral. Una recta frontal sin extremos identificables no basta para medir ese desplazamiento. |
| IMU y odometría | Sesgo en reposo, eje y signo del giro, frecuencia de telemetría. Con el sensor montado, comparar giros y recorridos conocidos usando encoders y usando encoders más IMU. |
| Control de ruedas y brazo | Referencia, medición y error en escalones acotados y trayectorias. Reportar error estacionario, sobreimpulso y tiempo de establecimiento cuando correspondan. |
| Atraque y misión A/B | Comparar la configuración de referencia y la configuración con alcanzabilidad y atraque según protocolo del equipo. Para aislar el efecto del LiDAR, probar también recorridos equivalentes con y sin corrección final. Medir error de llegada, éxito de agarre, error de colocación y tiempo de ciclo. Usar pose independiente como referencia en simulación y medición externa en físico. |
| Fallos y repetibilidad | Pose fuera de rango, escaneo ausente, pérdida de enlace, parada y reinicio. Verificar estados y permisos de movimiento. Repetir la demo desde una escena limpia. |

Guardar por ensayo modo, versiones, configuración, condiciones iniciales, resultado y evidencia. Registrar como mínimo consignas, /odom, /scan, /joint_states y estado de misión cuando estén disponibles. Usar el CSV de pruebas del equipo para resultados y referencias a la evidencia.

## 8. Decisiones pendientes y supuestos de partida

| Tema | Supuesto inicial o decisión pendiente |
|---|---|
| Simulador y entorno | CoppeliaSim Edu 4.7, ROS 2 Humble y simROS2 verificados en Ubuntu 22.04 en WSL. Queda por confirmar el entorno de la Raspberry Pi para el banco físico. |
| Carro y potencia | Usar una base nominal en simulación hasta recibir la definitiva. Confirmar dimensiones, vía, radio efectivo, masas, posición de sensores y número de canales de motor. |
| Calibración y transporte | Usar límites del URDF en la simulación inicial. Medir límites físicos y acordar la postura de viaje definitiva con el equipo mecánico. |
| Enlace y firmware | Cerrar contrato UART, frecuencia, timeout y disponibilidad de hardware con Mauri. Confirmar la conexión y el bus de la IMU. |
| Validación | Acordar con Renzo R. y Renzo C. el estimador básico, la zona de entrada a atraque, los umbrales, el protocolo A/B y la cantidad de ensayos. |
| Entrega física | Integrar por etapas de acuerdo con la disponibilidad y los resultados de banco. La entrega simulada completa, con interfaz y evidencia, tiene su propio criterio de aceptación. |

