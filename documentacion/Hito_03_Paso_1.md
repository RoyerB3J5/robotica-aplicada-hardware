# Actualización — postura de viaje con tubo vertical

Royer observó que la postura anterior volteaba el tubo. Se sustituyó por una elevación de 20 mm respecto a la toma sin cambiar la orientación vertical descendente del eje de herramienta. La postura de viaje es igual a la antigua aproximación, `[0, 35.435898, 70.361774, 74.202327]` grados URDF. El brazo no está plegado: es una primera postura candidata, acorde a la indicación de solo elevar el tubo.

En `visualizar.sh viaje`, el tubo se ubica como marcador geométrico con su parte superior (tapa azul) hacia arriba. Los dedos están abiertos a −35°/+35° y el cilindro se posiciona de forma directa: esto permite revisar geometría, pero no es una demostración de agarre, fricción ni transporte dinámico. El cierre y la elevación coordinada se implementaron después en el paso 3 con sujeción por evento; allí se documentan su prueba y sus límites.

En una simulación aislada se muestrearon 11 posiciones articulares entre toma y elevación, y el eje vertical teórico de herramienta se mantuvo en −1. El marcador subió de z=0.1245 a z=0.1445 m. No se detectaron choques del robot o tubo con las estaciones en esos puntos ni en 21 muestras de una ruta geométrica candidata. Son muestras discretas, con el cilindro colocado manualmente y sin dinámica; no validan la sujeción, estabilidad, autocolisiones durante toda la maniobra ni la trayectoria real. Evidencia: `evidencias_hito_03/viaje_tubo_vertical.txt`.

Pendiente: revisión visual de la ejecución dinámica del paso 3, contraste de geometría completa y LiDAR, y altura y posición definitivas de estaciones. La altura que se eleva sobre la mesa es solamente 20 mm y debe revisarse si aparecen gradillas u obstáculos; el tubo está sujeto por evento en la simulación y esto no valida su contenido ni un prototipo físico.

---

# Revisión del paso 1 tras leer el informe de avance

El 29 de noviembre Royer confirmó que el informe `contexto/Avance_proyecto_final.pdf` es antiguo y se conserva el brazo actual de 437.6 mm. Las diferencias y el recorrido del informe se registran en `Analisis_informe_avance.md`. La distribución final de estaciones todavía no está fijada; las posiciones actuales son un banco provisional para la pinza.

Se comprobó con CoppeliaSim, en las poses estáticas de viaje, aproximación y toma, que 18 pares seleccionados de cuerpos no adyacentes no reportaron autocolisión. Se excluyeron contactos entre piezas adyacentes y entre dedos, y no se evaluaron todas las configuraciones ni toda la geometría visual. Evidencia: `evidencias_hito_03/autocolisiones_poses.txt`.

El informe sugiere 40 mm verticales antes de tomar. En un banco exploratorio, con el modelo y la escena actuales, una postura candidata a 40 mm quedó dentro de límites; 11 muestras de interpolación articular no detectaron contacto entre robot y estación o tubo. La muñeca queda a solo 5.45° de su límite, y esa interpolación no es recta: su desplazamiento lateral máximo calculado fue aproximadamente 1.53 mm. No se adoptó como trayectoria final ni se comprobó con objetos vecinos o carga. La escena vigente mantiene 20 mm hasta diseñar una trayectoria cartesiana y confirmar márgenes con el equipo. Evidencia: `evidencias_hito_03/aproximacion_40_exploratoria.txt`.

**Estado:** preparación geométrica provisional avanzada. Royer confirmó la toma vertical desde arriba y pidió que el tubo viaje vertical, solo elevado; la postura vigente refleja ese acuerdo. La inspección visual de la ejecución dinámica se registra en el paso 3. El paso 1 aún no se declara completamente terminado: continúan sin validar visibilidad del LiDAR, estabilidad con carga, trayectorias completas y dimensión/ubicación finales de estaciones.

---

# Estado vigente — retorno a la aproximación vertical

El 29 de noviembre de 2026 Royer aclaró que el tubo se debe tomar desde arriba. Se restauraron las poses, el tubo y las estaciones de la versión vertical previamente comprobada: estación provisional de 0.08 m, tubo con centro `[0.19, -0.0095, 0.1245]` m, dedos abiertos −35°/+35°, aproximación 20 mm por encima de la toma. `geometria.py` confirmó las coordenadas restauradas. La evidencia de la simulación anterior para esta misma configuración se conserva en `evidencias_hito_03/paso_1_pinza_estatica.txt`; no se repitió la simulación tras la restauración.

El aumento a 0.16 m se realizó en la propuesta horizontal retirada. La altura de estación definitiva sigue pendiente: una comprobación cinemática exploratoria para conservar una aproximación vertical de 20 mm con estación de 0.16 m encontró que las poses propuestas quedan fuera de límites; no prueba que no exista otra solución con cambios de escena. El paso 3 implementa cierre y elevación con sujeción por evento y pruebas limitadas; no modela contacto ni valida el agarre físico. La siguiente sección horizontal es histórica.

---

# Actualización: propuesta horizontal del 29 de noviembre de 2026

Por solicitud de Royer la escena actual muestra la herramienta horizontal y sube las estaciones de 0.08 a **0.16 m**. La altura sigue siendo provisional. Las tablas y resultados anteriores quedan como históricos, no describen la escena actual.

El tubo mide 0.089 m de alto, descansa sobre la estación y su extremo superior está a 0.249 m. Con el TCP a esa misma altura, y también 30 mm más arriba, CoppeliaSim detectó que el dedo B visual y su casco de colisión atravesaban el tubo. Por ello la pose `toma` actual es **una preaproximación elevada, no una pose de agarre**: su TCP está en `[0.340, 0, 0.309]` m, 60 mm por encima del extremo del tubo. La pose `aproximacion` está 20 mm detrás, en `[0.320, 0, 0.309]` m. Los dedos están a −35°/+35°. La pinza es horizontal con el eje local de apertura en dirección vertical: con el URDF actual, no se puede concluir que un cierre lateral sobre el tubo vertical sea viable sin revisar la orientación del montaje de la pinza, su geometría, o el tipo de agarre. No se ha descartado un agarre especial por el borde si las piezas y el tubo real lo permiten.

Se verificaron en CoppeliaSim las cuatro poses estáticas, once muestras entre aproximación y preaproximación y veintiuna de una ruta geométrica de la base, sin colisión detectada con estaciones o tubo en esas muestras. El control positivo y negativo de colisión pasó. Evidencia en `evidencias_hito_03/paso_1_pinza_horizontal.txt`. No valida contacto de agarre, autocolisiones, dinámica, zonas entre muestras, transporte ni visibilidad LiDAR. La pose de entrega se evaluó con el tubo situado temporalmente en B; la vista normal deja el tubo en A.

Para revisión visual en Ubuntu, desde `ros2_ws/src/brazo_4gdl_coppelia/hito_03` ejecutar `bash visualizar.sh toma`. No confundir el nombre heredado `toma` con un agarre validado. El paso 1 permanece abierto hasta definir y verificar cómo sujetar el tubo horizontalmente.

---

# Hito 03 · Paso 1 — Integración de la pinza nueva

**Actualización: 29 de noviembre de 2026. Estado: geometría de referencia integrada y comprobada de forma limitada; pendiente revisión visual y pruebas restantes antes de cerrar por completo el paso 1.** El registro anterior se conserva más abajo como histórico y sus coordenadas fueron sustituidas.

## Modelo y alcance

`dibujo_brazo_2` incluye dos eslabones y juntas separadas para la pinza. La fuente ROS activa se actualizó con ese URDF y sus 26 mallas, con URI `package://`. Se comprobó que padres, ejes, orígenes y límites de cintura, hombro, codo y muñeca y la transformación del TCP coinciden con el modelo anterior. El paquete se recompiló; el URDF instalado tiene el mismo SHA-256 que la fuente. Se mantuvo `dibujo_brazo` como referencia histórica. La masa de la muñeca se redistribuye entre muñeca y dedos en el modelo nuevo.

La relación URDF es A = −B: A entre −40° y 0°, B entre 0° y +40°. El controlador del Hito 03 manda explícitamente las dos juntas porque la importación de CoppeliaSim no garantiza `mimic`; el paso 3 implementa únicamente apertura/cierre simples y sujeción por evento. No hay agarre dinámico ni PID propio de pinza. Los bancos dinámicos del Hito 02 mantienen los dedos en cero; no validan par, contacto o acoplamiento de engranajes.

## Escena y poses provisionales

Origen de base, ejes y dimensiones de carro corresponden al banco anterior. Para estudiar una aproximación vertical del tubo se redujo de forma provisional la altura de las dos estaciones a **0,08 m**; no representa una altura medida de laboratorio. Estación A centro `[0.31, 0, 0.04]` m y B `[0.31, -0.65, 0.04]` m, cada una de `0.30 × 0.50 × 0.08` m. Tubo de diámetro 16 mm y altura 89 mm, centro en A `[0.19, -0.0095, 0.1245]` m; su fondo coincide con la superficie de la estación. Base A `[0,0,0]`, base B `[0,-0.65,0]`, sin cambio de rumbo. Todas las dimensiones son referencias virtuales.

| Pose | q1, q2, q3, q4 en grados | TCP en A, m | Dedos A / B |
|---|---|---|---|
| Viaje con tubo sujeto | `[0, 35.435898, 70.361774, 74.202327]` | `[0.190, 0, 0.160]` | −12° / +12° |
| Aproximación | `[0, 35.435898, 70.361774, 74.202327]` | `[0.190, 0, 0.160]` | −35° / +35° |
| Toma | `[0, 39.258043, 76.065809, 64.676148]` | `[0.190, 0, 0.140]` | −35° / +35° |
| Entrega | igual que toma, con la base en B | `[0.190, -0.650, 0.140]` | −35° / +35° |

Aproximación y toma están separadas 20 mm en Z con el eje de herramienta hacia abajo. En CoppeliaSim, con la geometría de colisión importada, −15° y −25° aún detectaron intersección con ambos cascos de los dedos; −35° fue la primera apertura probada que dejó el tubo libre en la posición central. Este resultado no establece el ángulo físico de agarre ni invalida los 19,2 mm visuales indicados por el proveedor para −15°: hay que contrastar las mallas visuales y sus cascos de colisión. La vista `entrega` deja el tubo en A, puesto que aún no hay transporte; en la verificación automática se reubicó temporalmente en B para comprobar esa pose.

**Revisión visual de Royer, 29 de noviembre:** la pose nominal de toma de esta tabla dejó la pinza al costado del tubo. En la sesión visual Royer ajustó manualmente las juntas a aproximadamente q1=0.16, q2=0.50, q3=1.57 y q4=1.10 rad; el panel indicó `cerrada/sujeto`. Al reproducir solo esos ángulos en una escena limpia con base en el origen, el cierre se rechazó porque el TCP quedó unos 34 mm fuera de la zona geométrica. La posición de base de la captura visual no quedó registrada, así que no se puede tratar aún como postura reproducible. q3 está casi en su límite. El paso 3 guarda q2–q4 al reconocer el cierre, pero esa prueba de captura requiere que el tubo esté realmente dentro de tolerancia; la aproximación nominal aún debe corregirse. Ver [registro del intento con la base inicial](evidencias_hito_03/paso_3_pose_captura_base_inicial.txt).

## Comprobaciones realizadas

- Importación aislada en CoppeliaSim de las cuatro poses y ambas juntas, con ángulos opuestos. La consulta de colisiones robot–estaciones y robot–tubo devolvió cero en las poses ensayadas. El diagnóstico de colisión respondió correctamente a dos cajas superpuestas y separadas.
- Once muestras de interpolación articular entre aproximación y toma no mostraron colisión con estación A ni tubo. Veintiuna muestras de una maniobra geométrica candidata entre A y B (giro, avance y giro) no mostraron colisión con estaciones ni con el tubo situado en A. Evidencia: `evidencias_hito_03/paso_1_pinza_estatica.txt`.
- Se comprobó arranque del banco base con ROS y el nuevo modelo sin error Lua reportado, y pasó una prueba automática del banco de cintura: 182 muestras, par pico simulado 0.02997 N·m. No se repitió toda la prueba del panel ni un ciclo de misión.
- Son comprobaciones discretas, con dinámica desactivada en el banco geométrico. No demuestran ausencia de choque entre muestras, autocolisiones, visibilidad LiDAR, estabilidad con carga, interacción de dedos o transporte del tubo. Las mallas de colisión de los dedos son cascos convexos; sus falsos positivos/negativos frente al contacto real no están cuantificados.

## Pendiente y revisión visual

Royer puede revisar `bash visualizar.sh toma`, `aproximacion`, `viaje` y `entrega` en `ros2_ws/src/brazo_4gdl_coppelia/hito_03`, cerrando cada ventana antes de abrir la siguiente. En toma debe verse el tubo vertical entre los dedos abiertos, con la herramienta hacia abajo. No se simula cierre ni elevación.

Antes de cerrar por completo el paso 1 faltan comprobar autocolisiones y visibilidad real del LiDAR, el recorrido completo con carga y la geometría/dimensiones definitivas de estaciones. La revisión visual del control dinámico se registra en el paso 3. El modelo de contacto físico sigue pendiente. La comparación de 15 poses de `verificar_paso_3.m` pertenece al brazo original de `dibujo_brazo`; su verificación textual completa con el URDF ROS actual ya no aplica sin adaptar la prueba al nuevo modelo.

---

## Registro histórico anterior al modelo nuevo

# Hito 03 · Paso 1 — Escenario y factibilidad preliminar

**Estado: en curso; pendiente revisión en CoppeliaSim y comprobación de colisiones y recorridos.** Registro del 28 de noviembre de 2026. Se preparó un banco geométrico separado de Hito 02 y se calcularon poses candidatas. No se ha validado el agarre ni se ha declarado el paso completado.

## Escenario de trabajo propuesto

Marcos: mundo con X hacia delante, Y a la izquierda y Z hacia arriba, en metros. La base del brazo está en `[0.030, 0, 0.120]` respecto de la base nominal del carro. El chasis provisional mide 0.20 × 0.14 m y las ruedas tienen radio 0.03 m. Los valores proceden de `hito_02/generar_modelo.py` y siguen sin calibración física.

| Elemento | Posición y geometría propuestas |
|---|---|
| Estación A | Centro `[0.370, 0, 0.175]`, bloque de `0.300 × 0.500 × 0.350 m` |
| Estación B | Centro `[0.370, -0.650, 0.175]`, mismo tamaño |
| Parada candidata A | Origen de base `[0, 0, 0]`, rumbo 0 rad |
| Parada candidata B | Origen de base `[0, -0.650, 0]`, rumbo 0 rad |
| Tubo de referencia A | Cilindro estático, diámetro 0.016 m, altura 0.089 m, centro `[0.246487, 0, 0.3945]` |
| Destino candidato B | Mismo punto relativo a la estación: `[0.246487, -0.650, 0.439051]` para el TCP |
| LiDAR | Indicador amarillo aproximado en `[0.11, 0, 0.065]` relativo al carro; no es un sensor ni valida el escaneo |

Las estaciones son geometría de ensayo, no gradillas reales. El tubo es un marcador estático cuyo extremo superior está cerca del TCP candidato; no se ha demostrado que ese sea el punto adecuado de contacto de los dedos. La entrega se representa con la misma postura que la toma y con el carro trasladado a B. Hace falta estudiar el soporte del tubo, la forma de las gradillas, el contacto y la orientación de la pinza. El indicador de LiDAR no publica datos ni reproduce su campo visual.

## Poses candidatas y cálculo

Ángulos en grados según URDF. La posición del TCP se expresa en el mundo con el carro en A; para B se resta 0.650 m a Y. Las longitudes empleadas son 0.110, 0.100 y 0.125 m, y el hombro está a 0.2226 m del plano del suelo nominal. Límites del URDF: ±1.5708 rad; la tabla usa ±90° redondeados para el margen.

| Pose | Cintura | Hombro | Codo | Muñeca | TCP `[x, y, z]` m | Margen articular mínimo aprox. |
|---|---:|---:|---:|---:|---|---:|
| Viaje candidata | 0 | -20 | 70 | -50 | `[0.068982, 0, 0.515245]` | 20° |
| Aproximación | 0 | 56.743 | -40.036 | 33.293 | `[0.246487, 0, 0.459051]` | 33.257° |
| Toma / entrega | 0 | 70 | -60 | 40 | `[0.246487, 0, 0.439051]` | 20° |

La aproximación queda 20 mm por encima de la toma y conserva el mismo ángulo de herramienta, dentro del redondeo. El cálculo independiente `geometria.py` comprobó las poses individuales y ese desplazamiento, con salida registrada en la tabla. No comprueba la trayectoria entre poses, mallas, colisiones, estabilidad ni visibilidad de LiDAR. La postura llamada viaje es una candidata, todavía sin validación de choques ni estabilidad.

## Banco de visualización

Los archivos están en `ros2_ws/src/brazo_4gdl_coppelia/hito_03/`. `escena_geometrica.lua` importa el mismo brazo y carro provisionales y muestra una de cuatro poses estáticas, las dos estaciones, el tubo y un indicador de LiDAR. La dinámica está desactivada: no hay control, pinza móvil ni toma del tubo. La consola imprime TCP y una consulta preliminar de colisión robot–estación; su diagnóstico aún no ha sido validado con controles positivo y negativo y no debe interpretarse como una certificación de ausencia de choques.

El lanzador `visualizar.sh` genera el URDF temporal y evita abrirse si ya hay una instancia de CoppeliaSim. La sintaxis del lanzador pasó `bash -n`. En esta sesión se observó CoppeliaSim abierto; se respetó la instancia y no se inició otro simulador. Por tanto, la escena Lua, la importación, los resultados de colisión y la apariencia **todavía no se han ejecutado ni verificado**.

## Revisión visual que hará Royer

1. Cerrar las ventanas previas de CoppeliaSim y ejecutar en Ubuntu/WSL:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_03
bash visualizar.sh toma
```

2. Pulsar **Play** si no arranca sola. Observar en varias vistas: brazo y chasis frente a la mesa, si el extremo del tubo está donde la pinza podría sujetarlo, y posibles choques o separaciones extrañas. Cerrar la ventana.
3. Repetir de forma individual con `bash visualizar.sh aproximacion`, `bash visualizar.sh viaje` y `bash visualizar.sh entrega`. En entrega, la base se desplaza a B; el tubo permanece en A como referencia, pues aún no hay transferencia. El bloque amarillo señala solo el montaje aproximado del LiDAR.
4. Si aparece un error, copiar el mensaje de la terminal y la ruta de registros mostrada; los mensajes del simulador quedan en `coppelia.log` dentro de esa ruta. Si abre bien, informar qué se ve en cada pose y especialmente si existe contacto o interferencia en mesa, tubo, brazo, carro y LiDAR.

Para reproducir únicamente el cálculo numérico:

```bash
/usr/bin/python3 geometria.py
```

## Pendiente antes de aceptar el paso

- Ejecutar la escena por primera vez y corregir posibles errores de importación o de la API del simulador. Contrastar el TCP que imprime con la tabla.
- Validar el detector de colisiones con casos conocidos que sí y que no colisionan, y después revisar autocolisiones, robot/suelo, estación, tubo y geometría del LiDAR. No se ha comprobado ninguno de ellos.
- Definir y comprobar gradillas, punto real entre dedos, orientación del agarre y apoyo del tubo; validar aproximación y retirada a lo largo de toda la trayectoria, no solo extremos.
- Diseñar un recorrido viable entre ambas paradas, considerando espacio de giro, dimensiones completas del robot, postura de viaje y visibilidad del LiDAR. Revisar estabilidad y colisiones de la base durante el recorrido.
- Solo después de esas verificaciones aceptar poses, distancias y escenario definitivos o modificarlos y repetir la revisión correspondiente.

## Corrección de inicialización

En la primera revisión visual apareció `sim.getObjectsInTree: argument 1 is not a number`. El importador no devolvió un identificador numérico, por lo que se detuvo antes de crear estaciones y tubo. Se cambió el banco para localizar el chasis importado y recorrer sus padres hasta la raíz, como hace el banco del Hito 02. Se intentó comprobar en una segunda instancia aislada, pero la carga no terminó dentro de 100 s mientras había otra instancia abierta; no se considera validada la escena corregida. Cerrar la instancia previa y ejecutar de nuevo `bash visualizar.sh toma` para comprobarla.

## Revisión de las imágenes y geometría de la pinza

Las capturas de Royer confirman que las cuatro vistas estáticas se abrieron. La vista de aproximación muestra la herramienta inclinada y muy cerca del tubo. La postura de viaje parece recogida en la vista, pero no se ha validado su trayectoria ni la estabilidad de carga; en entrega solo se muestra el brazo junto a B y el tubo sigue en A. Ninguna vista confirma agarre, ausencia de colisiones ni entrega.

Se inspeccionó directamente la malla visual `link4_muneca_blanco.stl` del URDF activo, no solo la posición del TCP. Sus dedos son componentes geométricos de una misma malla rígida del eslabón 4, sin juntas independientes. En cortes perpendiculares al eje local Z, dentro de la franja local Y de −15 a −4 mm, las distancias entre las superficies más cercanas al plano X=0 fueron aproximadamente 8,9 mm en Z=105 mm, 2,0 mm en Z=115 mm y 3,2 mm en Z=120 mm. El tubo provisional tiene diámetro 16 mm. Por tanto no cabe entre los dedos en esa región sin intersección; alinear el TCP con el tubo no valida la posición entre los dedos.

La malla de colisión del eslabón es un casco convexo único: no representa necesariamente el hueco entre los dedos ni permite comprobar un agarre abierto detallado. La comprobación anterior de colisión contra estaciones tampoco valida contacto con el tubo ni autocolisiones. Se retira cualquier interpretación de que la pose de toma o entrega esté validada. Tampoco se ha validado una orientación horizontal ni una trayectoria de aproximación/retirada.

Para finalizar el paso se necesita una representación de pinza abierta y sus geometrías de colisión adecuadas, o una representación provisional de la pinza abierta explícitamente separada del modelo validado. Con ella se debe determinar el centro de agarre real y su orientación, calcular poses alcanzables, revisar el recorrido completo y contrastar las cuatro vistas. La apertura y cierre con articulaciones, la sujeción y su validación dinámica siguen siendo trabajos propios del paso 3. No se han modificado las poses para fingir que el tubo entra en la malla cerrada.
