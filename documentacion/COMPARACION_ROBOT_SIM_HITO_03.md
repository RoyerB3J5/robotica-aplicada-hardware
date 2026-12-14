# Comparación de `robot_sim` con el Hito 03

Revisión del 1 de diciembre de 2026 a partir del código y de los CSV incluidos. Los resultados de `robot_sim` se presentan como resultados registrados por ese proyecto; no se ha repetido su ejecución en esta revisión.

## Escenario y robot

`robot_sim/carro_mision_obstaculo.lua` construye la escena con mallas STL. El área mide 1,40 × 0,90 m. La estación A tiene la cara en (1,30; 0,30) m, normal 180°; B en (0,80; 0,80) m, normal −90°. Cada tablero mide 0,20 × 0,08 × 0,12 m y tiene una gradilla delante. El tubo tiene 13 mm de diámetro y 100 mm de alto. El obstáculo nominal mide 0,08 × 0,10 × 0,15 m y está en (0,65; 0,31) m. La distancia objetivo del centro del robot al tablero es 0,19 m.

En el H03 activo las estaciones son distintas y más cercanas; el tubo mide 16 × 89 mm. La base es provisional, con ruedas de radio 30 mm y vía 165 mm, frente a 38,6 y 195,6 mm en `robot_sim`. Las coordenadas de ejes, posturas cero, referencias de TCP y límites usados por los dos códigos difieren. En particular, el URDF activo suma 437,6 mm en su postura cero, mientras que `robot_sim` define sus ejes y TCP a partir de su montaje STEP. No se deben copiar sus poses articulares, offsets ni distancias de agarre sin reconstruir y comprobar los marcos.

**Aclaración:** la diferencia de coordenadas y posturas cero no prueba que se trate de dos brazos físicos distintos. Las distancias entre ejes de hombro-codo y codo-muñeca coinciden: 110 y 100 mm. Las direcciones paralelas de esos ejes se expresan a 30° del marco del carro en `robot_sim`, frente al eje Y en la postura cero del URDF; esto puede incluir una diferencia de orientación inicial. Tampoco debe interpretarse como separación física el desplazamiento de los puntos q2 de referencia en X/Y: está a lo largo de su eje. Lo confirmado es que las parametrizaciones y los montajes simulados no se pueden intercambiar directamente; la equivalencia del mecanismo completo queda por comprobar mediante una transformación de marcos y posturas.

## Movimiento y dinámica

`robot_sim` integra numéricamente velocidades para calcular `real` y `odo`; mueve la raíz con `sim.setObjectPosition` y `sim.setObjectOrientation`, y anima las ruedas. Sus mallas se importan estáticas y no respondables. Esto es una simulación cinemática con una relación de deslizamiento parametrizada, no una prueba del contacto físico rueda-suelo. En cambio, el H03 da velocidades objetivo a juntas dinámicas y obtiene pose y velocidad de CoppeliaSim. Por eso el reposo estable de la primera implementación no identifica ni corrige directamente la deriva dinámica observada en la segunda.

## Navegación, sensores y recorrido

El controlador de `robot_sim` separa giro hacia el objetivo, avance y orientación final; limita aceleración y permite reversa en las maniobras cortas. Llega a una pose previa y, tras despejar y medir, realiza la aproximación final. El recorrido se puede usar como referencia para rediseñar el H03, pero las distancias de giro y despeje deben ajustarse al robot y obstáculos realmente activos. La oscilación observada en H03 requiere comprobar la respuesta con su dinámica; copiar ganancias no garantiza convergencia.

El LiDAR de `robot_sim` es un cálculo geométrico propio contra polígonos conocidos, con ruido y una detección simplificada de tubo; no es el sensor de rayos de la escena H03 ni el D500 físico. Implementa ajuste de recta para estimar la estación, un atraque iterativo y desvío de obstáculos; el README advierte que no comprueba obstáculos detrás al retroceder y que el planificador se limita con obstáculos próximos. Son referencias para una integración posterior, no prueba de navegación segura con LiDAR en el H03 actual.

## Brazo y agarre

La secuencia útil de `robot_sim` es: abrir; ir a un punto alto y ligeramente retrasado; avanzar por un tramo cartesiano hasta encima del tubo; bajar verticalmente; cerrar; sujetar; subir; volver al punto de paso y a transporte. Emplea interpolación quíntica y una IK numérica con varias semillas. El H03 ya calcula diez puntos de descenso vertical, pero interpola directamente las articulaciones para llegar a la aproximación y para elevar el tubo hacia transporte; no ejecuta aún toda esa secuencia cartesiana. Adaptar la estructura de referencia al brazo actual exige calcular de nuevo los puntos con su TCP y límites, y comprobar el recorrido completo y sus colisiones. La IK de referencia devuelve la última pose si no encuentra solución; por tanto su comprobación previa `if not qv` no detecta ese fallo. El agarre es por evento y la suelta ajusta la altura y orientación del tubo; no prueba contacto ni agarre físico.

## Evidencias y alcance

El README de `robot_sim` informa 30/30 misiones en su ensayo de referencia y los CSV incluidos registran agarre y colocación, además de errores de atraque. Estos datos corresponden al modelo cinemático, su escenario y sus supuestos; no validan la implementación integrada H03, ROS, el control dinámico ni el hardware. La columna `real` del CSV es la pose integrada del modelo de referencia, no una medición física.

En el CSV incluido, el obstáculo se detecta en t=1,10 s, el agarre se registra en t=64,60 s y la suelta en t=111,80 s; tras el retroceso, el paso finaliza en t=122,50 s simulados. El archivo Monte Carlo contiene 30 filas con `fin=True` y `aviso=False`. La correspondencia exacta de esos archivos con la versión de código actual no se puede demostrar sin hashes o repetir el ensayo. Además, el código de docking pasa a pausa si no detecta la estación y acepta continuar al alcanzar el máximo de iteraciones; estos caminos deben tratarse explícitamente como fallos antes de adoptar ese comportamiento.

## Traslado propuesto

1. Acordar cuál brazo y base son la geometría principal. Conservar el modelo 437,6 mm ya acordado hasta que el usuario decida cambiarlo.
2. Reproducir el escenario de `robot_sim` como configuración independiente y medible; adaptar posiciones, holguras y marcadores al modelo elegido, sin sustituir silenciosamente el banco existente.
3. Adaptar la secuencia con punto alto y retirada cartesiana; exigir éxito explícito de IK y verificar límites y colisiones en toda la trayectoria, incluida la aproximación inicial.
4. Evaluar navegación por etapas y reversa en el banco dinámico con ensayos aislados de reposo, avance, giro y llegada, manteniendo las paradas y vigilancias. No atribuir una mejora a la referencia hasta medirla.
5. Considerar docking y obstáculos como integración adicional, con sensores, marcos, geometría y pruebas propios. Cerrar finalmente dos ciclos con registros y revisión visual.
