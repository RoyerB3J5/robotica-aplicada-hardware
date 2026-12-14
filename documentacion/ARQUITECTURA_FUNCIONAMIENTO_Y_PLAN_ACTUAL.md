# Arquitectura y funcionamiento del manipulador móvil

**Proyecto:** Robótica Aplicada · manipulador móvil 4WD con brazo de 4 grados de libertad  
**Corte:** 13 de diciembre de 2026  
**Alcance:** síntesis de la simulación, los ensayos de banco y el plan de integración de hardware disponibles en el repositorio. Es una guía de funcionamiento, no una certificación del robot físico.

## 1. Objetivo y forma de leer este documento

El sistema busca que un robot móvil recoja un tubo de ensayo de una gradilla en la estación **A**, lo transporte y lo coloque en una gradilla de la estación **B**. Un operador supervisa la misión desde un panel, con opciones de control manual, diagnóstico y parada.

El proyecto tiene tres niveles de avance diferentes:

| Etiqueta | Significado |
|---|---|
| **Simulado** | Existe y se ha ensayado en CoppeliaSim y ROS 2, dentro de los límites del modelo y de las pruebas citadas. |
| **Banco físico** | Se ha probado con dispositivos reales, sin que eso implique que los actuadores del robot completo estén integrados. |
| **Previsto** | Es la arquitectura o el comportamiento objetivo; todavía requiere implementación, integración o validación. |

El [plan de integración de hardware](PLAN_INTEGRACION_HARDWARE.md) y el [contrato Raspberry–ESP32](CONTRATO_RASPBERRY_ESP32.md) son las referencias recientes para el sistema físico. La [entrega de simulación](ENTREGA_SIMULACION_ROS2.md) identifica el banco de simulación vigente. Si una entrada histórica contradice un ensayo posterior, debe leerse junto con la fecha y el alcance de ambos.

## 2. Panorama general

El robot previsto combina una base de cuatro ruedas, un brazo de cuatro articulaciones y una pinza. La base se mueve con **skid steering**: las ruedas de cada lado se coordinan para avanzar y se obtiene giro al aplicar velocidades diferentes a izquierda y derecha. El LiDAR observa el entorno en un plano horizontal; los encoders y la IMU se prevén para estimar el movimiento de la base. Los sensores articulares se emplearán para conocer la posición del brazo.

```mermaid
flowchart LR
    O[Operador y panel] --> M[Misión y modos ROS 2]
    L[LiDAR D500] --> P[Percepción de entorno y estación]
    P --> N[Navegación y atraque]
    M --> N
    M --> A[Planificación de brazo y pinza]
    E[Estimación de pose] --> N
    P -. observaciones válidas previstas .-> E
    N --> B[Órdenes de base]
    A --> C[Órdenes de brazo]
    B --> X[ESP32: lazos locales]
    C --> X
    X --> R[Ruedas, articulaciones y pinza]
    S[Encoders, IMU y sensores articulares] --> X
    X --> E
    X --> O
```

**Lectura del diagrama:** representa la arquitectura objetivo del hardware. Actualmente el D500, el enlace de banco y el panel de diagnóstico tienen pruebas físicas; la misión con actuadores, la estimación y los controles definitivos no están integrados en el robot físico. En simulación parte de estas funciones vive dentro de la planta Lua y no en nodos separados como en el diagrama.

## 3. Flujo completo de una misión

La siguiente secuencia describe el comportamiento nominal implementado en el coordinador de simulación y el objetivo funcional para la integración física:

1. **Preparación:** el operador selecciona automático e inicia la misión. El sistema comprueba el modo, la telemetría y que la base esté detenida; abre la pinza y lleva el brazo a una postura de transporte.
2. **Viaje a A:** la navegación sigue los objetivos del escenario. El LiDAR simulado supervisa obstáculos durante el avance; si detecta uno, el robot se detiene y trata de calcular un desvío. Si no encuentra una maniobra aceptable, queda bloqueado.
3. **Atraque en A:** al llegar aproximadamente por odometría, el robot se detiene, observa la referencia de la estación, estima su posición relativa y realiza correcciones. Si la referencia falta, no cumple el criterio lateral o no converge, la navegación falla en lugar de declarar llegada.
4. **Toma:** con la base detenida, el brazo se aproxima y desciende. La pinza cierra; una vez que el modelo indica que el tubo está sujeto, lo eleva y adopta la postura de viaje.
5. **Viaje y atraque en B:** se repite la navegación, incluida la corrección final frente a la estación de destino.
6. **Entrega:** el brazo baja el tubo, abre la pinza y se retira. El coordinador informa `FINALIZADO,entregado` y solicita la parada del modo.

Durante una fase activa el coordinador también vigila el modo, el tiempo disponible y la actualización de los estados. Una parada del operador o un fallo hace que solicite parar la navegación y el modo. En el banco físico todavía se deben implementar y verificar los equivalentes que correspondan a actuadores reales.

```mermaid
stateDiagram-v2
    [*] --> INACTIVO
    INACTIVO --> PREPARACION: AUTO e iniciar
    PREPARACION --> VIAJE_A: pinza abierta y brazo en transporte
    VIAJE_A --> TOMA: llegada y atraque en A
    TOMA --> VIAJE_B: tubo sujeto y elevado
    VIAJE_B --> ENTREGA: llegada y atraque en B
    ENTREGA --> FINALIZADO: tubo entregado y brazo retirado
    PREPARACION --> FALLO: fallo o telemetría ausente
    VIAJE_A --> FALLO: navegación o atraque fallido
    TOMA --> FALLO: agarre o secuencia fallida
    VIAJE_B --> FALLO: navegación o atraque fallido
    ENTREGA --> FALLO: entrega fallida
```

Los estados anteriores resumen el camino principal; la orden de parada puede intervenir en cualquier etapa. En la simulación, reiniciar la escena y el proceso del coordinador es necesario para restablecer una misión terminada o detenida; no debe interpretarse `REINICIO` como un rearme físico.

## 4. Arquitectura que ya existe en simulación

El banco principal de esta entrega usa **CoppeliaSim**, el plugin `simROS2`, **ROS 2 Humble**, nodos Python y un panel PyQt5. El lanzador de bordes arranca la escena y los componentes asociados, además de crear una carpeta de registros. La implementación relevante está en `version_robot_sim_h03/robot_sim`.

```mermaid
flowchart TB
    Panel[Panel PyQt: misión, manual, poses y diagnóstico] -->|modo y solicitudes| Mux[Mux ROS: selecciona manual o automático]
    Panel -->|iniciar o parar| Mis[Coordinador de misión]
    Mis -->|destino A/B| Planta[Planta y navegación Lua en CoppeliaSim]
    Mis -->|órdenes automáticas de brazo y pinza| Mux
    Planta -->|propuesta automática de velocidad| Mux
    Mux -->|velocidad y órdenes autorizadas| Planta
    Planta -->|odometría, escaneo y estados| Mis
    Planta -->|telemetría| Panel
    Planta -->|articulaciones| Adapt[Adaptador /joint_states]
    Planta -->|temas y eventos| Bag[rosbag y registros]
```

### Responsabilidades actuales

| Componente | Qué hace |
|---|---|
| Escena y planta Lua | Representan base, brazo, pinza, tubo, estaciones y entorno. Calculan movimiento, navegación, percepción simulada, secuencias y estados. |
| Coordinador de misión | Ordena preparación, viaje, toma y entrega; espera estados posteriores a las órdenes y detiene ante fallos o telemetría ausente. |
| Multiplexor o `mux` | Selecciona una fuente manual o automática, vigila señales y retransmite únicamente comandos autorizados. Arranca detenido. |
| Panel | Permite manejar modo y misión, control manual, poses y diagnóstico. `PARAR` permanece visible; recuperar una pose carga sus valores y no mueve el brazo por sí solo. |
| Adaptador articular | Convierte los estados de las articulaciones simuladas a `/joint_states`. |
| Registro | Guarda temas ROS, eventos, datos y archivos de la ejecución para revisar resultados. |

El modelo de esta misión es **cinemático**: representa trayectorias y estados, pero no demuestra el comportamiento dinámico del robot físico. La sujeción del tubo se representa mediante un evento; no valida fuerza de agarre, fricción ni apoyo real. La comprobación visual de una ejecución tampoco demuestra ausencia continua de colisiones.

### Temas ROS más útiles en este banco

| Tema | Función | Tipo o contenido |
|---|---|---|
| `/ra_sim/scan` | Escaneo del LiDAR simulado | `sensor_msgs/msg/LaserScan` |
| `/ra_sim/odom` | Odometría del modelo | `nav_msgs/msg/Odometry` |
| `/joint_states` | Posiciones de articulaciones del modelo | `sensor_msgs/msg/JointState` |
| `/ra_sim/manual/cmd_vel`, `/ra_sim/auto/cmd_vel` | Propuestas de velocidad de cada fuente | `geometry_msgs/msg/Twist` |
| `/ra_sim/autorizado/cmd_vel` | Velocidad que el mux autoriza a la planta | `geometry_msgs/msg/Twist` |
| `/ra_sim/modo_cmd`, `/ra_sim/modo_estado` | Solicitud y estado del modo | Texto |
| `/ra_sim/mision_cmd`, `/ra_sim/mision_estado` | Orden y fase de la misión | Texto |
| `/ra_sim/navegacion_cmd`, `/ra_sim/navegacion_estado` | Destino y estado de navegación | Texto |
| `/ra_sim/q1_estado` … `/ra_sim/q4_estado`, `/ra_sim/garra_estado` | Estado del brazo y de la pinza | Texto |

Estos nombres pertenecen al banco de simulación; no se debe asumir que las interfaces físicas ya son idénticas. La revisión de marcos detectó que nombrar `odom`, `base_link` y `ra_laser` no demuestra por sí solo que exista una cadena TF completa. También queda pendiente verificar la correspondencia de los ceros y nombres `robot_sim_q1`…`robot_sim_q4` con el URDF histórico. Ver [marcos y TCP](PASO_2_MARCOS_TCP_ALCANZABILIDAD_2026-12-11.md).

## 5. Navegación y control de la base en simulación

La planta mantiene una pose del modelo y una odometría estimada. La navegación usa la odometría para dirigirse hacia poses objetivo; las variables internas de pose «real» se refieren al mundo **simulado**, no a un sensor físico.

El controlador Lua sigue una secuencia sencilla:

1. Calcula la distancia y el ángulo hasta la pose objetivo.
2. **Gira** para encarar el objetivo.
3. **Avanza**, corrigiendo el rumbo y limitando las velocidades lineal y angular.
4. Ajusta la **orientación final** y declara lista esa etapa cuando se cumplen sus tolerancias.

El controlador produce una propuesta `v` y `ω`; la planta solo aplica el comando autorizado por el mux y por sus guardias. Hay interbloqueos que detienen la base durante operaciones del brazo o de la pinza. En ciertos movimientos de atraque se permite retroceder.

Mientras avanza, el modelo realiza barridos para buscar obstáculos en el camino. Ante uno, se detiene, reúne puntos, estima su extensión y busca puntos de paso para rodearlo; si el desvío no es viable o se supera el límite configurado, se bloquea. Es un comportamiento del escenario y algoritmo simulados: no constituye una garantía de evitación general ni una navegación física validada.

**Control previsto para hardware:** el último contrato propone seguimiento de trayectoria mediante **LQR** y estimación mediante **EKF** en la Raspberry, ambos con objetivo de 50 Hz. El LQR recibiría una trayectoria de referencia y la pose estimada, y produciría `v` y `ω`. El EKF combinaría encoders, IMU y, cuando se definan y validen, observaciones geométricas de LiDAR. El controlador actual de la misión Lua es el descrito arriba; no debe presentarse como un LQR ni como un EKF implementado.

## 6. LiDAR: principio, simulación y hardware

### 6.1 Qué información aporta

Un LiDAR 2D obtiene distancias en distintas direcciones de un mismo plano. En ROS 2, un `LaserScan` entrega un arreglo de rangos y la información angular necesaria para asociar cada distancia a un rayo. Una conversión conceptual es `x = r cos(ángulo)`, `y = r sin(ángulo)` respecto al sensor. Tras aplicar la posición y orientación de montaje del LiDAR, esos puntos pueden expresarse respecto a la base del robot.

Una nube de puntos de una pared puede servir para estimar distancia y orientación. Una cara con bordes visibles también puede aportar una referencia lateral, siempre que se identifique y valide la geometría. El LiDAR solo observa lo que corta su plano de escaneo; una superficie oculta o fuera de ese plano no aparece. No basta con medir una pared para conocer automáticamente toda la pose o identificar una estación.

### 6.2 LiDAR del banco de bordes simulado

La planta `carro_h03_ros_paso3_bordes.lua` calcula un escaneo geométrico del escenario. En esta variante se configuran **450 direcciones**, alcance máximo de **8 m** y ruido simulado de **0,005 m**. El montaje nominal del sensor en el modelo es `(0,0947; 0; 0,089) m` respecto al marco del carro. Esos valores describen el modelo, no una calibración del sensor instalado en el robot.

Para el atraque se emplean puntos de la región frontal, hasta aproximadamente ±70° del frente. Con el robot quieto, el candidato acumula **40 barridos**, espaciados 0,1 s de tiempo de simulación, en callbacks sucesivos. Por ello hay una pausa deliberada de unos cuatro segundos de simulación, más los tiempos de espera y maniobra. No equivale a una recomendación ya validada de 40 barridos para el D500 físico.

### 6.3 Cómo funciona el atraque simulado

La estación del escenario tiene una cara nominal de 200 mm. El proceso es:

1. Llegar a una pose aproximada por odometría y parar.
2. Recoger y agrupar las mediciones por dirección, promediar, ajustar la cara visible y estimar los bordes entre rayos.
3. Comprobar que el ancho estimado sea compatible con el rango **196–206 mm** configurado para esa cara. Si no lo es, bloquear la referencia lateral.
4. Con una referencia aceptada, calcular el error respecto a la posición de atraque deseada. Si está dentro de las tolerancias, declarar convergencia y, cuando está configurado, reanclar la odometría.
5. Si no ha convergido, ejecutar una maniobra de corrección y volver a medir; al superar el límite de intentos se bloquea.

Esta prueba de ancho ayuda a rechazar ciertos parciales, pero **no prueba que se vean ambos bordes verdaderos ni identifica inequívocamente la estación**. Una franja parcial sintética de 195 mm se aceptó en una prueba aislada, con error lateral simulado de 2,5 mm. La media cara y la ausencia de referencia se bloquearon en los ensayos documentados. Consultar [percepción y atraque](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md).

### 6.4 D500 real y lo que falta para usarlo en atraque

**Banco físico:** el LiDAR disponible es un D500 con sensor STL-19P. Su driver en la Raspberry ha publicado datos reales en `/scan`, y se grabaron tres vistas de una esquina: inicial, desplazada y parcial. En un análisis de las paredes por separado, un desplazamiento lateral estimado de **4,83 cm** se comparó con **5 cm** medidos; la vista parcial mantuvo la pared frontal mientras se perdía la lateral.

Se probó después el detector de tablero de simulación sobre esos bags, con una hipótesis de alineación y de desplazamiento del sensor de 94,7 mm. El detector esperaba una cara de 20 cm, mientras que las grabaciones correspondían a una esquina. Rechazó todas las ventanas: **1005 iniciales, 729 desplazadas y 449 parciales**, con velocidad de salida cero. Por tanto, este ensayo **no valida el atraque real** ni demuestra que el detector reconozca correctamente las vistas completas de esa esquina. Detalles y condiciones en [resultado del detector D500](../pruebas_hardware/estacion/RESULTADO_DETECTOR_D500.md).

Para la versión física se debe definir la geometría real de la referencia y su identidad, medir y calibrar la transformación del LiDAR respecto a `base_link`, y validar distancias, orientación, visibilidad lateral, oclusiones y pérdida del escaneo con datos representativos. Solo después corresponde integrar las observaciones válidas a la estimación o autorizar atraque con movimiento.

## 7. Arquitectura física propuesta

### 7.1 Distribución de responsabilidades

| Elemento | Responsabilidad objetivo | Estado y aclaración |
|---|---|---|
| Panel del operador | Mostrar estado, alarmas, datos reales, modos y acciones. | Hay un panel de diagnóstico físico separado; el automático y el movimiento están deshabilitados en ese banco. |
| Raspberry Pi con ROS 2 | Coordinar misión, planificar, estimar pose, procesar LiDAR y enviar referencias. | El driver D500, puente RA1 y panel de diagnóstico tienen pruebas de banco; la integración completa está pendiente. |
| ESP32-S3 | Leer sensores, ejecutar lazos locales, limitar y vigilar consignas y enviar telemetría. | Se verificó un firmware **de banco**, sin salida a actuadores. El firmware definitivo y sus interfaces deben acordarse e integrarse. |
| Encoders e IMU | Medir movimiento de ruedas y giro para el estimador. | No había disponibilidad de estos sensores para los ensayos del plan; faltan conexión, calibración y validación. |
| Actuadores de ruedas, brazo y garra | Ejecutar el movimiento solicitado. | Ensayos físicos individuales y del conjunto pendientes de disponibilidad y montaje. |

La Raspberry se comunica con el ESP32 mediante USB serie. El D500 se conecta a la Raspberry por su propio enlace y publica `/scan`. Se prevé que la Raspberry publique `/odom` a partir de telemetría válida y que el puente publique `/joint_states` cuando existan posiciones articulares calibradas. No deben publicarse valores inventados como si fueran mediciones.

### 7.2 Control de ruedas previsto

1. La trayectoria y el controlador de alto nivel entregan una velocidad lineal `v` y una velocidad angular `ω`.
2. El contrato actual sitúa en el **ESP32** la conversión cinemática a velocidades izquierda y derecha. Como aproximación diferencial ideal: `v_izq = v − ω·b/2` y `v_der = v + ω·b/2`; para velocidades angulares de rueda se divide por el radio efectivo. El deslizamiento del skid steering requiere calibración, por lo que esta ecuación es una base de cálculo y no una garantía de la trayectoria real.
3. Cada una de las cuatro ruedas conserva una referencia de velocidad y un **PI** local con encoder y PWM independiente. Según el esquemático, las dos ruedas de cada lado comparten el sentido de marcha; ese sentido se decide una vez por lado.
4. El ESP32 devuelve mediciones y estado. El control de velocidad de rueda debe permanecer activo también durante una corrección de atraque: el atraque cambia las referencias de movimiento, no sustituye el lazo local.

El orden propuesto es **DI, TI, DD, TD**: delantera izquierda, trasera izquierda, delantera derecha y trasera derecha. La vía física medida es **325 mm**. No debe sustituirse sin revisión por la vía de **195,6 mm** de la simulación de misión con bordes, los **165 mm** de un modelo provisional o los **359 mm** indicados en un CAD anterior. Radio efectivo, signos, encoder, factor de deslizamiento, ganancias y frecuencias locales siguen por verificar.

### 7.3 Control de brazo y garra previsto

La Raspberry calcularía la cinemática inversa y un perfil temporal quíntico para llevar el extremo del brazo —el **TCP**— a las poses de aproximación, agarre, transporte y entrega. La interfaz propuesta `CMD_ARM` lleva cuatro posiciones `q_ref`, cuatro velocidades `dq_ref`, referencia temporal y una orden discreta de garra. Las cuatro articulaciones se ordenan `q1` cintura, `q2` hombro, `q3` codo y `q4` muñeca.

El ESP32 leería potenciómetros, estimaría posición y velocidad y ejecutaría los controles locales. El diagrama de control plantea **PD más compensación gravitatoria**. Sin embargo, el modelo MATLAB expresa la compensación como par y los servos previstos reciben consignas de posición por PWM mediante PCA9685: aún hay que definir si esa compensación puede aplicarse como corrección de referencia, cómo calibrarla y cómo verificarla con los servos reales. No se debe afirmar que ya exista un control de par o PID articular físico validado.

En la simulación se han estudiado la cinemática y las poses, pero quedan por verificar de forma independiente los marcos, la conversión entre ceros del modelo y URDF, las colisiones completas, las calibraciones y la capacidad de sujeción real.

### 7.4 Convenciones, datos y contrato

La convención propuesta en `base_link` es `+X` hacia delante, `+Y` a la izquierda y `+Z` hacia arriba; el giro positivo alrededor de `+Z` sigue la regla de la mano derecha. Se usan metros, m/s, radianes, rad/s y voltios. Las mediciones deben llevar marca de adquisición y validez; un sensor ausente, sin calibrar o caducado se debe mostrar como tal.

| Mensaje propuesto | Dirección | Finalidad |
|---|---|---|
| `HELLO` / `READY` | Raspberry ↔ ESP32 | Identificar versión, sesión y funciones disponibles. |
| `FB_STATUS` | ESP32 → Raspberry | Estado, fallos, parada, habilitación y batería válida. |
| `FB_BASE` | ESP32 → Raspberry | Contadores y velocidades de cuatro ruedas e IMU, con marcas y validez. |
| `FB_ARM` | ESP32 → Raspberry | Lecturas ADC y posiciones articulares calibradas y válidas. |
| `CMD_BASE` | Raspberry → ESP32 | `v` y `ω`, sujetos a límites y vigencia. |
| `CMD_ARM` | Raspberry → ESP32 | Referencias temporizadas del brazo y orden de garra. |
| `ACK` | ESP32 → Raspberry | Aceptación o rechazo de una orden; la ejecución se verifica con telemetría. |

El contrato propone para el protocolo futuro tramas binarias con COBS y CRC, pero aún falta fijar tablas, tipos y detalles antes de implementarlo. **No confundirlo con RA1**, el protocolo provisional textual ya usado para el enlace de banco. Los 50 Hz de LQR/EKF son objetivos; la telemetría de diagnóstico propuesta a 20 Hz y el período de los lazos locales no prueban que el enlace ya cumpla esas cadencias.

## 8. Enlace Raspberry–ESP32 y panel físico: lo ensayado

Se construyó un puente ROS 2 y un firmware de banco con protocolo **RA1**. Se probó primero con un ESP32 emulado y después en Raspberry con un chip identificado como **ESP32-S3**. Se registraron identificación, confirmación de consigna, caducidad, desconexión y reconexión con nueva sesión, sin repetir automáticamente la consigna anterior. Royer informó que el D500 siguió publicando durante el ensayo; esa continuidad no se cuantificó en el registro de frecuencia.

RA1 emplea `HELLO/READY`, `PING/PONG` y `SET/ACK`, con sesión, secuencia y CRC. En este banco el latido nominal es de 250 ms, su plazo es de 1,5 s y la consigna de prueba caduca a los 1.000 ms. La consigna es un entero adimensional de prueba, no una orden de motor. El ACK indica aceptación en memoria, no movimiento ejecutado. La reconexión no rearma el movimiento. Ver [procedimiento del banco](../pruebas_hardware/esp32_banco/README.md) y [registro de la placa](../pruebas_hardware/esp32_banco/REGISTRO_PLACA_2026-12-12.md).

El [modo de diagnóstico físico](../pruebas_hardware/modo_hardware/README.md) arranca el driver del D500 y el puente RA1; su panel consume `/scan` y `/esp32_banco/estado`. El 13 de diciembre Royer reportó el escaneo en vivo, pérdida y recuperación del enlace del ESP32 y continuidad visual del LiDAR. Ruedas, odometría y articulaciones aparecen como **sin medición**; automático y movimiento permanecen deshabilitados. La caducidad al parar el arranque se ensayó en WSL y su observación en Raspberry sigue pendiente. Falta registrar modelo completo de placa y versión/opciones del entorno de flasheo.

## 9. Seguridad funcional y gestión de fallos

### En la simulación

- El mux inicia en `DETENIDO`, permite seleccionar `MANUAL` o `AUTO` bajo sus condiciones y vigila fuente, odometría y avance de simulación. Ante señales inválidas o caducadas, solicita parada y publica velocidad cero.
- El coordinador supervisa la actualización de estados y las transiciones; si pierde modo o telemetría, o excede un plazo, interrumpe la misión.
- El control de navegación bloquea si no obtiene una referencia de atraque aceptable o no converge. Hay interbloqueos entre desplazamiento y manipulación.
- Son mecanismos del software de simulación, no una parada de emergencia física certificada.

### Para el sistema físico

El contrato propone iniciar con actuación deshabilitada y mantenerla así tras reinicio, corte USB, caducidad o parada física. La reconexión restaura la comunicación, pero la actuación requerirá habilitación nueva y explícita, sensores y estados válidos, y parada física restablecida. Debe verificarse por separado el comportamiento de ruedas, brazo y garra ante cada fallo, incluidas las consecuencias de perder alimentación o comunicación. La parada física independiente, el cableado, los estados de los drivers y el comportamiento real aún deben comprobarse en el montaje.

## 10. Evidencia disponible y límites

| Tema | Resultado registrado | Alcance |
|---|---|---|
| Misión visual con bordes | Una corrida registró llegada convergida a A y B y `FINALIZADO,entregado`; Royer informó traslado correcto sin choques observados. | Observación nominal, con sujeción por evento; no prueba ausencia continua de contactos. |
| Comparación de misión | En una pareja nominal sin monitor, solo odometría falló en el agarre de A; odometría más atraque completó la entrega. En A los errores planares fueron 54,92 mm y 1,79 mm, respectivamente. | Una pareja y variantes experimentales; no demuestra repetibilidad ni equivale a la planta exacta del lanzador visual. |
| Monitoreo de colisiones y telemetría | Un ensayo instrumentado con odometría registró intersecciones de pares concretos; otros ensayos instrumentados se interrumpieron por telemetría. | No se ha demostrado la causa de las interrupciones ni se han cubierto todas las colisiones posibles. |
| D500 | `/scan` real, tres bolsas de esquina y análisis del desplazamiento lateral. | El detector de tablero rechazó también las dos vistas completas; falta un detector físico validado. |
| Enlace y panel físico | ESP32-S3 y D500 probados en banco; pérdida y recuperación del enlace observadas en el panel. | Sin motores, encoders, IMU ni servos integrados en esos ensayos; sin misión física. |

La [comparación completa](PASO_4_COMPARACION_MISION_2026-12-12.md), la [entrega de simulación](ENTREGA_SIMULACION_ROS2.md) y el [plan de hardware](PLAN_INTEGRACION_HARDWARE.md) conservan condiciones y registros.

## 11. Ruta de integración pendiente

1. **Percepción real:** definir la referencia física de estación, calibrar el montaje del D500 y validar la detección frontal y lateral con vistas completas, parciales, ocluidas y ausentes.
2. **Contrato y diagnóstico:** acordar con el responsable de firmware la versión definitiva de mensajes, codificación, validaciones, tasas, marcas temporales y caducidad. Medir latencia y pérdidas; no confundir el enlace RA1 de prueba con el firmware definitivo.
3. **Sensores:** identificar placa y cableado; comprobar encoders, IMU y ADC, sentidos, unidades, ceros, calibración y validez antes de usar los datos en control u odometría.
4. **Actuadores y parada:** revisar alimentación, estados de salida y parada física. Probar una rueda con la base asegurada y una articulación sin carga; seguir con pruebas individuales y control manual según disponibilidad.
5. **Base:** estimar pose con datos reales, caracterizar vía/radio/deslizamiento y cerrar los PI de rueda. Después integrar el seguimiento de trayectoria previsto y ensayar fallos y parada.
6. **Brazo y pinza:** validar correspondencia de marcos y cinemática, límites, sensores, trayectorias y controles con el hardware; resolver el tratamiento de la gravedad y comprobar agarre y liberación.
7. **Integración gradual:** validar atraque físico y manipulación con base detenida; solo después integrar el ciclo A→B y medir su repetibilidad y condiciones de fallo.
8. **Gemelo digital:** preparar la visualización y las transformaciones, pero afirmar seguimiento de base y brazo únicamente cuando existan odometría y posiciones articulares reales y válidas. Un LiDAR en vivo o un bag reproducido por sí solo no sincroniza el robot completo.

## 12. Archivos para consultar o ejecutar

| Recurso | Para qué sirve |
|---|---|
| [Entrega de simulación y ROS 2](ENTREGA_SIMULACION_ROS2.md) | Arranque, uso del panel, cierre y registros de la versión de bordes. |
| [Plan de integración de hardware](PLAN_INTEGRACION_HARDWARE.md) | Estado de los ensayos y próximos pasos. |
| [Contrato Raspberry–ESP32](CONTRATO_RASPBERRY_ESP32.md) | Responsabilidades, convenciones y mensajes propuestos. |
| [Planta de simulación con bordes](../version_robot_sim_h03/robot_sim/carro_h03_ros_paso3_bordes.lua) | Modelo, navegación, LiDAR virtual y atraque. |
| [Coordinador de misión](../version_robot_sim_h03/robot_sim/mision_robot_sim_h03.py) | Estados y transiciones de la misión simulada. |
| [Modo de diagnóstico físico](../pruebas_hardware/modo_hardware/README.md) | Procedimiento para ver el D500 y el enlace ESP32 en el panel. |
| [Resultado del detector con D500](../pruebas_hardware/estacion/RESULTADO_DETECTOR_D500.md) | Datos, hipótesis y límites de los ensayos con bags reales. |

Para iniciar el banco visual de simulación, desde Ubuntu/WSL y siguiendo los requisitos de la guía de entrega:

```bash
cd ~/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual_bordes.sh
```

Guardar la ruta `REGISTROS=...` que muestra el lanzador. La guía de entrega explica cómo seleccionar `AUTO`, iniciar la misión y cerrar la sesión. Este documento reúne evidencia existente; su preparación no ejecutó una misión ni añadió validación física.
