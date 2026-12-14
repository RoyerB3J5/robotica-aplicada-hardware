# Paso 3: pruebas de percepción y atraque en simulación

**Fecha:** 11 de diciembre de 2026. Base: `version_robot_sim_h03/robot_sim`, CoppeliaSim 4.7 y ROS 2 Humble. La planta evaluada tiene SHA-256 `29b7b6cd30c1d1e378a8810bb406d080fc4c0d8f8ba7dd5070e47bb908f1c077`, coincidente con el código de las dos corridas nominales. El Hito 03 sigue considerado completo por decisión de Royer.

**Trabajo posterior:** las pruebas de un filtro candidato y sus limitaciones se registran [aquí](PASO_3_CANDIDATO_REFERENCIA_LATERAL_2026-12-11.md). El script `probar_paso_3_atraque.py` fue actualizado para probar el candidato; sus resultados actuales no reproducen ya los fallos esperados del Lua original descritos históricamente abajo.

**Resultado principal:** en los casos probados el controlador bloquea la navegación cuando pierde toda la referencia o agota las correcciones. Sin embargo, **no valida suficientemente la visibilidad lateral del tablero**: una observación parcial puede producir una corrección lateral errónea o una declaración de llegada con la base desplazada. La evaluación del paso 3 identificó esta limitación; la corrección y su validación quedan pendientes.

## Qué calcula el modelo

El LiDAR es geométrico: genera puntos mediante intersecciones con polígonos conocidos y un modelo del tubo. `ajustar_cara` selecciona puntos en el sector frontal, ajusta una recta y toma el punto medio de los extremos observados como centro de la estación. `evaluar_docking` utiliza ese centro, la normal y la geometría nominal de la estación para calcular una corrección y reanclar la odometría cuando está habilitado.

La recta frontal aporta distancia y orientación; el centro lateral solo es fiable si los extremos observados representan adecuadamente la cara. El código actual exige al menos ocho puntos, pero no valida que se vean ambos extremos o que la anchura sea compatible con una referencia lateral completa. Una recta o un segmento corto no identifican por sí solos toda la estación.

## 1. Llegadas nominales registradas

Se reconstruyó la pose `real` integrada por el simulador cerca de las transiciones a `TOMA,aproximar` y `ENTREGA,bajar`, cuando había terminado la navegación correspondiente. La referencia ideal es A `(1,110; 0,300; 0°)` y B `(0,800; 0,610; 90°)`. El error adelante/lateral se expresa en el marco de la pose ideal. Los datos proceden del CSV, asociado al bag por la muestra de `/ra_sim/sim_time` más próxima; el desfase de marca del bag fue de 6–28 ms. `real` es la referencia del **modelo simulado**, no una medición física.

| Registro | Estación | Error adelante | Error lateral | Error angular |
|---|---|---:|---:|---:|
| `visual_20261207_182502_BVKuFD` | A | −2,65 mm | +1,51 mm | −0,339° |
| `visual_20261207_182502_BVKuFD` | B | −1,63 mm | −1,68 mm | +0,401° |
| `visual_20261207_190027_kxSkZZ` | A | −1,75 mm | +0,45 mm | +0,073° |
| `visual_20261207_190027_kxSkZZ` | B | −1,51 mm | +2,57 mm | −0,140° |

Son solo dos ejecuciones nominales, no una estadística de robustez. El intento intermedio fallido por telemetría permanece [registrado](REGISTRO_SIMULACION_2026-12-07_VISUAL_184509.md). [Reproducción del análisis](analizar_paso_3_atraques.py), desde la raíz: `python3 documentacion/analizar_paso_3_atraques.py`.

## 2. Ensayos aislados del Lua real

Se ejecutó [probar_paso_3_atraque.py](probar_paso_3_atraque.py) en Ubuntu con `liblua5.1.so.0`. Carga el Lua actual y ejecuta sus funciones de ajuste, evaluación y navegación en memoria. Sustituye el dibujo de CoppeliaSim y, para los casos seleccionados, el escáner por conjuntos de puntos controlados. No inicia ROS ni CoppeliaSim; por tanto, estos resultados no son ensayos integrados ni validan colisiones.

| Caso | Observación |
|---|---|
| Cara frontal completa ideal de 200 mm | Centro y orientación correctos en la prueba sintética; el controlador declaró llegada en la pose ideal. |
| Ningún punto y siete puntos | El ajuste no devolvió cara. En la rama de navegación, sin puntos pasó a `bloqueado` con velocidades propuestas cero. |
| Iteraciones agotadas con error restante | Con `iter=5` y una cara que requería corrección, pasó a `bloqueado` con velocidades propuestas cero. Es una inyección aislada del estado, no cinco maniobras integradas reales. |
| Mitad visible asimétrica, de 100 mm | El ajuste colocó el centro 50 mm hacia un lado; el controlador pasó a `dock_mover` y preparó una corrección. No se ejecutó la maniobra completa. |
| Franja visible centrada de 50 mm, base 50 mm lateral del ideal | El controlador declaró `llegado` aunque el error lateral de la base simulado por el ensayo era 50 mm. Es un **falso positivo reproducido con puntos sintéticos**. |
| Control del trazado geométrico sin ruido ante A | Se obtuvieron 115 puntos y una anchura observada de 194,634 mm; el objetivo calculado quedó dentro de las tolerancias nominales. |

Reproducción desde la raíz, con Ubuntu y la biblioteca disponible:

```bash
export RA_ROBOT_SIM_ASSETS=/tmp/ RA_ROBOT_SIM_SALIDA=/tmp/
python3 documentacion/probar_paso_3_atraque.py
```

La observación parcial centrada se construyó coherentemente con una base 50 mm desplazada: la franja observada está dentro de la proyección de una cara de 200 mm, pero sus extremos no son los de la cara completa. Este caso demuestra la falta de observabilidad/validación bajo esos datos; no demuestra su frecuencia en misiones normales.

## 3. Pérdida de escaneo: ensayo integrado ROS y CoppeliaSim

Se ejecutó [ensayar_perdida_atraque_ros.sh](ensayar_perdida_atraque_ros.sh) con pantalla virtual y dominio ROS local 171. El ensayo crea una copia aislada del Lua en la carpeta de resultados e inyecta escaneo vacío **solo durante `dock_medir`**; no modifica el Lua de producción. Un nodo de prueba representó al coordinador, solicitó navegación a A y mantuvo el heartbeat; no se arrancó el panel ni se ejecutó el coordinador de misión completo.

Resultado registrado: primero se recibieron escaneos con puntos; se solicitó AUTO y navegación a A; después se observó al menos un escaneo vacío, `error,navegacion_o_docking_fallido,A`, y una consigna autorizada fresca de velocidad cero. Durante los dos segundos de observación posteriores no se declaró llegada ni se observó una consigna distinta de cero. El bag se cerró, `ros2 bag info` lo leyó y registró 1.861 mensajes. Los procesos de CoppeliaSim y Xvfb de la prueba no quedaron activos. Se observaron mensajes X11 al terminar la pantalla virtual; no se interpretan como un fallo durante la navegación.

Evidencia: [carpeta de prueba, logs, variante y bag](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_020603_5fWHVc/). El comando terminó con `codigo_prueba=0`. En esa ejecución se cargó el `mux.py` del workspace raíz; su SHA-256 coincide exactamente con el del mux de `version_robot_sim_h03` usado en las corridas nominales (`85791215…`). Después de la ejecución se corrigió el lanzador de pruebas para apuntar directamente a la copia de `version_robot_sim_h03`; se verificó su sintaxis, pero esa versión corregida del lanzador no se volvió a ejecutar. La variante de prueba y los hashes originales de la ejecución se conservan en la carpeta.

Esta prueba demuestra la reacción observada para la pérdida **total inyectada en la fase de medición**. No demuestra el comportamiento ante visibilidad parcial, pérdida de ROS o fallos en otros momentos.

## 4. Escaneos de las corridas nominales

Se tomaron los cinco `/ra_sim/scan` publicados inmediatamente después de cada transición a toma o entrega y se aplicaron a ellos las funciones Lua originales de ajuste. Son escaneos próximos e independientes de los que el docking usó internamente; sus resultados no reconstruyen el cálculo exacto que causó la llegada. El último de cada grupo quedó entre 0,471 y 0,705 s después de su transición según las marcas del bag, sujetas a saltos de reloj.

| Corrida | A: anchura observada | B: anchura observada | Desplazamiento lateral que calcularía el reajuste en B |
|---|---:|---:|---:|
| 18:25 | 204,755 mm | 208,252 mm | +5,431 mm |
| 19:00 | 203,854 mm | 206,703 mm | −4,186 mm |

El tablero nominal mide 200 mm: el ruido y la selección de extremos explican que la anchura observada no sea exactamente esa cota. Las correcciones aquí son de nuevos escaneos tomados **después** de la llegada, no prueban que el criterio de la llegada original se incumpliera. La variación muestra por qué no se debe elegir un límite de anchura solamente a partir de los casos sintéticos o de cuatro muestras nominales. Reproducción: [analizar_scans_paso_3.py](analizar_scans_paso_3.py), bajo ROS 2 Humble y con `RA_ROBOT_SIM_ASSETS` y `RA_ROBOT_SIM_SALIDA` definidos.

## Límites y siguiente acción

- El control actual usa el centro de los puntos visibles: hace falta diseñar y justificar un criterio de referencia lateral observable, con casos nominales y parcialmente ocluidos, sin debilitar los bloqueos existentes. También debe evaluarse qué ocurre ante una cara equivocada o detecciones ambiguas.
- El LiDAR de esta variante vigila delante durante el avance; no verifica el retroceso. El planificador tiene límites documentados para múltiples obstáculos próximos. No se probó seguridad de retroceso ni ausencia de colisiones.
- Para considerar robusto el paso 3 falta implementar una solución a la visibilidad parcial y volver a probarla en Lua y en CoppeliaSim/ROS, incluyendo controles de referencia completa, parciales asimétricos y centrados, pérdida y no convergencia. Elegir los criterios con datos y explicar cualquier efecto sobre las llegadas nominales.
- No se requiere una nueva comprobación visual de Royer para los resultados presentes: no se modificó la planta de producción. Se le pedirá una observación cuando haya una corrección integrada lista para revisar.
