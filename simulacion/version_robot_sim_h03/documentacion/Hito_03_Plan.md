# Hito 03 — Primer ciclo automático A → B en simulación

**Estado: plan aprobado y en ejecución.** La descripción del punto de partida es histórica; consultar los registros de cada paso para conocer el estado actual. Preparado el 28 de noviembre de 2026 a partir del plan general, los registros del Hito 02 y una inspección estática de los archivos de escena, control, panel y referencias MATLAB. Las tolerancias y decisiones señaladas como propuestas deben comprobarse con la escena y acordarse antes de declararlas definitivas.


> **Revisión del informe de avance, 29 de noviembre de 2026:** el informe histórico propone una misión A → B con cambio de rumbo y una aproximación vertical de 40 mm. Sus cotas y resultados corresponden a un brazo anterior de 250 mm y no se trasladan automáticamente. Royer confirmó que se mantiene el modelo actual de 437,6 mm. El escenario final, las distancias, las alturas y los criterios se definirán y validarán para el modelo actual; ver [análisis del informe](Analisis_informe_avance.md).
## 1. Objetivo y alcance

Conseguir una demostración reproducible en CoppeliaSim y ROS 2 en la que, desde el panel, el robot se prepare, viaje hasta A, tome un tubo, lo transporte hasta B y lo deposite. La misión informa su fase, puede detenerse y reiniciarse desde una escena inicial conocida, y deja registros suficientes para comprobar qué ocurrió.

El primer ciclo usa una escena y destinos conocidos, pose del simulador como realimentación de navegación y posiciones de parada nominales. No demuestra localización física, agarre real, navegación general ni atraque LiDAR. La integración con Raspberry Pi, ESP32, IMU, encoders y LiDAR físico queda fuera de este hito. El controlador de bajo nivel de simulación y sus parámetros siguen siendo provisionales.

## 2. Punto de partida comprobado en el código y documentos

- `hito_02/escena.lua` importa cuatro ruedas y cuatro articulaciones, crea dos bloques como estaciones y un obstáculo para una prueba de oclusión. Sus posiciones y dimensiones responden al banco anterior: deben revisarse para acceso, alcance y trayectorias de la nueva misión. El generador exige actualmente exactamente ocho articulaciones; si se añaden juntas de pinza hay que adaptar esa comprobación sin romper los bancos del Hito 02.
- `base/control.lua` regula las cuatro articulaciones hacia cero, pero solo ofrece mando y estado de cintura (`/ra_sim/q1_cmd` y `/ra_sim/q1_estado`). El adaptador publica `JointState` de ruedas y cintura; aún no suministra estado completo del brazo. El control ya limita velocidad, aplica parada por ausencia de comandos e interbloquea cintura y base; habrá que extender y verificar estas garantías para las cuatro juntas.
- El panel publica `/ra_sim/cmd_vel` incluso cuando está inactivo, enviando ceros. Una misión que publique en el mismo tópico competiría con él. El control actual tampoco identifica al propietario del mando. Resolver explícitamente la selección de modo y la fuente única antes de conectar movimiento automático.
- La pose y velocidad de `/ra_sim/odom` proceden de CoppeliaSim, no de encoders e IMU. En las corridas anteriores un giro de 0,7 rad/s produjo unos 0,39–0,42 rad/s. El recorrido debe cerrarse con pose medida y no confiar solo en tiempos o velocidad solicitada.
- El URDF elegido tiene dedos fijos. El TCP y su dirección se compararon con MATLAB en 15 poses; eso no valida colisiones ni una trayectoria completa. El eje longitudinal de herramienta es X en DH y Z en el TCP del URDF. Conversión URDF → MATLAB: `[q1, pi/2-q2, -q3, -q4]`; aplicar una sola vez.
- `robot_2_mision.m` ofrece la secuencia nominal y `brazo_secuencia.m` aproxima, desciende, acciona, asciende y vuelve a viaje. Son referencias matemáticas, no una misión ya integrada en ROS. Su antigua postura de viaje convertida rebasa el límite del codo. Las dimensiones, alturas y puntos de esos scripts no deben trasladarse a la escena sin verificar marcos, accesibilidad y geometría.
- Se conserva el banco y la demo del Hito 02 para regresión. No se cambiará el workspace de referencia `contexto_2` ni se usará como modelo activo del robot.

## 3. Resultado observable y condiciones iniciales

En una escena limpia, con el tubo en la gradilla A, el robot en una pose inicial registrada y sin otros publicadores de movimiento, el operador selecciona automático e inicia. El robot confirma preparación y postura de viaje; llega a A y se detiene; aproxima el brazo y toma el tubo; verifica la sujeción simulada; vuelve a la postura de viaje; llega a B y se detiene; coloca y libera el tubo; retira el brazo y termina. El panel muestra SIMULACIÓN, modo, fase, estado de tubo, comandos, mediciones y causa de detención o fallo.

La configuración del escenario debe incluir pose y dimensiones de estaciones y gradillas, posición y dimensiones del tubo, masa simulada si procede, poses de base A/B, marcos y límites, además de poses articulares y tolerancias. Sus valores concretos se fijarán en el paso 1 tras comprobar alcance y colisiones. Estación B tendrá una zona de depósito identificable, distinta del suelo y de la propia estación. El obstáculo anterior se mantendrá en el banco de pruebas de LiDAR; su presencia en la escena de misión se decidirá de acuerdo con el recorrido viable.

## 4. Arquitectura propuesta

1. **Escena y adaptador de simulación:** aplican consignas autorizadas y publican mediciones reales del simulador para base, cuatro juntas, pinza y estado del objeto. Mantener nombres y unidades explícitos; `JointState` para articulaciones, `Odometry` para pose/velocidad y `LaserScan` para escaneo. Documentar cualquier mensaje interno y su marca temporal.
2. **Arbitraje de mando:** un único nodo o componente decide qué fuente controla la base y el brazo. El panel solicita modo/manual/automático; no debe publicar ceros directamente que interfieran con la misión. El controlador aplica solo la salida autorizada. Una orden de parada tiene prioridad sobre ambas fuentes. Modo y pérdida de fuente se registran; no confiar solo en botones deshabilitados.
3. **Control de movimiento:** seguimiento a baja velocidad de puntos nominales de base con realimentación de pose; generación y seguimiento de referencias articulares limitadas; accionamiento y comprobación de la pinza. Empezar con controladores sencillos y medibles, conservando la separación entre referencia y medición.
4. **Coordinador de misión:** máquina de estados independiente del panel. Avanza solo por condiciones de medición y confirmaciones, no por esperas ciegas. Incluye plazos máximos, fallos y cancelación. Seleccionar una única fuente de reloj por propósito y documentar el comportamiento con pausa o tiempo simulado detenido.
5. **Panel y registro:** panel PyQt5 como interfaz ROS 2; rosbag y registro de eventos para reconstruir cada ensayo. El panel presenta las mediciones y el estado real comunicado por el coordinador, no infiere éxito por haber enviado un comando.

Los nombres definitivos de tópicos y servicios/acciones se elegirán al diseñar el contrato; se conservará el aislamiento `/ra_sim` y se preferirán mensajes estándar disponibles. Antes de elegir una interfaz para mandar trayectorias se comprobará lo soportado por simROS2 y el workspace. Los mensajes deben incluir identidad o modo de fuente cuando el diseño lo requiera, resultados aceptados/rechazados y datos de tiempo; no se inventará compatibilidad con el hardware.

## 5. Fases propuestas y criterios de aceptación

### Paso 1 — Escenario, marcos y factibilidad

- Inspeccionar la geometría real importada, colisiones, orientación del TCP, posiciones de estaciones y obstáculos. Definir gradillas, tubo y zona de entrega con medidas explícitamente simuladas.
- Elegir poses candidatas de base, agarre, aproximación, retirada y viaje. Comprobar cinemática directa e inversa y límites para cada muestra de los movimientos; verificar visualmente y por detección de colisiones la base, brazo, pinza, estaciones, tubo y suelo. Comprobar visibilidad del LiDAR en viaje.
- Analizar el desplazamiento entre paradas, espacio de giro y holguras. Ajustar el escenario nominal cuando sea necesario; registrar lo ajustado y sus motivos.
- **Aceptación:** tabla reproducible con marcos, unidades, puntos, poses y geometría; trayectos nominales de brazo y base sin colisiones detectadas en las condiciones ensayadas, y postura de viaje dentro de límites. No se asume factibilidad hasta obtener evidencia. Royer revisa visualmente la escena.

### Paso 2 — Cuatro articulaciones y postura de viaje

- Exponer consignas y mediciones individuales de las cuatro juntas; publicar nombres, posición y velocidad con marcas temporales de medición. Validar valores finitos, límites y orden, y definir qué pasa con un comando rechazado.
- Generar referencias suaves entre poses aprobadas, limitando velocidad y, cuando aplique, aceleración. Comparar cada posición medida con su referencia y exigir estabilidad durante varias muestras para declarar llegada; definir timeout y detener/retener ante fallo.
- Generalizar el interbloqueo: sin brazo activo para mover la base y sin base en movimiento para ejecutar brazo; durante trayecto la pose de viaje debe mantenerse dentro de tolerancia. Aplicar estas reglas también en el controlador, además del coordinador.
- **Aceptación:** prueba individual de cada junta en ambos sentidos y ejecución de una secuencia de poses con base detenida; curvas de referencia y medición, límites y comprobación de rechazo de órdenes incompatibles. Prueba visual con Royer.

### Paso 3 — Pinza, tubo y transferencia

- Comprobar qué representación de dedos y articulaciones es viable con el URDF y el importador. Implementar apertura/cierre visibles y su estado medido, con el tubo y zonas de toma/depósito.
- **Propuesta inicial:** para el primer ciclo usar una sujeción simulada por evento al cerrar y únicamente cuando tubo y pinza satisfagan condiciones explícitas de posición y orientación; mantener la relación con el efector durante el transporte y soltar solo ante una orden válida de apertura. La medición de éxito comprueba objeto y zona de entrega. Documentar que no valida fuerza de agarre ni contacto físico. Si se consigue un agarre dinámico robusto, evaluarlo por separado y registrar su modelo.
- Definir manejo de agarre fallido, objeto fuera de zona, caída, reapertura y reinicio. Nunca marcar agarre o entrega exitosos solo por enviar la orden; informar el resultado de la escena.
- **Aceptación:** pruebas de cierre con tubo correctamente situado y mal situado, traslado sostenido y liberación en zona B; verificar que no se pueda declarar entrega cuando el objeto está fuera. Registrar evidencias y revisión visual.

### Paso 4 — Desplazamiento nominal entre estaciones

- Implementar puntos de paso y seguimiento con pose y velocidades medidas del simulador, incluyendo normalización angular, límites, desaceleración y detección de llegada estable. Ajustar primero un trayecto sencillo; después ensayar el trayecto completo con tubo y postura de viaje.
- Definir tolerancias de posición y orientación a partir de la geometría y holgura del agarre. Propuesta inicial para pruebas: 20 mm y 5°; son objetivos provisionales, no criterios finales hasta validar que permiten tomar y colocar sin colisiones. Fijar plazos máximos y reportar errores alcanzados.
- Validar que el robot se detiene con telemetría ausente, atasco/timeout o consigna inválida. El escaneo se registra, pero este paso no promete evitación autónoma ni atraque LiDAR.
- **Aceptación:** desde la condición inicial y entre A/B, llegada a poses nominales dentro de tolerancia acordada durante varias muestras, sin choque observado; registro de pose, referencia, velocidad y error. Probar interrupción durante desplazamiento.

### Paso 5 — Modos y secuencia automática

- Establecer transiciones `INACTIVO → PREPARACIÓN → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO`, con subestados para aproximar, cerrar, comprobar, retirar, abrir y comprobar depósito. Desde cualquier fase activa, admitir `DETENIDO/FALLO` con motivo.
- **Permisos de transición:** datos recientes y simulación operativa; base detenida y estable antes de mover brazo; brazo en postura de viaje y objeto en estado esperado antes de trasladarse; confirmación del objeto antes de salir de A y de la entrega antes de finalizar. Rechazar modo manual durante automático y viceversa hasta una transición explícita en reposo.
- **Parar:** cancelar referencias en curso, mandar cero a ruedas, mantener las articulaciones en posición medida cuando sea posible y conservar el estado del objeto; bloquear el avance automático. Si la conexión se pierde, no asumir que la parada fue recibida: el timeout local de simulación debe llevar la base a cero y el estado debe mostrar fallo.
- **Pausa de simulación/reanudación:** no reanudar la misión por sí sola; rearmar con cero según la regla existente y requerir decisión explícita del operador. Mantener el objeto coherente y comprobar estado antes de continuar o reiniciar.
- **Reinicio:** especificar como operación de preparación de un nuevo ensayo desde escena inicial conocida. Restaurar robot, tubo y estados de forma controlada con simulación detenida o reiniciada; verificar físicamente en la escena virtual antes de habilitar inicio. No teletransportar durante un ciclo activo ni llamar reinicio a una simple continuación.
- **Aceptación:** probar transiciones nominales y fallos de base, brazo, agarre y telemetría; dos fuentes no pueden dominar simultáneamente; ni parada, recuperación de conexión ni reinicio producen movimiento espontáneo.

### Paso 6 — Panel y observabilidad

- Incorporar selección de modo, inicio, parada y reinicio; mostrar fase, subfase, conexión, estado de pinza/tubo y motivo de bloqueo. Manual y automático comparten el mismo arbitraje; no mantener el envío periódico de cero del panel hacia el canal final cuando gobierna automático.
- Registrar en rosbag, como mínimo, velocidades solicitadas y autorizadas, odometría, `/scan`, estados y referencias articulares, pinza/objeto, modo, fase, eventos y fallos. Guardar versión/configuración, condición inicial, fecha, resultado, CSV o análisis y video cuando esté disponible. Definir selección de tópicos, QoS, rutas y cómo detener y cerrar el registro correctamente.
- **Aceptación:** sesión con panel y registro desde arranque limpio; comprobar que el bag se puede reproducir o inspeccionar y contiene los datos necesarios. Royer revisa controles, estado y recorrido en pantalla.

### Paso 7 — Integración, repetibilidad y cierre

- Ejecutar un ciclo completo desde cero, documentar tiempos y resultados medidos, reiniciar la escena y repetir al menos una segunda vez desde la misma condición. Guardar las dos evidencias y describir diferencias.
- Comprobar parada durante viaje y durante manipulación, pérdida/reconexión de telemetría, agarre o entrega fallidos y recuperación desde escena conocida. Repetir las pruebas de regresión del Hito 02 afectadas por los cambios, especialmente mando sostenido, pérdida de foco, pausa/rearme y control de cintura.
- **Cierre:** dos ciclos nominales completos en la escena definida; tubo identificado primero en A y finalmente estable en la zona B; fases y resultado visibles; parada y reinicio comprobados; rosbag legible, configuración y procedimiento de arranque guardados; revisión visual de Royer y registro de limitaciones. La aceptación se refiere a este escenario, no a precisión general ni al robot real.

## 6. Orden y dependencias

1. Paso 1 determina si el escenario y las poses son viables; sin eso no fijar las trayectorias definitivas.
2. Paso 2 habilita y mide todo el brazo; paso 3 depende de geometría de pinza/tubo y estados confiables.
3. Paso 4 necesita postura de viaje y escenario viables. El arbitraje de mando debe estar diseñado y probado antes de compartir control manual y automático; puede desarrollarse junto a pasos 2–4.
4. Paso 5 integra los bloques validados; paso 6 expone su estado y registro. El cierre del paso 7 depende de todos los anteriores.
5. Tras cada bloque se conservarán cambios, comandos, criterios, resultados reales y pendientes en un registro del paso. Antes de implementar cada bloque, presentar su alcance y comprobaciones para revisión según los acuerdos del proyecto.

## 7. Decisiones y riesgos que requieren comprobación

- **Poses y geometría:** las estaciones actuales son bloques de ensayo; faltan dimensiones y posiciones factibles de gradillas/tubo, acceso de pinza y trayecto sin colisiones. No se prometen poses numéricas sin medición.
- **Simulación de agarre:** la propuesta es sujeción por evento condicionada y visible. Acordar su representación y criterios después de la inspección de escena; no confundirla con un agarre físico validado.
- **Interfaz articular:** confirmar capacidades de simROS2, frecuencias y contratos de mando y telemetría; definir cómo se informa aceptación y fallo.
- **Autoridad de mando:** panel y misión no pueden publicar directamente sin arbitraje. Definir la reacción si el coordinador, panel o simulador se cierran, o si los mensajes llegan retrasados.
- **Exactitud de base:** el deslizamiento ya observado obliga a ajustar el control y verificar tolerancias en el escenario completo. Evitar depender solo de tiempos.
- **Pausa y reloj:** ROS, CoppeliaSim y timeouts de reloj de sistema pueden progresar de manera distinta; ensayar pausas y reinicios para evitar transiciones o movimientos indeseados.
- **Valores de aceptación:** tolerancias, velocidades, tamaños de tubo, masa y número de muestras estables se fijarán y registrarán tras pruebas iniciales; 20 mm/5° solo son propuesta inicial.
- **Persistencia del objeto:** definir y comprobar su estado ante pérdida de comunicación, caída y restauración de escena. No dar por depositado si se desprendió fuera de B.

## 8. Entregables y qué queda para después

Entregables: escenario y configuración reproducibles; código de control y coordinación; panel extendido; contratos de mensajes; instrucciones de arranque y parada; poses y trayectorias verificadas; registros por paso; rosbag, análisis y evidencia de las dos corridas de cierre.

Después de este hito: estimación de odometría con encoders e IMU, detección y atraque con LiDAR, selección de posición mediante alcanzabilidad, comparación experimental y conexión UART con firmware y hardware reales. Las tolerancias físicas, cargas, mecanismos, parada de emergencia y seguridad del prototipo requieren validación propia con el equipo.
