# Variante experimental de robot_sim para H03

## Endurecimiento de `/joint_states`

El adaptador exige que las cuatro muestras tengan la misma marca, una marca posterior a la última publicada y un reloj de simulación recibido en los últimos 0,6 s monotónicos. Compara la marca exclusivamente con el reloj ROS de sistema: admite como máximo 0,5 s de antigüedad y 0,1 s de adelanto. El reloj monotónico se usa para caducidad y para detectar una discontinuidad del reloj ROS superior a 0,25 s; no se compara directamente con la época ROS. Estos límites son provisionales, elegidos para la comunicación local de este banco; un salto puede producir descarte conservador de muestras.

Al detectar reinicio de `/ra_sim/sim_time` o salto de reloj, se descartan fragmentos pendientes y se establece una barrera; no se vuelven a emitir marcas anteriores o iguales a la última emitida. Tras un salto del reloj ROS hacia atrás, la publicación permanece detenida hasta que las marcas superen la barrera previa. La fuente no transmite un identificador de época ni de publicador; por ello la detección de reinicio depende de recibir `/ra_sim/sim_time` y no garantiza distinguir reinicios todavía no observados o publicadores ajenos. Los nombres `robot_sim_q1` … `robot_sim_q4` y sus ángulos son propios de este modelo; no se han transformado ni asociado con las juntas del URDF anterior.

El lanzador visual vigila que el proceso del adaptador siga vivo: si termina, informa error y cierra el banco; cerrar el panel mantiene el cierre normal. Una prueba corta con procesos hijos verificó ambos casos. Esto **no detecta un adaptador vivo pero bloqueado o sin mensajes**; para evaluar continuidad hay que observar `/joint_states` y la recepción de muestras. No es un mecanismo de seguridad de hardware.

Pruebas: `probar_adaptador_joint_states.py` pasó con muestra completa y controles negativos de datos antiguos que llegan juntos, repetición fuera de caché, reinicio de simulación, marcas mezcladas, reloj hacia delante/atrás y falta de reloj de simulación reciente. `probar_supervision_joint_states.sh` verificó la salida del adaptador y cierre del panel. La prueba ROS aislada `ensayos_experimentales/ros_20261201_184350_Lkpyrb` pasó comparación por sello y valores con q1 en movimiento; su bag es legible e incluye 19 mensajes `/joint_states`. No se ha repetido una misión completa ni probado la observabilidad de un proceso bloqueado.


## Estado articular ROS añadido

Se añadió `adaptador_joint_states.py` al arranque visual: agrupa exclusivamente las cuatro muestras `/ra_sim/q1_estado` … `/ra_sim/q4_estado` con sello ROS idéntico, y publica `/joint_states` (`sensor_msgs/msg/JointState`). Los nombres son `robot_sim_q1` … `robot_sim_q4`, propios de este modelo y sin equivalencia afirmada con el URDF anterior. Las posiciones son radianes en la convención de las cuatro juntas de robot_sim; las velocidades son rad/s calculados por la planta a partir del cambio de posición y paso de simulación. El esfuerzo se deja vacío. La marca del mensaje se conserva de la muestra original y proviene del reloj ROS de pared, que puede presentar saltos; no es `/clock`. Los consumidores deben asociar valores por nombre. El nodo usa QoS de rclpy profundidad 10; la compatibilidad se observó en la prueba local, no en todos los clientes.

El adaptador publica solamente muestras completas de los cuatro canales, descarta valores inválidos, duplicados ambiguos o pendientes vencidos tras 0,5 s de reloj monotónico, y limita el número de muestras pendientes. La fuente sigue siendo el modelo cinemático, no un encoder ni una medición física. La comprobación de sellos no autentica publicadores ajenos; el ensayo debe mantenerse aislado. El registro visual incluye ahora `/joint_states` y los hashes del adaptador; los bags anteriores no lo contienen.

Prueba aislada real ROS/Coppelia `ensayos_experimentales/ros_20261201_183529_NpDiWd`: comparación por sello de los cuatro campos de posición/velocidad frente a los canales originales, con q1 en movimiento y esfuerzo vacío, **pasó**. El rosbag cerró y es legible; se deserializaron 24 mensajes JointState con cuatro nombres, posiciones y velocidades y sin esfuerzos. Una prueba unitaria separada rechazó marcas mezcladas, muestras incompletas/vencidas, duplicados y valores no finitos. Antes, `ros_20261201_183306_23f8aI` falló al intentar usar JointState directamente desde simROS2; el plugin instalado no lo incluía y esa llamada incompatible se retiró. La planta, guardia, coordinador, escena y panel de la prueba visual anterior conservan los hashes registrados: no se alteró su lógica de misión. La composición de ejecución sí cambió al añadir el adaptador; no se ha repetido un ciclo completo con él ni cerrado H03.


## Actualización: prueba visual informada y registro del 1 de diciembre

Royer informó que su última prueba completó el recorrido sin choques observados. Se identificó como candidato el registro más reciente `robot_sim/ensayos_experimentales/visual_20261201_162719_Zm7Cj6`, pero Royer no indicó el identificador de carpeta: la correspondencia con su observación **no está confirmada**. Conservar ambas evidencias por separado.

En ese registro, el bag es legible (`ros2 bag info`, 37.462 mensajes) y contiene la secuencia `PREPARACION → VIAJE_A → TOMA → VIAJE_B → ENTREGA → FINALIZADO,entregado,ninguna`. Después constan una parada y solicitud de reinicio, que informa que deben reiniciarse escena y coordinador; no queda demostrado un nuevo ciclo tras restaurar la escena. En la liberación, el centro registrado del tubo era `(0,800217927, 0,764934289, 0,070000212)` m; respecto al centro nominal `(0,800, 0,765, 0,070)` m, error horizontal ≈0,228 mm, altura ≈+0,0002 mm y coseno de verticalidad 1,0. La sujeción y depósito son cinemáticos por evento; el bag no demuestra contacto, fuerza, estabilidad física ni ausencia de colisiones.

Los siete hashes guardados al inicio para planta, guardia, reloj monotónico, escena, coordinador, mux y envoltorio de panel coinciden con sus archivos actuales. No se guardaron hashes de las mallas ni del archivo principal del panel; la comprobación no acredita una identidad integral de todos los recursos. No se identificó video en la carpeta examinada.

El bag incluye con mensajes odometría, escaneo, cuatro estados articulares y sus consignas automáticas/autorizadas, pinza/tubo, modos, fases, navegación, reloj y guardia. No incluye `/joint_states`; las cuatro juntas están registradas en canales String separados, lo que no cumple literalmente ese punto del contrato propuesto. Los canales manuales de articulaciones y pinza tienen cero mensajes: este ciclo automático no prueba esos mandos. Los sellos ROS usan reloj de pared y el registro aún presenta saltos de hasta ≈2,3 s; el tiempo de simulación se registra aparte. La duración del bag (134,48 s en ese reloj) no debe interpretarse como tiempo monotónico de ejecución. La causa de los saltos UTC no se identificó; una corrida completa no prueba repetibilidad ni elimina ese límite.

**Evaluación:** Hito 03 permanece abierto. Para la variante actual faltan como mínimo un segundo ciclo nominal desde escena restaurada y con registro; pruebas de parada durante viaje y manipulación, pérdida/reconexión y pausa sin reanudación, fallos de toma/entrega y restauración desde escena conocida; regresión de mandos manuales/foco y comprobación de los interbloqueos en esta versión. También faltan una comprobación de colisiones según el plan, evidencia reproducible de los recursos, cobertura o decisión explícita sobre `JointState`, y cotejar la observación visual con el ensayo concreto. Las pruebas históricas de otra versión no sustituyen estas verificaciones.


Estado al 1 de diciembre de 2026: **prototipo no aceptado**. La variante autonoma `carro_h03_experimental.lua` es una copia separada del script original. Conserva el escenario, modelo cinematico, obstaculo y calculos de navegacion/docking de la referencia. Sigue siendo autonomo y mueve la planta directamente: no recibe consigna autorizada del mux, no atiende parada del panel ni publica estados ROS; no usar como mision H03. La copia no contiene una escena `.ttt` propia de robot_sim; el banco aislado crea la escena mediante un add-on. No hay validacion visual de esta variante.

Cambios de esta variante: IK sin solucion devuelve `nil`; fallo de planificacion o tramo cartesiano bloquea la mision; docking sin cara o sin convergencia bloquea, sin declarar exito; el agarre comprueba separacion horizontal provisional de 2 mm; la colocacion comprueba separacion horizontal de 2 mm, altura de 3 mm y verticalidad de 3 grados, sin corregir artificialmente pose del tubo. Estos umbrales no han sido calibrados; las comprobaciones son geometricas, no prueban contacto ni colisiones. El transporte sigue siendo cinematico, no un agarre fisico. El bloqueo no equivale a parada integrada ni reemplaza vigilancias H03.

Las rutas de mallas y salida se suministran por `RA_ROBOT_SIM_ASSETS` y `RA_ROBOT_SIM_SALIDA`, con `/` final, y deben apuntar a directorios distintos. No se utiliza el `install` copiado. La salida debe ser una carpeta nueva y vacia; el script rechaza los cuatro CSV si ya existen. Concurrencia y enlaces simbolicos no estan controlados: no compartir la carpeta con otros procesos.

## Comprobacion realizada

En Ubuntu, con Python 3 y biblioteca `liblua5.1.so.0`, se ejecuto:

```bash
cd /home/royerbj/proyecto_ra/version_robot_sim_h03/robot_sim
RA_ROBOT_SIM_ASSETS=/tmp/ RA_ROBOT_SIM_SALIDA=/tmp/ python3 probar_h03_sin_simulador.py
```

Resultado real: `OK: Lua 5.1, IK inalcanzable y vigilancia local`. La prueba compila el script, comprueba un caso de IK y la guardia local; no inicia `sysCall_init`, no escribe CSV ni comprueba manipulacion, docking o CoppeliaSim.

## Ensayo autonomo aislado en CoppeliaSim

`bash ensayar_h03_experimental.sh` crea una carpeta unica, verifica que no haya otra instancia, inserta el script con `escena_h03_experimental.lua` mediante `-a`, usa pantalla virtual y limita el proceso a 60 s. Se probo con CoppeliaSim 4.7.0 rev4 el 1 de diciembre de 2026. Los datos estan en `ensayos_experimentales/ensayo_20261201_152224_ID2vNa/` y los hashes de los dos scripts se guardaron antes de ejecutar.

Los CSV registran agarre A de 0,73 mm, colocacion B de 1,54 mm y docking A/B con dos/tres correcciones. En la ultima fila registrada el indice de mision era 3 y el tubo estaba suelto. El proceso tuvo codigo 124 por el limite externo despues de escribir los resumenes; el log quedo incompleto por buffering. No quedaron procesos CoppeliaSim o Xvfb. Esto es una unica ejecucion autonoma cinematica, sin inspeccion visual, comprobacion de colisiones ni prueba de ROS; no prueba agarre fisico ni cierra H03.

## Preparacion para una futura prueba visual aislada

Solo como banco autonomo, no H03: crear una escena vacia nueva y un dummy `Control` con child script no enhebrado; conservar el original sin modificar. Abrir CoppeliaSim desde terminal con `RA_ROBOT_SIM_ASSETS` apuntando a esta carpeta y `RA_ROBOT_SIM_SALIDA` a una carpeta vacia recien creada dentro de la copia. Pegar en ese child script un `dofile` con la ruta absoluta **de esta copia** a `carro_h03_experimental.lua`, guardar la escena nueva en la copia y ejecutar. No reutilizar `cargar_mision_obstaculo.lua`: apunta a `C:/robot_sim/`. El arranque mediante add-on se verifico en el ensayo anterior; la preparacion manual y la vista visual no se han verificado.

Pendiente antes de cualquier aceptacion: adaptar fases a ROS con una sola autoridad, pasar consignas por mux, detener y vigilar base y brazo ante perdida de datos/paro, conectar panel y registro, verificar criterios de agarre/entrega y obstaculo, evitar sobrescritura de evidencias y comprobar visualmente holguras. El modelo de navegacion es cinematico y el LiDAR no vigila hacia atras. Persisten ademas las limitaciones de la referencia sobre multiples obstaculos y de los umbrales sin validar.


## Preparacion de la integracion ROS

`vigilancia_planta_h03.lua` es una guardia local independiente y aun no conectada: recibe solo una velocidad supuestamente autorizada y un reloj monotono de pared aportado por el llamador. Arranca desarmada; exige cero fresco para rearmarse; ante parada, dato no finito, retroceso de reloj o ausencia de mensajes durante 0,5 s (configurable) devuelve cero y se desarma. Se verifican esos casos sin CoppeliaSim con `probar_h03_sin_simulador.py`. No protege por si sola brazo o pinza, ni valida el origen de la consigna; el mux sigue siendo la unica autoridad de seleccion y la planta debe suscribirse exclusivamente a sus canales autorizados.

Para completar esta integracion falta, como minimo:

1. Extraer el controlador de ruta/evasion/docking de `sysCall_actuation`: como navegador debe producir `/ra_sim/auto/cmd_vel` y estados en `/ra_sim/navegacion_estado` cuando el coordinador envia A, B o PARAR por `/ra_sim/navegacion_cmd`; no debe mover `real`, `odo` ni objetos de la escena. Mantener deteccion de obstaculo, fallo de docking y parada ante fallo.
2. Implementar la planta cinematica sobre el robot de referencia: recibir `/ra_sim/autorizado/cmd_vel`, `q1_cmd` a `q4_cmd`, `garra_cmd`, `toma_cmd`, `tubo_movimiento_cmd` y `parada`; vigilar frescura con reloj de pared, enclavar parada, impedir movimiento simultaneo incompatible y publicar `/ra_sim/odom`, `/ra_sim/scan`, `/ra_sim/sim_time`, cuatro `q*_estado`, `garra_estado`, `toma_estado`, `tubo_movimiento_estado` y `tubo_pose`. Las formas de estos estados deben respetar los contratos existentes de `hito_05/mision.py`, mux y panel. Los datos y consignas angulares del panel se expresan en radianes: verificar las convenciones y limites especificos de este brazo antes de conectar.
3. Sustituir las fases Lua que hacen avance autonomo y manipulacion por acciones iniciadas y confirmadas por el coordinador ROS; adaptar `TRAVEL` y la geometria de estaciones del coordinador al modelo real de robot_sim. El cierre de pinza debe comprobar alineacion, altura y verticalidad; una comprobacion geometrica no demuestra contacto. Entrega sin teleportacion y sin exito por agotamiento de iteraciones.
4. Adaptar lanzadores para rutas propias, entorno ROS sin el `install` copiado, aislamiento de procesos y una carpeta nueva para cada registro. Reutilizar panel y rosbag solo despues de verificar tipos, formatos y vigilancia. Probar cada modo, cuatro juntas, pinza, parada durante cada fase, timeout, perdida de telemetria, bloqueo, reinicio y recorrido completo; Royer debe inspeccionar visualmente.


## Integracion ROS y prueba visual propuesta

Estado: **prototipo integrado, no aceptado**. `carro_h03_ros_mision.lua` conserva robot, escenario, LiDAR simulado, obstaculo, calculos de navegacion y docking, y trayectorias del brazo de la referencia. El navegador publica su propuesta en `/ra_sim/auto/cmd_vel`, el mux existente selecciona la fuente, y la planta recibe canales `/ra_sim/autorizado/...`. `mision_robot_sim_h03.py` adapta el coordinador a la postura de viaje y a la retirada del brazo de este modelo. La toma y la colocacion verifican alineacion geometrica, y no hay recolocacion artificial del tubo; sigue siendo un acople cinematico, no un contacto fisico. Se anade bloqueo de avance con tubo sujeto si no esta en viaje o no esta vertical, y se comprueba tambien la altura y verticalidad al agarrar; estos ultimos cambios aun requieren prueba de carga y toma.

Ensayos reales, con pantalla virtual y carpetas nuevas:

- `ros_20261201_153451_xd3ajN`: el navegador paso por el mux y llego a A con docking convergido.
- `ros_20261201_153745_T5Yogx`: el coordinador adaptado termino `FINALIZADO,entregado`, con solicitud de inicio sintetica. Esta ejecucion precede los ultimos bloqueos de viaje cargado y de altura/verticalidad de agarre.
- `ros_20261201_153916_4pnqpH`: ciclo solicitado desde el panel real con rosbag; llego a toma y viaje B, luego termino `FALLO,bloqueado,navegacion_modo_ausente`. El bag es legible. Se observaron pausas simultaneas de aproximadamente 2,41 s en modo, navegacion y reloj de simulacion y 2,47 s en estado de mision; la causa primera no se conoce. No se modificaron los plazos de vigilancia. `diagnosticar_bag_modo.py` reproduce la inspeccion de intervalos.
- `ros_20261201_154126_QutgRY`: prueba corta con variante actual y panel real fuera de pantalla: MANUAL, cuatro juntas, apertura y cierre sin carga, avance y PARAR. La ultima linea dice `toma no implementada` por texto heredado del verificador: en esta prueba **no se ejercito la toma**.
- `ros_20261201_153207_7oDXyO`: prueba anterior, en banco parcial, de parada al perder la fuente. No sustituye un ensayo de perdida durante la mision integrada.

No se han probado en la version integrada final las paradas durante viaje y manipulacion, pausa/reanudacion, rechazos forzados de agarre y entrega ni un segundo ciclo completo exitoso. No se garantizan holguras ni deteccion continua de colisiones. El LiDAR no protege el retroceso. Los estados de rueda son valores cinematicos calculados y no encoders fisicos. En esta ejecucion se usan mensajes ROS, un modelo de agarre cinematico y vigilancia experimental; no es una funcion de seguridad fisica. El script visual siguiente se ha comprobado con `bash -n` pero **no se ha ejecutado con una pantalla real**.

### Inicio para Royer en Ubuntu/WSL

Cierra antes cualquier CoppeliaSim y otros nodos ROS del banco. Desde una terminal Ubuntu con WSLg y ROS 2 Humble instalados:

```bash
cd /home/royerbj/proyecto_ra/version_robot_sim_h03/robot_sim
bash iniciar_mision_visual.sh
```

El lanzador usa dominio ROS 143 por defecto, ROS del sistema y una carpeta nueva bajo `ensayos_experimentales/visual_*`; muestra `REGISTROS=...`. Arranca escena, mux, coordinador, panel y rosbag. Espera a que el panel muestre datos recientes. Comprueba primero que el obstaculo, las dos estaciones, el robot y el tubo aparezcan correctamente y que el tubo parta en A. Para la mision solicita **AUTO**, espera que el estado indique AUTO y pulsa **Iniciar mision**. Observa la evitacion, el docking, el cierre sobre el tubo, elevacion, orientacion del tubo y entrega en B; si ves contacto, movimiento inesperado o un fallo, pulsa **PARAR** y anota la fase. El resultado `FINALIZADO` no valida por si solo esas observaciones.

Para probar manualmente solicita **PARAR**, espera el reposo y selecciona **MANUAL**; prueba base, cuatro juntas por separado y apertura/cierre de pinza sin carga. Si quieres iniciar un ciclo despues de mover algo o tras un fallo/parada, cierra el panel para terminar el lanzador y vuelve a ejecutar el comando: se necesita una escena y un coordinador nuevos. No se ha demostrado la recuperacion en caliente. Cerrar el panel o pulsar Ctrl-C en la terminal termina los procesos; para una parada operativa pulsa primero **PARAR** en el panel. Espera el mensaje de ruta de registros para que el rosbag termine de escribir.

La carpeta contiene `panel.csv`, logs, hashes y `bag/`. Para comprobar que el bag cerro y ver sus topicos, reemplaza la ruta por la mostrada:

```bash
source /opt/ros/humble/setup.bash
ros2 bag info /ruta/mostrada/visual_.../bag
```

Comprueba que los topicos necesarios tengan mensajes; una ausencia o cero mensajes no es evidencia. Conserva la ruta y, si puedes, un video y el momento/fase de cualquier fallo. No ejecutes `cargar_mision_obstaculo.lua` ni el `install` copiado, que conservan rutas de la referencia original.


## Diagnostico de prueba visual del 1 de diciembre

El usuario informo que no observo contactos en el recorrido `visual_20261201_154649_LRvLxL`. El ciclo fallo en entrega y los archivos del ensayo se conservan sin modificar. `analizar_colocacion.py` leyo el rosbag: en la orden de abrir, centro del tubo = `(0.796790166, 0.764903104, 0.069999999)` m, centro objetivo B = `(0.800, 0.765, 0.070)` m. Error horizontal **3,2113 mm** (limite 2 mm), error de altura aproximadamente **0 mm** (limite 3 mm) e inclinacion **0 grados** (limite 3 grados). Se detuvo por el error horizontal; la observacion visual no mide por si sola ese error.

El CSV en t=339,900 s registra centro real de base `(0.79828, 0.60969)` m y odometria `(0.80062, 0.61001)` m. `calcular_pose_tcp.py`, con la FK del modelo y las juntas del CSV redondeadas a 0,001 grados, reconstruye el TCP en aproximadamente `(0.797695490, 0.764682416, 0.100001363)` m. Frente al tubo queda un desplazamiento de aproximadamente `(-0,905, +0,221)` mm en XY: el punto de entrega anterior apuntaba el TCP al centro del agujero sin compensar el offset conservado al agarrar. Aun eliminando idealmente ese termino, la diferencia reconstruida entre TCP y destino es aproximadamente **2,33 mm**, por lo que la correccion aislada no garantiza el limite de 2 mm. La diferencia entre base real y estimada es coherente con un componente residual de odometria/docking; estos datos no identifican su causa exacta ni autorizan a usar la pose real como sensor.

Se modifico la planificacion de entrega para convertir el centro deseado del tubo en objetivo del TCP usando el offset ya medido al agarrar y la orientacion prevista por FK, con tres iteraciones de IK; via y aproximacion se ajustan al mismo objetivo. No se teletransporta el tubo ni se cambiaron los limites. El estado de error de pinza y el log ahora incluyen error horizontal, altura e inclinacion. Las pruebas cortas Lua 5.1 comprueban conversion con rotacion, una trayectoria de entrega sintetica usando FK/IK, rechazo del caso registrado y rechazos por altura e inclinacion; pasaron. No se ejecuto otro ciclo Coppelia ni prueba visual tras la correccion. Quedan pendientes verificar el comportamiento con la escena completa, estudiar el error residual de estimacion y confirmar la tolerancia de entrega con el equipo; no considerar corregida o aceptada la mision completa hasta entonces.

Para repetir el analisis del bag:

```bash
source /opt/ros/humble/setup.bash
cd /home/royerbj/proyecto_ra/version_robot_sim_h03/robot_sim
python3 analizar_colocacion.py ensayos_experimentales/visual_20261201_154649_LRvLxL/bag/bag_0.db3
```


Posteriormente se intento una sola mision aislada con la variante corregida: `ensayos_experimentales/ros_20261201_155525_2OZP8v/`. El coordinador termino `FALLO,bloqueado,navegacion_modo_ausente` durante `VIAJE_A`, antes de alcanzar A; por ello el ensayo no llego a probar la colocacion corregida. No se capturo rosbag en esta corrida; se conservan `prueba.log`, `resultado_mision.csv`, logs y hashes. No se modificaron tolerancias ni se hizo una segunda corrida.


## Pinza y parada durante VIAJE_B · prueba visual 15:59

El usuario mostro visualmente el tubo en el borde de los dedos, aunque el calculo previo informaba 0,2 mm respecto al TCP. En `visual_20261201_155935_BhjLyG` el bag muestra durante VIAJE_B una propuesta y una consigna autorizada constantes de aproximadamente `v=0,002811 m/s`, mientras el tubo y la base permanecieron quietos. Previamente hubo un corte simultaneo de aproximadamente 2,4 s de modo, navegacion y reloj de simulacion. La guardia local se desarma ante perdida y exige cero fresco; el navegador anterior seguia proponiendo una velocidad distinta de cero, situacion compatible con quedar desarmado indefinidamente sin informar fallo. La version anterior no registraba el estado interno de guardia, por lo que ese mecanismo es una inferencia consistente con las senales, no una medicion directa de su estado. Finalmente el coordinador informo `navegacion_modo_ausente`.

Se midieron los STL de los dedos en la seccion horizontal `z=102,1 mm`, aplicando el giro sobre los pivotes de la escena: con la configuracion anterior, ambos dedos cubrian sobre su eje comun una banda entre aproximadamente −14,5 y −4,5 mm respecto del TCP, que por tanto quedaba fuera de esa zona. Ademas, a 6,5 grados el espacio interior calculado era 9,781 mm frente al tubo de 13 mm. Se traslado el TCP 9,5 mm a lo largo del eje de pivotes, se ajusto la apertura geometrica a 9,25 grados y se recalculo la postura de transporte. En esa seccion la brecha calculada es 13,051 mm y el TCP queda centrado. Esta comprobacion es de una seccion, no un analisis de colision 3D ni una validacion de agarre por contacto; el tubo sigue unido cinematicamente.

La navegacion ahora rechaza iniciar con guardia desarmada y, si pierde la guardia durante un trayecto activo, informa `guardia_sin_rearme`, deja de proponer velocidad y requiere una nueva mision explicita; no se cambiaron plazos ni se solicita rearmado automatico. El nuevo topico `/ra_sim/planta_guardia_estado` queda incluido en el registro para diagnosticos posteriores.

Pruebas locales sin Coppelia: `probar_geometria_pinza.py` comprobo centrado y brecha en los STL, con control negativo de geometria anterior; `probar_h03_sin_simulador.py carro_h03_ros_mision.lua` comprobo la guardia y que no reanuda al recuperarse, y muestreo cada 50 ms las trayectorias nominales de aproximacion/elevacion en A y bajada/retirada en B con FK/IK y TCP corregido. Pasaron. No comprueban colisiones, oclusiones, ni trayectorias para todas las poses o perturbaciones.

El primer intento integrado `ros_20261201_160926_B5kM14` no inicio porque el probador pidio AUTO antes de llegar telemetria; se corrigio el probador para esperar odometria y reloj. En una unica repeticion `ros_20261201_161016_cmpTWt` se informaron toma y elevacion, y el CSV registra unos 0,383 m de desplazamiento durante VIAJE_B con `con_tubo=1`. El ciclo termino con `FALLO,bloqueado,navegacion_modo_ausente` antes de la entrega; no se observó el fallo nuevo de guardia. No se registro bag en esas dos corridas. No se ha inspeccionado visualmente la pinza corregida ni demostrado la causa primera de las pausas de ROS. Se requiere revisar visualmente el contacto y la trayectoria y estudiar la ausencia del modo antes de aceptar el ciclo completo.

El `versiones.sha256` guardado durante `ros_20261201_161016_cmpTWt` identifica la planta (`bd225feb638e8d482c6f3d29db4ed8f412d38ac782ab8a0a42873b99740aa9b6`), guardia, escena y mux, pero el lanzador entonces omitio el coordinador y el probador de mision. Sus hashes calculados **despues** del ensayo (no registrados en el momento) son respectivamente `8ec0836361523f2a1194843a692dfd88597550bb83d62ace07f683c4d46f69ff` y `5fe441ebe94c13fd6c7c227d969939c4fd1c7b5b6334e39b3abed698e0ea34e1`. El lanzador de futuros ensayos ya incluye ambos en el hash inicial.


## Diagnostico adicional: cortes aparentes de reloj

En `visual_20261201_155935_BhjLyG` los mayores huecos de `/sim_time`, modo, mision, odometria, comandos y el CSV de tubo ocurren a la vez. En el primero, el bag/tiempo ROS salta aproximadamente 2,439 s mientras el tiempo de simulacion avanza 0,100 s; ocurren mas discontinuidades de 1,6–2,2 s aproximadamente cada 34 s. En el entorno de la primera, el CSV del panel, basado en `time.monotonic()`, mantuvo conexion y un intervalo maximo entre filas de 0,154 s. Correlacionando una pose de tubo en ambos registros, la diferencia entre la marca ROS y el reloj monotónico del panel aumenta aproximadamente 2,3 s. Otro bag (`ros_20261201_153916_4pnqpH`) presenta un salto ROS de 2,407 s frente a 0,150 s de simulacion. Esto apunta fuertemente a una discontinuidad del reloj de pared, no a una interrupcion real de esa duracion en el panel; los datos no prueban que todos los procesos o DDS siguieran ejecutando cada callback ni identifican el origen del salto. `timedatectl` informo NTP activo y sistema sincronizado; no se hallaron en el diario consultado entradas que permitan atribuirlo a un servicio concreto.

El codigo de planta utilizaba `sim.getSystemTime()` para plazos; la documentacion local solo lo define como hora de sistema, sin garantia monotónica. Se reemplazo para watchdog, vigencia de modo y cadencia de publicacion por `reloj_monotono_h03.lua`, que lee el tiempo transcurrido de `/proc/uptime` en Linux/WSL. En esta instalacion se comparo con `CLOCK_BOOTTIME`: diferencia observada 0,002 s. Si no puede leerse, falla cerrado; no se usa la hora de pared como respaldo. Las marcas de mensajes ROS siguen usando `simROS2.getTime()`. Los umbrales de 0,5 y 0,6 s, la parada ante perdida real y la exigencia de rearme explicito no cambiaron. Los lanzadores definen y registran el hash del nuevo modulo.

Prueba corta Lua 5.1: lectura real, entrada invalida y fallo de apertura; salto de hora simulado en los callbacks de velocidad y modo con tiempo monotónico continuo; timeout real simulado, parada y no reanudacion; ademas de las pruebas anteriores de IK y trayectoria. Paso. La correccion se ha comprobado **solo mediante pruebas unitarias, no en una mision integrada ni visual**. La fuente `/proc/uptime` hace esta variante especifica de Linux/WSL. Las marcas ROS y el rosbag aun reflejan los saltos de la hora del sistema; no se ha corregido su origen. Los scripts `analizar_cortes.py`, `diagnosticar_reloj.py` y `analizar_reloj_panel.py` permiten repetir el analisis.
