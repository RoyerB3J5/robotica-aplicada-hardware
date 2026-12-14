# Hito 03 · Paso 3 — Pinza y tubo en simulación

**Estado al 29 de noviembre de 2026: paso 3 completado.** Se añadió `Preparar toma`, que calcula una pose alcanzable con la posición actual del chasis y del tubo y lleva el brazo primero a aproximación y luego a toma. Las simulaciones aisladas A y B completaron la secuencia, el panel pasó su prueba sintética y Royer confirmó que el resultado está listo para continuar. Esto no valida navegación completa A→B ni agarre físico.

## Alcance y decisiones

- La escena de ensayo del Hito 03 se activa explícitamente sobre el banco base: `RA_PINZA_H03=1`. Mantiene las estaciones y el tubo provisionales del paso 1. Es un modo diferente de los bancos históricos. Las estaciones nuevas participan en el LiDAR virtual; el tubo marcador se excluye de su colección. No se ha contrastado la percepción del LiDAR en este modo.
- La pinza recibe exclusivamente órdenes `abrir` y `cerrar`: no se implementó un PID propio para la pinza. Se usan motores de posición del simulador, con objetivos A/B opuestos: abierto −35°/+35°; cerrado −12°/+12°. Son valores nominales simulados, no calibración de servos.
- La sujeción es **por evento**: al cerrar, si se cumplen distancia y orientación simuladas, el tubo se une jerárquicamente al TCP sin cambiar su pose y lo sigue. No se simulan fuerza, fricción, contacto con los dedos, caída ni fluido. Un tubo separado permanece estático aunque se libere fuera de la mesa. La tapa azul es solo un marcador visual del extremo superior.
- El chequeo de toma usa tolerancia provisional de 10 mm respecto al centro previsto y hasta 15° de orientación respecto al eje apropiado; rechaza una toma fuera de rango. El cierre se confirma únicamente cuando las juntas de pinza alcanzan y estabilizan sus objetivos.
- `Preparar toma` calcula cinemática inversa descendente desde las transformaciones actuales del chasis y del tubo. Mueve las cuatro articulaciones de forma sincronizada a una aproximación 20 mm sobre la toma y después desciende al objetivo. Se mantienen límites articulares de ±1,5708 rad, base detenida, brazo estable, pinza abierta, tubo libre y telemetría cero reciente. Si la pose no es alcanzable, hay inclinación, se pierde el interbloqueo o se detecta una colisión con estaciones, el movimiento se detiene y publica el motivo. La pose no desplaza la base: si el tubo está fuera del alcance del brazo, hay que acercar el carro manualmente y volver a solicitarla.
- La detección continua bloquea colisiones del brazo con ambas estaciones y de cualquier parte distinta de los dedos con el tubo. Se permite exclusivamente el contacto de `dedo_A`/`dedo_B` con el tubo objetivo durante la aproximación, porque la sujeción del Hito 03 es por evento y no simula fuerzas. El cierre aún requiere cumplir la tolerancia estricta de posición/orientación de `graspGeometry`; esta excepción no declara validado el contacto visual ni la malla física.
- En la revisión visual, la pose nominal que se había indicado dejó la pinza al costado del tubo. Royer la ajustó manualmente; la captura muestra aproximadamente q1=0.16, q2=0.50, q3=1.57 y q4=1.10 rad y el panel reporta `cerrada/sujeto`. Sin embargo, repetir solo esos ángulos con la base en el origen del banco no pasó el chequeo de toma: el TCP queda fuera de tolerancia. La sesión visual incluía una pose de base no registrada, por eso aún no es una configuración reproducible. q3 está casi en su límite; no se debe forzar ni declarar validada la trayectoria por esta observación. [Intento en base inicial](evidencias_hito_03/paso_3_pose_captura_base_inicial.txt).
- La fase `lista` después de cerrar significa que no hay una elevación/bajada activa; por sí sola no indica fallo de agarre. Con la versión anterior, los ángulos de la captura no coincidían con la pose fija de toma (tolerancia ±1.5°), por lo que una orden de elevación en esa postura se rechazaba como `posicion_inicial` y permanecía en `lista`.
- En la revisión visual posterior de A, el panel mostró `Pinza: abierta · Tubo: fallo · Estado: fuera rango`, con q aproximadas `[0.120, 0.609, 1.250, 1.200]` rad y el tubo en `[0.190, -0.009, 0.124]` m. La vista mostraba la pinza al costado; el agarre no se confirmó y no se intentó elevar. [Reporte de revisión](evidencias_hito_03/paso_3_revision_visual_2026-11-29.txt).
- Al abrir con tubo sujeto se libera; se comunica `entregado` solo cuando el centro está en B dentro de ±40 mm en X/Y, ±5 mm en Z y verticalidad 15°. La tolerancia vertical es geométrica: no prueba contacto físico ni estabilidad sobre la estación. Una liberación en otro lugar queda en estado `fallo/fuera_zona`.
- Al confirmar un cierre válido, el controlador guarda q2–q4 medidos como pose de toma de ese ensayo. `elevar` interpola desde esa captura hasta la postura fija de viaje `[35.435898°, 70.361774°, 74.202327°]`; `bajar` parte de viaje y regresa a la misma captura. Esto permite probar una pose ajustada manualmente sin aceptar cualquier postura al pulsar el botón. Se mantiene la comprobación de tubo vertical y el límite de inclinación de 8° durante todo el movimiento. El movimiento usa referencias del controlador nativo del simulador; no es un PID programado para la pinza. El descenso requiere estar cerca de B; el recorrido A → B se realizará en el paso 4.
- Con el tubo sujeto se bloquean mandos individuales del brazo y la base solo se habilita con postura de viaje confirmada y tubo vertical. Para mover el brazo se exige base parada. La transición requiere velocidad cero periódica, supervisa una inclinación máxima provisional de 8°, tolerancia de 1.5° y cinco muestras de estabilidad. Ante pérdida de ceros, inclinación, pausa, timeout o PARAR se retienen posiciones y se conserva el tubo sujeto. Si queda lejos de ambas poses extremas no hay recuperación automática: detener la prueba y reiniciar desde escena limpia, registrando lo sucedido.
- `PARAR` o la barra espaciadora envían cero a la base y solicitan la interrupción de pinza/elevación. No se ha validado una parada de emergencia física; el panel opera solo sobre `/ra_sim`.

## Interfaz ROS y archivos

- `/ra_sim/garra_cmd`, `std_msgs/String`: `abrir` o `cerrar`.
- `/ra_sim/garra_estado`, `std_msgs/String`: `seg,nanoseg,disponible,posicion,objeto,razon`; estados de pinza `abierta`, `cerrada`, `moviendo`, `detenida`; tubo `libre`, `sujeto`, `entregado`, `fallo`.
- `/ra_sim/tubo_movimiento_cmd`, `std_msgs/String`: `elevar`, `bajar` o `detener`.
- `/ra_sim/tubo_movimiento_estado`, `std_msgs/String`: `seg,nanoseg,fase,razon`; las fases incluyen `lista`, `elevando`, `viaje`, `bajando`, `toma` y `error`.
- `/ra_sim/tubo_pose`, `std_msgs/String`: `seg,nanoseg,x,y,z,cos_inclinacion` en el marco mundo del simulador, metros. Es telemetría simulada, no medición física.
- `/ra_sim/toma_cmd`, `std_msgs/String`: `preparar` o `cancelar`.
- `/ra_sim/toma_estado`, `std_msgs/String`: `seg,nanoseg,fase,motivo`; fases principales `inactiva`, `aproximando`, `descendiendo`, `listo`, `cancelada` y `error`.
- `/ra_sim/toma_objetivo`, `std_msgs/String`: marca de tiempo y cuatro objetivos articulares de aproximación seguidos de cuatro objetivos de toma, en radianes.
- Implementación de escena: `hito_02/escena.lua`; controlador: `hito_02/base/control.lua`; interfaz: `hito_02/base/panel/panel.py`. La escena y el panel se arrancan con `hito_03/ejecutar_pinza.sh` y `hito_03/panel_pinza.sh`. El panel registra también estados y pose del tubo en el CSV de sesión.

## Comprobaciones realizadas

1. Panel sin ventana, con `QT_QPA_PLATFORM=offscreen` y `/usr/bin/python3 probar_brazo.py` después de cargar ROS 2: pasó. Comprueba interbloqueos de juntas/base, bloqueo con tubo sujeto y habilitación de elevación/viaje. La prueba existente de teclado también pasó. Son pruebas sintéticas; no validan CoppeliaSim.
2. Simulación aislada A con la nueva cinemática inversa: abrió la pinza, rechazó un cierre fuera de rango, alcanzó las fases `aproximando` → `descendiendo` → `listo`, tomó, elevó a `viaje`, avanzó más de 15 mm con el tubo vertical y rechazó liberar fuera de B. [Registro IK A](evidencias_hito_03/paso_3_ik_a_2026-11-29.txt).
3. Simulación aislada B con la nueva cinemática inversa: alcanzó las mismas fases, tomó, elevó, avanzó, bajó a `toma` y confirmó `entregado`. Empieza en B y **no demuestra el transporte completo A → B**. [Registro IK B](evidencias_hito_03/paso_3_ik_b_2026-11-29.txt).
4. Sintaxis Python de panel y probador, más prueba sintética del panel, pasaron. La prueba sintética no valida geometría de CoppeliaSim.
5. Se identificó que el guard de colisión encontraba contacto entre un dedo abierto y el tubo durante la aproximación. El control ahora permite solo ese par de contacto con el objeto objetivo; las colisiones con estaciones y con otros enlaces siguen deteniendo la secuencia. La geometría de agarre final conserva 10 mm/15°. Este comportamiento requiere confirmación visual.
6. Se conserva como antecedente la prueba manual antigua con q1=.16, q2=.50, q3=1.57, q4=1.10 rad en el origen: falló `fuera_rango` porque esa pose dependía de una posición de base no registrada. [Registro](evidencias_hito_03/paso_3_pose_captura_base_inicial.txt). También se conserva una interrupción anterior del elevador, no reproducida en las corridas nuevas. [Registro](evidencias_hito_03/paso_3_interrupcion_a.txt).

Para repetir el ensayo automático aislado, cerrar CoppeliaSim y ejecutar `bash verificar_pinza.sh A` o `bash verificar_pinza.sh B` desde `hito_03`. El script arranca su propio simulador, usa ROS_DOMAIN_ID 119 y guarda trazas en `/tmp`. El probador ahora usa `Preparar toma` por ROS, en lugar de imponer una pose articular fija. No es una prueba física ni sustituye la revisión visual.

## Revisión visual para Royer

Cierra antes las instancias anteriores de CoppeliaSim y panel. En terminal 1:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_03
bash ejecutar_pinza.sh A
```

En terminal 2:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_03
bash panel_pinza.sh
```

1. Esperar `Conectado`, comprobar que la pinza muestra datos y pulsar **Abrir**.
2. Con la base detenida y el tubo libre, pulsar **Preparar toma**. Esperar que el estado llegue a `listo`. Si el panel informa `fuera alcance`, acercar manualmente la base a la estación, detenerla y volver a intentarlo.
3. Confirmar visualmente que la pinza desciende desde arriba y que el tubo queda entre los dedos sin que el brazo toque una estación. Pulsar **Cerrar** y comprobar `cerrada · sujeto`.
4. Pulsar **Elevar tubo**. Debe cambiar a `elevando` y luego `viaje`, elevar el tubo y mantener la tapa azul arriba. Si falla, anotar el motivo exacto de `Preparación de toma`, `Pinza` y `Movimiento del tubo`.
5. La entrega local en B ya pasó en la simulación aislada; no hace falta repetirla visualmente para esta comprobación mínima. El ciclo de navegación real A→B corresponde a otro paso.

## Pendiente

El paso 3 queda cerrado con las comprobaciones automáticas A/B y la confirmación de Royer. Siguen fuera de este paso el recorrido completo A→B, dimensiones definitivas, tolerancias acordadas, colisiones completas/autocolisiones, validación de LiDAR, coordinación de misión y pruebas físicas. Las estaciones y el tubo conservan dimensiones provisionales del paso 1.
