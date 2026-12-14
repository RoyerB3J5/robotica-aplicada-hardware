# Simulación etapa 5 en CoppeliaSim 4.1: misión con un obstáculo en el camino

Es la misma misión de la etapa 4: ir a A, hacer el docking, coger el tubo con el brazo de acople directo, ir a B, hacer el docking y dejarlo. La diferencia es que entre el inicio y A hay una **caja que el robot no conoce**. El robot la detecta con el LiDAR, se detiene, la mide, decide por qué lado rodearla y retoma la ruta.

## 1. Cómo esquiva el obstáculo

| Paso | Qué hace el robot | Variable |
|---|---|---|
| 1. Vigilar | Mientras avanza, toma un barrido del LiDAR cada 0,1 s (10 Hz) y mira un **pasillo** de ±15 cm delante de él. Se fija solo en puntos **antes de la meta** y **fuera de las estaciones**: las estaciones están en su mapa, así que no son obstáculos. | `PASILLO`, `D_DETECCION` |
| 2. Detenerse | Si hay 3 puntos o más a menos de 30 cm de su centro, frena. Con 0,12 m/s y 0,25 m/s² recorre unos 3 cm, así que se detiene con el frente a ~15 cm del obstáculo. | `D_DETECCION = 0.30` |
| 3. Medir | Parado, junta 5 barridos. Agrupa los puntos empezando por el más cercano y sumando los vecinos a menos de 6 cm. Así obtiene el **ancho** del obstáculo y la **distancia a su cara**. El LiDAR solo ve la cara de adelante, por eso se supone una profundidad de 10 cm. | `PROF_SUPUESTA` |
| 4. Elegir el lado | Calcula dos desvíos, por la izquierda y por la derecha. Cada uno deja libre el radio del carro más una holgura (17 + 3 cm). Descarta el que saca al robot del área de 140 × 90 cm y, si ambos caben, elige el más corto. | `R_ROBOT`, `MARGEN`, `AREA` |
| 5. Rodear | Sigue 2 puntos de paso: (1) se aparta de lado; (2) avanza en paralelo hasta pasar el obstáculo. En el punto 2 gira en el sitio, así que ese punto se aleja hasta quedar a más de 24 cm de cualquier estación. Después va a la pose de llegada, que está 10 cm antes del docking, y ahí puede girar sin tocar la gradilla. | `R_ROBOT`, `MARGEN` |
| 6. Retomar | Vuelve a la meta original. La vigilancia sigue activa: si el obstáculo era más profundo de lo supuesto, lo vuelve a detectar y planifica otro desvío. | — |

Después todo sigue igual que en la etapa 4. El robot llega a cada estación a una pose 10 cm antes de la de docking. El docking con el LiDAR hace el último tramo y corrige también el error de odometría del desvío: el robot llega con 6–7 cm de error y el docking lo deja en ~3 mm.

El robot planifica en **su propia odometría**. Por eso, en la figura, el rectángulo rosa del obstáculo estimado aparece corrido unos 2 cm del real: es el error de odometría que el robot lleva en ese momento. El desvío igual es correcto, porque el obstáculo se midió desde el mismo marco con el que el robot se mueve.

## 2. Pasos

1. Copia el contenido del zip en `C:\robot_sim\`. Las mallas son las mismas de la etapa 4.
2. En la escena de siempre, deja en el child script del dummy `Control` solo esta línea:
   ```lua
   dofile('C:/robot_sim/carro_mision_obstaculo.lua')
   ```
3. Presiona ▶. Aparece `Obstaculo_1`, una caja gris de 8 × 10 × 15 cm en (0,65; 0,31). El robot ahora arranca en (0,20; 0,30), 10 cm más atrás que antes, para que haya distancia hasta el obstáculo.
4. Mensajes esperados:
   ```
   Obstaculo en el camino a 0.30 m del centro del robot: se detiene para medirlo
   Obstaculo medido (185 puntos): cara a 0.27 m, ancho visto 0.10 m. Se rodea por la izquierda
       (el otro lado se sale del area), 3 puntos de paso
   Llegada por odometria a A: error adelante -61.2 mm, lateral 33.5 mm, angulo 2.57 deg
   Docking A listo en 2 correcciones: error adelante -2.3 mm, lateral 1.2 mm, ...
   Tubo sujeto en A: ... = 1.0 mm
   Docking B listo en 1 correcciones: ...
   Tubo dejado en B: error respecto al eje del agujero = 2.5 mm
   ```
5. En la escena verás:
   - la ruta del desvío, en celeste;
   - el obstáculo estimado, en rosa, a la altura de su cara superior;
   - los puntos del LiDAR, en magenta.
6. Para la figura: `python graficar_mision.py C:/robot_sim/` → `mision_resumen.png`. Además de lo de la etapa 4, muestra el obstáculo real, el estimado y los puntos de paso (los datos salen de `resumen_obstaculos.csv`).

## 3. Resultados de referencia

**Caso base, 30 corridas con distinto ruido del LiDAR (versión corregida):**

| Medida | Resultado |
|---|---|
| Misión completa | 30 de 30 (Lua 5.1 y 5.4), ~115 s |
| Distancia mínima del carro al obstáculo | ≥ 35 mm |
| Distancia mínima del carro a la gradilla A / B | ≥ 20,9 / 21,0 mm (nunca la toca) |
| Docking A / B (media; máx.) | 2,6 mm; 4,0 mm / 2,2 mm; 4,2 mm |
| Agarre / colocación (media; máx.) | 1,2 mm; 3,4 mm / 1,8 mm; 4,2 mm |

**Otras posiciones y tamaños del obstáculo (primera versión, antes de la corrección de la llegada; todas completaron la misión):**

| Centro (m) | Lados (m) | Holgura mínima | Dónde ocurre |
|---|---|---|---|
| (0,65; 0,31) | 0,08 × 0,10 | 68 mm | En la maniobra de docking de B |
| (0,60; 0,25) | 0,10 × 0,10 | 78 mm | Durante el desvío |
| (0,70; 0,36) | 0,06 × 0,06 | 31 mm | En la maniobra de docking de B (retrocede hacia el obstáculo) |
| (0,62; 0,30) | 0,08 × 0,18 | 44 mm | En la maniobra de docking de B |
| (0,66; 0,33) | 0,12 × 0,12 | 35 mm | En la maniobra de docking de B |

En todos los casos se rodeó por la izquierda: por la derecha el carro se salía del área.

**Limitación:** el LiDAR solo vigila hacia adelante. Cuando el robot **retrocede** (en el docking o tras usar el brazo), no revisa lo que tiene detrás. Además, la base del brazo tapa el LiDAR hacia atrás. Por eso la holgura más chica aparece en la maniobra de B y no durante el desvío.

## 4. Qué pueden variar

| Variable | Efecto |
|---|---|
| `OBSTACULOS` | Posición, tamaño, alto y giro. Deben medir más de 8,9 cm de alto o el LiDAR no los ve. |
| `D_DETECCION`, `PASILLO` | A qué distancia y en qué ancho se vigila |
| `R_ROBOT`, `MARGEN` | Qué tan lejos pasa del obstáculo |
| `PROF_SUPUESTA` | Profundidad que se supone. Si es corta, el robot vuelve a detectar el obstáculo al regresar a la ruta y hace un segundo desvío. |
| `INICIO`, `ERROR_INICIO` | Pose inicial y su error real |

Si ningún lado cabe en el área, el robot avisa `no hay por donde rodear el obstaculo` y se queda quieto.

**Probado con un obstáculo por tramo.** Con dos cajas muy juntas en el mismo tramo, por ejemplo una en (0,55; 0,31) y otra justo en la ruta del desvío, en (0,80; 0,56), el planificador simple se confunde y vuelve a desviarse una y otra vez. Para eso está `MAX_DESVIOS = 4`: pasado ese número de desvíos en un mismo tramo, el robot se detiene y avisa. Para varios obstáculos juntos se necesitaría un planificador con mapa de ocupación (por ejemplo A* sobre una grilla), que es otro nivel.
