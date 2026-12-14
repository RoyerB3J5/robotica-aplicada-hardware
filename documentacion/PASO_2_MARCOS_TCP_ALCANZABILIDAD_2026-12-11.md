# Paso 2: marcos, TCP, poses y alcanzabilidad de `robot_sim`

**Fecha:** 11 de diciembre de 2026. Revisión y análisis fuera de línea de la versión de `version_robot_sim_h03/robot_sim` usada en las dos misiones completas del 7 de diciembre. El Hito 03 sigue considerado completo según la decisión de Royer. Este análisis no modifica la escena, controladores ni tolerancias.

## Alcance y método

Se inspeccionaron [la planta y modelo Lua](../version_robot_sim_h03/robot_sim/carro_h03_ros_mision.lua), el coordinador, adaptador y lanzador, la revisión del paper y los dos registros completos ([primero](REGISTRO_SIMULACION_2026-12-07_VISUAL_182502.md), [segundo](REGISTRO_SIMULACION_2026-12-07_VISUAL_190027.md)). El SHA-256 del Lua es `29b7b6cd30c1d1e378a8810bb406d080fc4c0d8f8ba7dd5070e47bb908f1c077`, coincidente con los manifiestos guardados en ambos ensayos. Los manifiestos no identifican integralmente todas las mallas y componentes.

El script reproducible [analizar_paso_2_robot_sim.py](analizar_paso_2_robot_sim.py) lee ejes, `M_HOME` y límites desde el Lua; implementa su fórmula de cinemática directa (PoE) y utiliza un optimizador numérico independiente con límites para estudiar objetivos puntuales y muestras de trayectorias. Lee los CSV registrados y alinea transiciones del bag con tiempo de simulación y la fila CSV más cercana. Especifica sus hipótesis y no inicia el simulador ni cambia los registros. Comando desde la raíz, con Python, NumPy y SciPy disponibles:

```bash
python3 documentacion/analizar_paso_2_robot_sim.py
```

Esta reproducción usa los **mismos parámetros geométricos** del modelo: la concordancia interna no es una calibración independiente. Los CSV almacenan las juntas con resolución de 0,001° y la pose de base con resolución finita. Los estados del bag y el CSV se emparejan con la muestra de tiempo de simulación más cercana; en las transiciones mostradas la diferencia entre marcas de bag fue de hasta 33 ms y no constituye sincronización perfecta. El bag emplea reloj de pared con saltos conocidos. No se ha hecho una prueba nueva ROS/CoppeliaSim porque el acceso a WSL fue denegado en esta sesión.

## Marcos y TCP

| Referencia | Definición en esta versión |
|---|---|
| Mundo de la escena | Posiciones `real` del carro, estaciones y tubo en el plano del escenario, con z hacia arriba. `real` es la trayectoria integrada del **modelo simulado**, no una medición física. |
| Carro en el cálculo cinemático | Origen en el suelo bajo el centro; x hacia delante, y a la izquierda, z hacia arriba. `fk(q)` devuelve el TCP respecto a este marco. La pose mundial se calcula componiendo `real` y la FK. |
| Odometría | `odo` es la estimación integrada y puede reanclarse con el docking. El planificador transforma el agujero del mapa al marco del carro usando `odo`, no `real`. El `Odometry` publica `odom` y `base_link` como nombres de marco. |
| LiDAR | Posición nominal respecto al carro `(0,0947; 0; 0,089)` m; el `LaserScan` se etiqueta `ra_laser`. El sensor es un cálculo geométrico simulado. |
| TCP en pose cero STEP | Traslación `M_HOME`: **(0,147358; 0,0741077625; 0,102100) m** en el marco del carro. Sus ejes son las columnas de la matriz: u = (−0,5; 0,866025; 0), v = (−0,866025; −0,5; 0), w = (0; 0; 1). |

El TCP del paper `(142,608; 82,335; 102,1)` mm es anterior: se desplazó **9,5 mm** sobre el eje u negativo hasta el centro efectivo de la sección de los dedos. La comprobación local de los STL volvió a pasar: TCP centrado en esa sección y brecha de **13,051 mm** para apertura de 9,25°, con controles negativos. Esto no valida colisiones en 3D ni fuerza de agarre.

Los ejes q2–q4 son paralelos a `(−0,5; 0,866025; 0)` en la pose de referencia. La cinemática del modelo usa ángulos relativos a la pose STEP; los mensajes `/joint_states` usan `robot_sim_q1`…`robot_sim_q4`. **No se ha establecido su transformación con las juntas o ceros del URDF histórico**, por lo que no debe aplicarse aquí la conversión MATLAB↔URDF como si estuviera demostrada.

El código examinado publica los nombres `odom`, `base_link` y `ra_laser`, pero el lanzador y los nodos examinados no muestran un publicador TF para conectar esos marcos. Un `frame_id` no demuestra que exista la transformación correspondiente; los bags de estas pruebas tampoco registraron `/tf`. Antes de usar RViz u otro consumidor que necesite TF hay que definir y verificar la cadena real y la correspondencia articular, sin asumirla. No se ha inspeccionado un grafo ROS activo en esta sesión.

## Escenario y poses nominales

Los dos tableros tienen su cara en A `(1,30; 0,30)` m y B `(0,80; 0,80)` m. Los agujeros están 35 mm delante de la cara: A `(1,265; 0,300)` m y B `(0,800; 0,765)` m. La parada ideal está a 190 mm de la cara: carro A `(1,110; 0,300; 0°)` y B `(0,800; 0,610; 90°)`. En ambos casos el agujero queda idealmente a `(0,155; 0)` m en el marco del carro.

| Pose | TCP nominal respecto al carro (m) | Una solución numérica q1, q2, q3, q4 (grados STEP) | Observación |
|---|---|---|---|
| Transporte | `(0,090; 0; 0,200)` | `−23,941; −41,561; −0,775; 42,336` | Valor del coordinador y de las dos corridas; FK reproduce el punto con diferencia inferior a 0,001 mm por redondeo. |
| Paso previo | `(0,135; 0; 0,190)` | `−25,965; −17,894; −23,237; 41,131` | 20 mm hacia el carro desde el objetivo; altura 190 mm. |
| Sobre el agujero | `(0,155; 0; 0,150)` | `−26,486; −10,152; −11,312; 21,464` | Preparación del descenso vertical. |
| Agarre nominal | `(0,155; 0; 0,100)` | `−26,486; −4,550; 9,161; −4,611` | El centro del tubo en A está a z = 70 mm; el TCP se sitúa a z = 100 mm. |

Las tres soluciones de maniobra son cálculos estáticos de SciPy, no necesariamente las juntas elegidas por la IK Lua; pueden existir otras soluciones. La orientación buscada mantiene vertical el eje w del TCP. Para la entrega en B, el código conserva el desplazamiento tubo–TCP medido en el agarre y compensa el objetivo en tres iteraciones; por eso la tabla ideal no reemplaza la pose real de entrega de cada corrida. La sujeción sigue siendo por evento.

## Límites y trayectoria registrada

Límites configurados en la simulación, respecto al cero STEP: q1 `−150° a +150°`; q2, q3 y q4 `−120° a +120°`. Son parámetros provisionales del modelo, no límites físicos validados. En **todos los renglones registrados de los dos CSV**, los márgenes mínimos al límite configurado fueron:

| Articulación | Corrida 18:25 | Corrida 19:00 |
|---|---:|---:|
| q1 | 123,592° | 122,614° |
| q2 | 78,439° | 78,439° |
| q3 | 94,328° | 95,088° |
| q4 | 77,664° | 77,664° |

El margen es la menor distancia angular a cualquiera de los dos límites en las **muestras registradas**, no una garantía entre muestras ni de colisiones. Ambas corridas llegaron al transporte. En la segunda, cerca de `TOMA,cerrar`, se registraron q `(-27,102; -3,725; 7,752; -4,027)°` y la FK reconstruyó TCP en mundo `(1,264944; 0,299070; 0,100001)` m, cerca del eje nominal A `(1,265; 0,300)` m. Cerca de `ENTREGA,abrir`, q fue `(-27,386; -3,949; 8,135; -4,187)°`; la pose mundial reconstruida del TCP fue `(0,800189; 0,764709; 0,100002)` m. El TCP y el centro del tubo no son el mismo punto; para el error final del tubo consultar el registro de la corrida.

## Sensibilidad a errores de base

Se estudiaron 13 casos estáticos: nominal; desplazamientos independientes de `±5` y `±10 mm` en x o y; y giros independientes de `±2°` y `±5°`. Para cada caso se transformó el objetivo al marco de la base perturbada **suponiendo que su pose es conocida**, y se resolvió la vía más cinco muestras en cada uno de los tramos rectos vía→arriba y arriba→agarre. Todos los puntos muestreados tuvieron soluciones numéricas dentro de los límites configurados; el menor margen angular fue aproximadamente **75,08°**. El objetivo deliberadamente alejado a x = 1 m dejó un error de posición de unos 781 mm como control negativo del análisis.

Esto indica alcanzabilidad matemática para esos puntos y supuestos. No valida la implementación numérica Lua en cada caso, la trayectoria continua, interbloqueos, colisiones, holguras, ni el desempeño del docking. Las variaciones no se combinaron y no representan una búsqueda del máximo margen tolerable; B bajo carga puede diferir por la compensación del offset.

Si, en cambio, la base real simulada difiere de la estimada y el planificador sigue usando el objetivo nominal a 155 mm, un cálculo geométrico rígido aislado da:

| Error no observado, aislado | Desplazamiento horizontal estimado del TCP |
|---|---:|
| 5 mm o 10 mm de traslación | 5 mm o 10 mm, respectivamente |
| 2° de rumbo | 5,41 mm |
| 5° de rumbo | 13,52 mm |

La comprobación de agarre del código usa un umbral horizontal provisional de **2 mm**, junto con altura y verticalidad. La tabla ilustra por qué el error de estimación importa aunque exista una solución de IK; no predice una misión completa ni fija tolerancias físicas. El cálculo no incluye errores combinados, correcciones parciales ni incertidumbre de percepción.

## Conclusión y pendientes

La geometría del escenario y las poses nominales son coherentes dentro del modelo; las dos trayectorias registradas se mantuvieron dentro de los límites provisionales, y las perturbaciones aisladas ensayadas tienen soluciones matemáticas muestreadas. No hay una nueva comprobación visual necesaria para este análisis porque no se cambió la escena y Royer ya observó las dos corridas nominales.

Quedan para el trabajo posterior: definir y verificar TF si un consumidor ROS lo requiere; contrastar de forma independiente modelo, marcos y TCP; evaluar colisiones y holguras de la trayectoria completa; probar el efecto real de errores de estimación y del offset en simulación; y actualizar las tablas y rangos del paper con el TCP vigente. La pérdida de telemetría del ensayo intermedio y los saltos de reloj permanecen sin causa demostrada. No se declara que se haya encontrado una tolerancia máxima de llegada ni que el sensor simulado o el agarre sean físicamente válidos.
