# Paso 4: protocolo y piloto de odometría frente a atraque

**Estado:** protocolo preparado y piloto exploratorio para navegación a A; la comparación completa A→B y sus repeticiones siguen pendientes. Base: `version_robot_sim_h03/robot_sim`, CoppeliaSim 4.7, ROS 2 Humble y el [candidato de bordes del paso 3](PASO_3_BORDES_Y_ATRAQUE_2026-12-11.md). El Hito 03 sigue completo según la decisión de Royer. No se modificó el candidato que Royer comprobó visualmente.

## Objetivo y condiciones de comparación

Comparar la pose final y los resultados de la misión usando dos estrategias, con la misma escena, obstáculos, robot, condiciones iniciales y control de velocidad:

1. **Odometría:** navegar hasta la pose final nominal de la estación con `USAR_DOCKING=false`, sin corrección final ni reanclaje por LiDAR. La evitación de obstáculos continúa utilizando el LiDAR; por ello «odometría» se refiere a la localización para la llegada, no a navegar sin sensor de obstáculos.
2. **Odometría y atraque:** seguir con odometría hasta la pose previa de la estación y ejecutar el atraque y reanclaje con el candidato de bordes.

Las poses finales en el mapa del modelo son A `(1,110; 0,300; 0°)` y B `(0,800; 0,610; 90°)`. Las poses previas son A `(1,010; 0,300; 0°)` y B `(0,800; 0,510; 90°)`. **No basta con poner `USAR_DOCKING=false`:** sin modificar la meta, el robot se detendría 100 mm antes de la pose final ideal. Además, el código original etiquetaría la llegada como `docking_convergido` incluso sin atraque. Las variantes del piloto cambian la meta y la etiqueta únicamente en la rama de odometría.

El escáner es geométrico, la odometría es integrada por el modelo y la posición llamada `real` en el CSV es la referencia interna del propio simulador; no es una medición física ni una referencia externa independiente. La sujeción es por evento. Las condiciones normales no prueban oclusiones pequeñas, identificación unívoca ni ausencia continua de colisiones.

## Protocolo propuesto para la campaña completa

- Partir de escena nueva en cada ejecución. Guardar condición, semilla, configuración, versiones, componentes y mallas en manifiesto, bags y CSV sin borrar fallos. Comprobar la integridad de cada bag y que las fases, odometría y tiempo de simulación estén presentes.
- Usar condiciones iniciales, escenario y parámetros equivalentes por pareja. Alternar el orden de ejecución y registrar las semillas y perturbaciones. La misma semilla inicial no garantiza idéntico ruido en cada instante, porque los controladores consumen distinta cantidad de muestras aleatorias. Las repeticiones y perturbaciones se deben acordar antes de la campaña formal; el piloto de una pareja no las fija.
- Validar la modificación de reposo descrita abajo en ambas estrategias y en una misión completa, sin cambiar las tolerancias ni las vigilancias. Registrar por separado los cambios de la variante experimental. Si una condición no llega o no permite tomar/entregar, registrar el fallo y su motivo; no ajustar la planta solo para lograr éxito ni descartar silenciosamente resultados.
- Para cada estación, medir al declarar llegada y tras reposo: diferencia longitudinal y lateral con signo respecto al marco de la pose ideal, diferencia angular normalizada y distancia planar. El reposo del piloto exige 0,5 s simulados continuos con `|v|` y `|w|` ≤ 0,001 en el CSV; registrar también valores y unidades de velocidad. Distinguir pose estimada de pose de referencia interna. Usar el mismo instante y criterio de reposo para ambas condiciones.
- En la misión completa, registrar éxito y causa de fallo de navegación, toma y entrega, posición final del tubo respecto al centro B, y duración de navegación y misión usando el mismo reloj y eventos definidos. Separar tiempo de simulación de tiempo de pared y verificar su correspondencia; el bag tiene marcas de pared y el CSV usa tiempo simulado. Comprobar que el alineamiento entre eventos y CSV tenga muestras cercanas y declarar su incertidumbre. No atribuir al sistema una mejora de manipulación si solo hay llegadas de navegación.
- Conservar los resultados individuales y resumir diferencias por pareja, dispersión, cantidad de éxitos y fallos. No inventar un umbral de aceptación: los límites del controlador son criterios internos y no equivalen automáticamente a requisitos de precisión del paper. No hacer afirmaciones estadísticas generales con pocas corridas ni excluir fallos por defecto.

## Hallazgo previo: no confundir llegada con reposo

En la [primera odometría exploratoria](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_piloto_odometria_20261211_233447_oqIf0u/), la fase `llegado` apareció con velocidad angular medida `0,8654 rad/s`; el rumbo pasó de `+5,220°` en esa primera muestra a `+17,259°` al detenerse. Su [control con atraque](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_piloto_atraque_20261211_233510_hDrXPJ/) sí llegó detenido. Esas dos ejecuciones se conservan, pero **no son la pareja principal**. Los CSV no prueban por sí solos la causa completa del giro; la rama de navegación declaraba la llegada sin exigir reposo.

El lanzador del piloto genera copias aisladas con una misma modificación en las dos condiciones: al alcanzar la subfase de llegada por navegación, ordena cero hasta tener velocidades dentro de 0,001 m/s y rad/s y vuelve a evaluar la tolerancia original de posición y orientación antes de continuar. Esta modificación no se ha integrado en el candidato validado visualmente y solo se evaluó en este piloto de navegación. No demuestra aún ausencia de oscilaciones ni comportamiento correcto en la misión completa o ante fallos.

## Resultados del piloto con control experimental de reposo

Se ejecutó una prueba de navegación a A por condición, en pantalla virtual, con escena nueva, semilla Lua 7 y dominio ROS aislado. El coordinador de misión y el panel no participaron: no se realizaron toma, transporte ni entrega. El piloto arrancó en modo AUTO mediante un nodo de prueba y registró la llegada y el bag.

| Condición | Error adelante | Error lateral | Error angular | Estado |
|---|---:|---:|---:|---|
| [Odometría](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_piloto_odometria_20261211_233716_NDirUg/) | +35,04 mm | +42,19 mm | +2,705° | Llegó por odometría, en reposo |
| [Odometría + atraque](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_piloto_atraque_20261211_233741_OkOLpd/) | −1,00 mm | +1,08 mm | −0,139° | Atraque convergido, en reposo |

En estas dos ejecuciones el error planar fue aproximadamente **54,8 mm** y **1,5 mm**, respectivamente. La primera muestra de llegada ya estaba en reposo según el criterio anterior y se conservó en reposo durante al menos 0,5 s simulados. Los dos bags pasaron `PRAGMA quick_check` y contienen odometría, estado de navegación y tiempo de simulación. Las metas finales son equivalentes, aunque las trayectorias, tiempos, número de medidas del LiDAR y la secuencia de ruido no son idénticos. Los 35 mm de sobreavance en odometría son mayores que los 23 mm de holgura nominal documentada frente a la gradilla; este piloto sin monitor independiente ni visualización no determina si hubo contacto y exige revisarlo antes de una misión completa. Una sola pareja y una estación no permiten afirmar mejora general ni éxito de manipulación.

## Reproducción y siguientes tareas

Con ROS 2 Humble y CoppeliaSim disponibles, sin otro CoppeliaSim en ejecución, desde la raíz:

```bash
bash documentacion/ensayar_paso_4_piloto.sh odometria
bash documentacion/ensayar_paso_4_piloto.sh atraque
python3 documentacion/analizar_paso_4_piloto.py RUTA_ODOMETRIA RUTA_ATRAQUE
```

El lanzador conserva una copia Lua por corrida y hashes de la fuente y los componentes registrados. Su nodo de prueba es [probar_paso_4_navegacion.py](probar_paso_4_navegacion.py); el análisis verifica el bag y exige reposo en muestras CSV. No sustituye el lanzador visual del usuario. El [análisis exploratorio](analizar_paso_4_exploratorio.py) permite examinar las fases de la corrida visual previa, pero la pose previa a atraque está deliberadamente alejada de la meta final y no es un ensayo de odometría sola.

Antes de la campaña completa falta evaluar holguras y el control experimental de reposo, preparar una composición de misión comparable en ambas condiciones y acordar repeticiones. La verificación de manejo de fallos y el cierre sin excepciones de los nodos siguen pendientes. No se requiere una nueva revisión visual para los resultados de este piloto; se avisará si una comprobación visual resulta necesaria al integrar la comparación completa.
