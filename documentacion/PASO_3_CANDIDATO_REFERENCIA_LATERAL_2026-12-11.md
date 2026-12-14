# Paso 3: candidato de validación de referencia lateral

**Fecha:** 11 de diciembre de 2026. **Estado: candidato no aceptado ni incorporado al arranque visual.** Las pruebas descubrieron que un filtro por anchura rechaza las oclusiones grandes inicialmente identificadas, pero no garantiza que ambos extremos estén visibles. Además, dos ensayos nominales completos terminaron con fallos geométricos. No se considera resuelto el problema general ni se solicita aún una revisión visual.

## Versiones y alcance

La variante ensayada se conserva en [carro_h03_ros_paso3_candidato.lua](../version_robot_sim_h03/robot_sim/carro_h03_ros_paso3_candidato.lua), SHA-256 `dfc8f43890692caecc849feb453af58fed6bd1226e6dff93dcf3f1d386b9cb4a`. El lanzador visual sigue usando [carro_h03_ros_mision.lua](../version_robot_sim_h03/robot_sim/carro_h03_ros_mision.lua), restituido con su hash original `29b7b6cd30c1d1e378a8810bb406d080fc4c0d8f8ba7dd5070e47bb908f1c077`, la versión de los dos ciclos visuales de Royer. **Esa versión original conserva el defecto de visibilidad parcial** documentado en la [revisión previa](PASO_3_PERCEPCION_ATRAQUE_2026-12-11.md); mantenerla no significa que sea robusta. No se modificaron las tolerancias de agarre, colocación, watchdog o atraque.

El candidato comprueba que la anchura ajustada esté entre `ancho_nominal − 10 mm` y `ancho_nominal + 20 mm` antes de usar el centro para corregir o reanclar la odometría. Para la estación de 200 mm, el intervalo es **190–220 mm**. Con datos insuficientes bloquea y publica `docking_referencia_lateral_insuficiente`; sin referencia o sin convergencia conserva la parada y proporciona motivos separados. No demuestra que los extremos observados sean los reales ni identifica inequívocamente la estación.

### Por qué se ensayó ese intervalo

[calibrar_ancho_referencia.py](calibrar_ancho_referencia.py) ejecuta el trazado de rayos y el ajuste Lua con posiciones conocidas de A y B, a distancias de 190, 240 y 290 mm, desplazamientos laterales de −20, 0 y +20 mm, rumbos de −3, 0 y +3° y diez semillas por combinación. Con cinco barridos por caso se obtuvieron 540 observaciones **con ruido** entre 196,576 y 215,068 mm, y 540 **sin ruido** entre 193,896 y 198,978 mm; el filtro no rechazó ninguna de esas observaciones. Las 540 sin ruido repiten geometría para diez semillas y no son 540 condiciones independientes. Un límite inferior de 195 mm habría rechazado 40 casos sin ruido por resolución angular. El intervalo es provisional y empírico para este escenario; no constituye un límite de confianza general ni una calibración de un sensor físico.

En la rejilla con ruido, 154 de 540 estimaciones laterales de una cara completa se desviaron más de 2 mm respecto a la pose simulada conocida; el máximo fue 6,751 mm. Esto mide el estimador estático, no el resultado final de una misión. Un experimento aislado con agrupación por rayo y 20 barridos redujo ese conteo a 14 de 540 y el máximo a 2,460 mm, pero **no se incorporó al candidato ni se ensayó integrado**. Repetir o variar un ruido basado en semillas no proporciona garantías universales.

## Casos aislados sobre el candidato

[probar_paso_3_atraque.py](probar_paso_3_atraque.py) ejecuta las funciones reales del Lua en memoria con stubs de dibujo y entradas controladas. El control positivo de la cara completa y el escáner geométrico sin ruido pasaron. Se rechazaron observaciones vacías, de siete puntos, no finitas y dos parciales de 100 y 50 mm. Se verificó que no se reanclara la odometría en los casos parciales; la prueba de iteraciones agotadas bloqueó. Son pruebas aisladas, no un ensayo continuo de colisión ni una prueba física.

**Control adverso que no pasa la finalidad deseada:** una franja sintética de 190 mm fue aceptada y el controlador declaró `llegado` pese a una base 5 mm desplazada lateralmente. La aserción del script conserva este comportamiento como evidencia de la limitación, no como aceptación del producto. Con estos datos el ancho es condición necesaria y un filtro para oclusiones grandes; **no demuestra visibilidad completa ni precisión lateral de 2 mm**. Si la oclusión y el ruido producen una anchura aceptada, o una cara distinta parece válida, el candidato todavía puede fallar.

## Ensayos integrados CoppeliaSim y ROS 2

En los ensayos de pérdida y parcial se usó dominio local aislado 171 y pantalla virtual. La planta se copió por ensayo y se inyectó la condición de escaneo durante `dock_medir`; el nodo de prueba representó al coordinador, mantuvo heartbeat y solicitó A. No se usó el panel ni la misión completa. Los bags de las cuatro pruebas siguientes pasaron `PRAGMA quick_check` en una copia temporal.

| Ensayo | Resultado |
|---|---|
| [Primer intento parcial](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_021844_rTvhwq/) | `codigo_prueba=1`. El recorte generó tan pocos puntos que se informó `docking_sin_referencia`; no probó la rama específica de parcial. Se conservó el resultado. |
| [Media cara visible](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_021945_Hr28F2/) | `codigo_prueba=0`; se observó un escaneo reducido, `error,docking_referencia_lateral_insuficiente,A` y consigna autorizada cero, sin llegada durante los dos segundos observados. |
| [Escaneo ausente](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso3_perdida_20261211_022014_zQ2yLK/) | `codigo_prueba=0`; tras recibir primero escaneos con puntos, se observó uno vacío, `error,docking_sin_referencia,A` y consigna cero, sin llegada durante los dos segundos observados. |

Los CSV y bags demuestran estos casos inyectados, no la reacción a toda oclusión posible. El lanzador de pruebas y el cliente son [ensayar_perdida_atraque_ros.sh](ensayar_perdida_atraque_ros.sh) y [probar_perdida_atraque_ros.py](probar_perdida_atraque_ros.py).

### Dos misiones nominales con el candidato

Se ejecutó dos veces la misión con el panel PyQt fuera de pantalla y el coordinador real; ambos bags se cerraron y su SQLite pasó comprobación de integridad. El manifiesto de cada ensayo identifica el Lua candidato por el hash indicado arriba, aunque durante la ejecución se encontraba temporalmente en la ruta activa.

1. [Primera nominal](../version_robot_sim_h03/robot_sim/ensayos_experimentales/ros_20261211_022051_gcZRjz/): llegó a A, pero terminó `FALLO` por `agarre_fuera_tolerancia`. La FK reconstruida a partir del CSV da TCP `(1,264965005; 0,297556848; 0,100000375)` m con eje de tubo en `(1,265; 0,300)` m: diferencia horizontal aproximada **2,443 mm**, frente al límite de 2 mm.
2. [Segunda nominal](../version_robot_sim_h03/robot_sim/ensayos_experimentales/ros_20261211_022202_fTgEQx/): llegó a A y B, tomó y transportó el tubo, pero terminó `FALLO` por error de colocación de **2,040 mm**, frente al límite de 2 mm.

Ninguna misión nominal completó la entrega en estas dos pruebas. Cuando el filtro acepta una cara, el candidato no altera el cálculo de la corrección, por lo que no se puede atribuir el fallo exclusivamente al nuevo filtro. Las observaciones estáticas con ruido muestran variación suficiente para que la estimación pueda influir, pero estas dos corridas no prueban la causa primera. No se cambió el umbral de 2 mm ni se repitió hasta obtener un éxito.

## Pendiente antes de integración y comprobación visual

Diseñar una referencia lateral que identifique y compruebe de forma explícita los bordes, o represente como insuficiente la observabilidad cuando no pueda identificarlos; cuantificar la incertidumbre y validar la identidad de la cara. Examinar cómo el ruido y el reanclaje afectan la precisión requerida, manteniendo las tolerancias actuales. Volver a probar referencia completa, parcial grande y pequeña, sin referencia, no convergencia y misiones nominales integradas antes de promover una versión.

No se debe pedir a Royer una prueba visual del candidato hasta contar con una versión que pase las verificaciones integradas necesarias. Los ensayos no validan fuerza de agarre, colisiones continuas, hardware ni todas las condiciones posibles de percepción.
