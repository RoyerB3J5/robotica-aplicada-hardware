# Paso 4: holgura y comparación de misión simulada

**Fecha:** 12 de diciembre de 2026. **Estado: listo para continuar por decisión de Royer**, con los límites indicados. Se revisó la holgura frente a las gradillas y se ejecutó una pareja nominal con odometría y con odometría más atraque. El resultado de una condición puede ser un fallo: no se modifica la escena ni la tolerancia para forzar que ambas completen. Una pareja no demuestra repetibilidad estadística. Base, definiciones y protocolo: [paso 4](PASO_4_PROTOCOLO_Y_PILOTO_2026-12-11.md).

## Cómo se preparó el ensayo

Cada corrida parte de una escena nueva, con semilla 7, obstáculo y robot nominales, ROS 2 Humble, dominio 175 aislado, planta basada en el candidato de bordes y el coordinador H03. Para que la meta sea equivalente, la rama de odometría apunta a la pose final nominal de cada estación y no hace atraque ni reanclaje; conserva el LiDAR para esquivar el obstáculo. La otra usa la pose previa y el atraque. Ambas copias experimentales incorporan el control de reposo descrito en el protocolo; el candidato visual original no cambió.

Se habilitó el ritmo real **antes** de comenzar la simulación (`PASO4_TIEMPO_REAL=true`) y se conservaron los plazos originales del sistema. Se utilizó CoppeliaSim sin ventana y un nodo ROS que inicia la misión; no se usó el panel visual. Todos los registros se guardan en carpetas diferentes con copia de las variantes y hashes de componentes y mallas. Los cuatro bags principales de abajo pasaron `PRAGMA quick_check` y tienen estado de misión, tiempo de simulación, odometría y `/joint_states`. El análisis emplea la primera muestra CSV de fase `llegado` para cada estación; en todas las llegadas tabuladas `v=w=0` a la precisión registrada. La referencia `real` es interna al modelo cinemático, no una medición externa.

## Holgura frente a la gradilla

Se usó un monitor de `sim.checkCollision` en copias experimentales: consulta cada 0,1 s simulados cinco piezas de la base —chasis y cuatro ruedas— contra las gradillas A y B. Antes de ejecutar, una copia de la rueda y la gradilla A pasó un control negativo separadas y otro positivo con intersección. Las consultas son discretas y solo cubren esos pares: no inspeccionan el brazo, tubo, tablero, obstáculos ni intervalos entre muestras; tampoco miden profundidad de penetración.

- En la [misión por odometría con monitor](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_mision_odometria_20261212_000523_cuWViJ/) se registraron **100 consultas positivas**, correspondientes a 39 muestras de rueda delantera izquierda, 35 de chasis y 26 de rueda delantera derecha contra la gradilla A. La primera fue en `t_sim=26,8 s`, durante navegación; varias consultas pueden corresponder a una misma intersección prolongada. La base no tiene holgura positiva en esas muestras. El modelo es cinemático y sus objetos no son respondables, por lo que esta detección no implica que el simulador frene el robot físicamente.
- En la [misión con atraque y monitor](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_mision_atraque_20261212_000615_HhBDrp/) no hubo positivas entre **11.930 consultas de esos pares**. No equivale a ausencia general o continua de colisiones. Este ensayo se interrumpió al iniciar la entrega, por lo que no cubre una entrega completa.

Estas mediciones corresponden a las ejecuciones instrumentadas; no se debe afirmar que se midieron las mismas intersecciones en las ejecuciones sin monitor. Para el piloto anterior se comprobó además que, en su pose final registrada, una inspección preliminar de la geometría de la rueda sugería intersección; no se usó esa aproximación como prueba definitiva porque en el piloto no se había conservado el giro preciso de rueda.

## Pareja nominal sin monitor

Se repitió cada condición sin las consultas de colisión para no añadir la carga del monitor durante la misión. El orden fue atraque y después odometría. Misma semilla inicial no significa idéntica secuencia de ruido: cada trayectoria puede consumir diferente número de escaneos aleatorios.

| Resultado | [Odometría](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_mision_odometria_20261212_001153_7bj3e3/) | [Odometría + atraque](../version_robot_sim_h03/robot_sim/ensayos_experimentales/paso4_mision_atraque_20261212_000919_bBD1Yu/) |
|---|---:|---:|
| A, error longitudinal / lateral | +35,55 / +41,86 mm | −1,73 / −0,46 mm |
| A, error planar / angular | 54,92 mm / +2,684° | 1,79 mm / −0,297° |
| Toma en A | Rechazada: `agarre_fuera_tolerancia` | Tubo sujeto |
| B, error longitudinal / lateral | No llegó a B | −2,98 / −0,01 mm |
| B, error planar / angular | No disponible | 2,98 mm / +0,291° |
| Resultado de misión | `FALLO` en el cierre de pinza | `FINALIZADO,entregado` |
| Tiempo de misión | Incompleta | 123,35 s de simulación |

En la corrida con atraque, la última posición publicada del tubo fue `(0,799987065; 0,765009994; 0,070000213)` m, a unos **0,016 mm en el plano** del centro nominal de B `(0,800; 0,765)` m. La sujeción y entrega son por evento; esto no prueba contacto físico, apoyo ni fuerza. El tiempo se calculó entre la primera muestra de `PREPARACION,abrir` y `FINALIZADO,entregado`, asociadas a `/ra_sim/sim_time` con desfases de marca de 6 y 1 ms en ese bag. No se compara una duración completa con odometría, ya que esa misión terminó en fallo.

El rechazo por tolerancia se registró en `TOMA,cerrar`; no se diagnosticó cuál componente geométrica concreta causó ese rechazo. El resultado no permite medir B ni el error de colocación para odometría, y no se deben presentar como cero ni omitir el fallo. Tampoco se debe concluir que el atraque funciona en toda oclusión o que siempre alcanzará esas precisiones.

## Intentos con monitor y límites de telemetría

La ejecución con monitor y odometría llegó a A pero terminó en `FALLO,telemetria_ausente` durante `TOMA,aproximar`. La de atraque y monitor llegó a A y B, tomó el tubo y pasó a `ENTREGA,bajar`, pero el mux publicó `DETENIDO,simulacion_o_telemetria_ausente` y la misión `FALLO,modo_perdido`. Con el monitor desactivado, el atraque completó y la odometría alcanzó el rechazo de agarre. Los resultados son compatibles con que la instrumentación afecte el ritmo, pero **no prueban su causalidad**: hay que medir las interrupciones antes de atribuirlas a una causa. No se relajaron vigilancias ni se descartaron esos intentos.

Se conservaron también intentos de arranque sin telemetría, un intento sin ritmo real y su fallo, y el diagnóstico en que el control positivo inicial del monitor falló. El monitor definitivo solo produjo resultados tras superar los controles positivo y negativo. En modo sin interfaz se mantuvo abierta la entrada del simulador para evitar su salida al recibir fin de entrada; los ensayos se ejecutaron sin modificar la configuración gráfica del usuario.

## Reproducir

Desde la raíz del proyecto, en Ubuntu/WSL y sin otro CoppeliaSim abierto:

```bash
# Una corrida instrumentada; registra contactos base–gradillas
bash documentacion/ensayar_paso_4_mision.sh odometria

# Una corrida de misión sin consultas de contacto
RA_PASO4_MONITOR=0 bash documentacion/ensayar_paso_4_mision.sh atraque

# Leer los directorios que muestra REGISTROS=
python3 documentacion/analizar_paso_4_misiones.py RUTA_ODOMETRIA RUTA_ATRAQUE
```

Un `codigo_sonda=0` en `resultado.txt` indica que la sonda observó un estado terminal; hay que leer `RESULTADO` en `prueba.log` para distinguir `FINALIZADO` de `FALLO`. La comparación nominal solicitada queda realizada con estas dos ejecuciones y sus fallos documentados; no es una campaña repetida. No se requiere una nueva comprobación visual para establecer los resultados anteriores. La variante de reposo sigue siendo experimental, y queda pendiente decidir repeticiones y atender las interrupciones de telemetría antes de afirmar repetibilidad.
