# Plan de avance – Manipulador móvil de bajo costo (prioridad: ensamble)

> Documento vivo. Cada fase termina **solo** cuando sus pruebas de validación pasan y quedan registradas (ver §5).
> Estado al 2026-11-23. Leyenda: ✅ hecho · 🟡 en curso · ⬜ pendiente.

## 0. Estado actual (punto de partida)

| Frente | Estado | Dónde está |
|---|---|---|
| Modelado MATLAB (carro, brazo, conjunto, misión) | ✅ con supuestos; parámetros del brazo ya sincronizados al CAD | `0_comun/parametros_robot.m`, `ejecutar_todo.m` |
| CAD brazo 4 GDL (acople directo + pot coaxial, rodamiento J0, garra) | ✅ diseño; 🟡 ajustes manuales | `Propuesta_brazo/CAD FIles/Brazo_4GDL/` (`generar_brazo_4gdl.py`) |
| STL / 3MF del brazo | ✅ exportados | `Brazo_4GDL/STL_impresion/` |
| Instructivo de montaje y lista de pernos del brazo | ✅ | `LEEME_montaje.md`, `Lista_pernos.md` |
| CAD carro 4WD (chasis, JGA25-370, ruedas, LiPo) | 🟡 versión V0 en SolidWorks, con el efector antiguo | `CAD/Robot_Movil_V0.SLDASM` |
| Electrónica | ⬜ solo datasheet del multiplexor | `electronica/` |
| ROS 2 (URDF de visualización) | 🟡 URDF básico | `ros2_ws/src/robot_movil_4gdl_description` |
| Gazebo, Inverse Reachability, docking LiDAR | ⬜ | — |

**Incoherencias a resolver en el informe antes de seguir:**
1. El objetivo específico 1 dice *brazo de 3 GDL + gripper*; el brazo real es **4 GDL (J1 cintura, J2 hombro, J3 codo, J4 muñeca) + garra**.
2. El requisito original de 250 mm de alcance vertical ya no aplica (CAD actual: d1+L2+L3+L4 = 436 mm). Hay que reescribir la tabla de requerimientos y **recalcular el vuelco** con el brazo nuevo (`robot_estabilidad`).
3. El informe describe un paralelogramo en el codo; el diseño actual es de **acople directo** (un servo por articulación).

---

## 1. Metodología propuesta

Se sigue un flujo en V: cada nivel de diseño tiene una prueba que lo valida, de la pieza al sistema.

```
Requisitos del sistema ───────────────────────────── Experimentos finales (Obj. 5)
  Diseño del conjunto (carro + brazo) ─────────── Pruebas de integración (F5)
    Diseño de subsistemas (mecánica / electrónica) ── Pruebas de subconjunto (F2–F4)
      Diseño de piezas impresas ───────────────── Pruebas de impresión y ajuste (F1)
```

Orden de trabajo (prioridad al ensamble físico; el software avanza en paralelo solo donde no bloquea):

| Fase | Contenido | Objetivo específico | Prioridad |
|---|---|---|---|
| **F0** | Congelar interfaces y compras | 1 | 🔴 inmediata |
| **F1** | Impresión: calibración, probetas, piezas | 1 | 🔴 |
| **F2** | Ensamble mecánico del brazo | 1 | 🔴 |
| **F3** | Ensamble mecánico del carro + montaje LiDAR | 1 | 🔴 |
| **F4** | Electrónica: potencia, control, sensores | 1 | 🔴 |
| **F5** | Integración física carro + brazo + electrónica | 1 | 🔴 |
| F6 | Firmware de bajo nivel y calibración | 1, 5 | 🟠 |
| F7 | Gemelo digital ROS 2 + Gazebo (con el CAD real) | 2 | 🟠 (en paralelo desde F2) |
| F8 | Inverse Reachability + docking con LiDAR D500 | 3, 4 | 🟢 |
| F9 | Experimentos comparativos (estándar vs. propuesto) | 5 | 🟢 |

---

## 2. Fases de ensamble (F0–F5) con sus pruebas

Cada prueba tiene un código (`IMP-`, `MEC-`, `ELE-`, `INT-`) para referenciarla en el registro y en el informe.
Los criterios marcados *(propuesto)* son metas iniciales: se ajustan con la primera medición, pero se fijan **antes** de medir.

### F0 – Congelar interfaces y compras

| # | Tarea | Entregable |
|---|---|---|
| F0.1 | Definir la interfaz brazo ↔ chasis: base 130×130 mm, patrón de 110 mm, 4×M3, altura del techo del carro | Cota en el CAD del carro |
| F0.2 | Ubicar el LiDAR D500: altura del plano de barrido y zona que tapa el brazo en reposo | Croquis con el ángulo ciego |
| F0.3 | Ubicar batería, placas y canaletas en el chasis; recorrido de cables del brazo por el túnel −Y de la base | Vista del CAD del carro |
| F0.4 | Elegir arquitectura electrónica (ver F4) y cerrar la BOM | `BOM.md` con precios |
| F0.5 | Comprar tornillería (`Lista_pernos.md`), 50 bolas de 6 mm, 4 servos 1.8 N·m, MG90S, pots | Compra recibida |

**Pruebas F0**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| INT-01 | Interferencias estáticas carro + brazo en CAD | Análisis de interferencias en HOME y poses extremas | 0 interferencias |
| INT-02 | Estabilidad al vuelco con el brazo actual | `robot_estabilidad` con masas del CAD y del carro real | Margen ≥ 20 mm en la peor pose de trabajo *(propuesto)* |
| INT-03 | Campo de visión del LiDAR | Croquis del plano de barrido con el brazo recogido | Ángulo ciego ≤ 30° y fuera de la dirección de atraque *(propuesto)* |

### F1 – Impresión 3D

Orden: calibración → probetas → piezas críticas → resto.

| # | Pieza / probeta | Motivo |
|---|---|---|
| F1.1 | Cubo de calibración + torre de tolerancias de la impresora | Corregir flujo y escala XY/Z |
| F1.2 | `Acople` con `ac_estriado_d` de 5.8 a 6.1 | Elegir el ajuste del estriado del servo |
| F1.3 | Una `Caja_Servo_Pot` + `Tapa_Caja_Servo` | Probar servo, pot, buje de Ø25 |
| F1.4 | Probeta del rodamiento J0 (22 bolas) | Elegir `bola_holg` antes de imprimir la base |
| F1.5 | Base, tornamesa, anillo, piñón J0, calza | Cintura |
| F1.6 | Cajas restantes, tapas, yugos L1–L3, garra | Resto del brazo |
| F1.7 | Soportes del carro (motores, LiDAR, placas) | Carro |

Registrar por pieza: material, perfil, altura de capa, % y patrón de relleno, paredes, orientación, tiempo y masa real.

**Pruebas F1**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| IMP-01 | Exactitud dimensional | Calibre en el cubo de 20 mm y en 3 cotas críticas de cada pieza (agujeros Ø3.4, Ø11, Ø25) | Error ≤ ±0.15 mm en XY, ≤ ±0.2 mm en Z |
| IMP-02 | Ajuste del estriado | Montar el acople en el servo y aplicar par con la mano / llave | Entra a presión, sin juego angular visible, sin rajarse |
| IMP-03 | Ajuste del pot y el buje | Montar pot y yugo en la caja; girar a mano | Pestaña antirrotación entra; el buje gira sin trabarse en todo el rango |
| IMP-04 | Probeta del rodamiento | Cargar las bolas, girar y empujar lateralmente | Gira sin puntos duros y sin cabeceo perceptible (comparador ≤ 0.2 mm, si se dispone) |
| IMP-05 | Masa real vs. CAD | Balanza (±0.1 g) por pieza | Diferencia ≤ 15 %; si no, actualizar `parametros_robot.m` |
| IMP-06 | Defectos | Inspección visual: delaminación, warping, hilos | Ninguno en zonas de tornillo o de carga |

### F2 – Ensamble mecánico del brazo

Seguir el orden de `LEEME_montaje.md`. Probar **cada subconjunto antes de montar el siguiente**.

| # | Subconjunto | Prueba al terminar |
|---|---|---|
| F2.1 | Base + servo J1 + tornamesa + rodamiento + anillo | MEC-01, MEC-02 |
| F2.2 | Pot J0 + calza + piñón | MEC-03 |
| F2.3 | Módulo J2 (caja + pot + servo + tapa + acople) sobre la tornamesa, con yugo L1 | MEC-01, MEC-02, MEC-04 |
| F2.4 | Módulo J3 + yugo L2 | ídem |
| F2.5 | Módulo J4 + yugo L3 | ídem |
| F2.6 | Garra + MG90S | MEC-06 |
| F2.7 | Brazo completo | MEC-05, MEC-07, MEC-08 |

**Pruebas F2**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| MEC-01 | Rango articular libre | Servo desacoplado, girar a mano; medir con transportador | J1 ±90°, J2 ±100° (límite CAD), J3/J4 ±90° sin choques |
| MEC-02 | Juego (backlash) por articulación | Servo energizado en 90°; carga ±0.5 N en la punta del eslabón; medir desplazamiento con calibre/regla | Juego angular ≤ 1° *(propuesto)* |
| MEC-03 | Engrane del piñón J0 | Girar la cintura en todo su rango | Sin saltos de diente; pot recorre ≈ 276° para 180° de cintura |
| MEC-04 | Fricción del buje | Dinamómetro o masa colgada a radio conocido | Par de arranque ≤ 0.05 N·m *(propuesto)* |
| MEC-05 | Deflexión de la punta | Brazo horizontal, 150 g en la garra; medir caída de la punta | ≤ 5 mm *(propuesto)*; si no, reforzar yugos |
| MEC-06 | Garra | Abrir/cerrar 20 veces; tomar un vial real | Apertura cubre Ø del vial + 5 mm por lado; sujeta sin resbalar al girar la muñeca |
| MEC-07 | Pares estáticos | Brazo horizontal con 150 g; medir corriente del servo J2 (ver ELE-04) | Servo no se satura; sin calentamiento > 50 °C en 2 min |
| MEC-08 | Tornillería | Revisar tras 50 ciclos de movimiento | Ningún tornillo flojo; marcas de pintura sin desplazar |

### F3 – Ensamble mecánico del carro

| # | Tarea |
|---|---|
| F3.1 | Chasis + soportes de motor + 4 JGA25-370 + acoples + ruedas |
| F3.2 | Bandeja de electrónica y batería (accesible para cargar sin desarmar) |
| F3.3 | Soporte del LiDAR D500 |
| F3.4 | Placa de montaje del brazo con el patrón de 110 mm |

**Pruebas F3**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| MEC-10 | Alineación de ruedas | Las 4 ruedas apoyan en un vidrio plano; medir separación entre ejes y vía | Las 4 tocan; B y Lb dentro de ±1 mm del CAD |
| MEC-11 | Juego en los acoples de rueda | Girar la rueda con el motor bloqueado | Juego ≤ 2° |
| MEC-12 | Masa y centro de masa del carro | Balanza bajo cada rueda (4 balanzas o una por vez) | Medir `C.m` y `C.zcm` y actualizar `parametros_robot.m` |
| MEC-13 | Rigidez del montaje del LiDAR | Golpe leve y vibración al rodar | Sin movimiento relativo visible; tornillos con traba |
| MEC-14 | Empuje libre | Empujar el carro sin energía | Rueda libre sin rozamientos ni ruidos |

### F4 – Electrónica

Arquitectura de referencia (confirmar en F0.4):

```
LiPo 3S ──┬── fusible + interruptor + parada de emergencia
          ├── driver de motores (2 canales o 4) ── 4× JGA25-370 con encoder
          ├── buck 6 V / ≥ 10 A ── 4 servos 1.8 N·m + MG90S
          └── buck 5 V / 3 A ── Raspberry Pi (ROS 2, LiDAR D500 por USB/UART)
ESP32-S3: PWM de servos, lectura de pots (ADC directo o multiplexor), encoders, control de ruedas
ESP32-S3 ⇄ Raspberry Pi: UART/USB (micro-ROS o protocolo serie)
```

| # | Tarea |
|---|---|
| F4.1 | Esquemático (KiCad o similar) y lista de conexiones |
| F4.2 | Distribución de potencia en placa perforada o PCB, con GND común en estrella |
| F4.3 | Banco de pruebas del ESP32-S3: 1 servo + 1 pot + 1 motor con encoder |
| F4.4 | Cableado definitivo en el carro con conectores (no soldaduras directas a placas) |

**Pruebas F4**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| ELE-01 | Continuidad y aislamiento | Multímetro antes de energizar; sin batería | Sin cortos entre rieles; polaridades correctas |
| ELE-02 | Rieles en vacío y con carga | Multímetro / osciloscopio con carga resistiva | 6 V ±5 %, 5 V ±5 %, rizado ≤ 100 mV |
| ELE-03 | Caída con todos los servos en bloqueo breve | Sostener el brazo, medir 6 V y 5 V | 5 V de la Raspberry no baja de 4.85 V (no se reinicia) |
| ELE-04 | Corriente por servo | Pinza amperimétrica o shunt: reposo, movimiento, bloqueo | Suma de picos < capacidad del buck con margen ≥ 25 % |
| ELE-05 | Lectura de pots | 100 lecturas en reposo y barrido en 5 ángulos | Ruido ≤ ±0.5°; ajuste lineal R² ≥ 0.99 |
| ELE-06 | Encoders | 10 vueltas manuales de rueda | Cuentas/vuelta estables (±1 %); sentido correcto en las 4 |
| ELE-07 | Motores | Rampa de PWM, medir velocidad con encoder | Arranque suave; velocidad máxima ≥ la del modelo (12 rad/s) |
| ELE-08 | LiDAR D500 | Lectura en la Raspberry, escaneo de una pared a 0.5 y 1 m | Distancia con error ≤ ±10 mm; frecuencia estable |
| ELE-09 | Parada de emergencia y batería baja | Accionar el E-stop en movimiento; simular 3.5 V/celda | Corte inmediato de motores y servos; alarma de batería |
| ELE-10 | Temperatura | 15 min de trabajo continuo, termómetro IR | Buck, driver y batería < 60 °C |

### F5 – Integración física

| # | Tarea |
|---|---|
| F5.1 | Montar el brazo en el carro (4×M3, patrón de 110 mm) |
| F5.2 | Pasar el cableado del brazo y dejar holgura para el giro de la cintura |
| F5.3 | Fijar la electrónica, rotular cables, cerrar tapas |

**Pruebas F5**

| Código | Prueba | Cómo | Criterio de aceptación |
|---|---|---|---|
| INT-10 | Barrido del brazo con el carro quieto | Recorrer los límites de las 4 articulaciones | Ningún choque con el carro ni el LiDAR; cables sin tensión |
| INT-11 | Vuelco estático real | Brazo extendido al frente y a los lados, con 150 g | El carro no levanta ninguna rueda; comparar con INT-02 |
| INT-12 | Inclinación | Plano inclinado con el brazo recogido | Sin vuelco hasta 15° *(propuesto)* |
| INT-13 | Masa total y CM | Balanzas bajo las ruedas | Actualizar el modelo; diferencia CM real vs. modelo ≤ 10 mm |
| INT-14 | Recorrido de prueba | 2 m en línea recta y 2 giros de 360° con el brazo recogido | Sin desconexiones, reinicios ni piezas flojas |
| INT-15 | Ruido eléctrico | Motores a máxima aceleración mientras se leen pots y LiDAR | Lecturas de pots sin saltos > 1°; LiDAR sin pérdidas |

---

## 3. Fases posteriores (resumen; se detallan al cerrar F5)

| Fase | Pruebas clave | Métrica |
|---|---|---|
| F6 Firmware y calibración | Calibración servo ↔ pot por articulación; calibración odométrica (radio efectivo y χ del modelo ICR, prueba UMBmark de cuadrado de 1 m) | Error articular tras calibrar; error odométrico de cierre |
| F6 Repetibilidad del brazo | 30 ciclos a un mismo punto (inspirado en ISO 9283); marca sobre papel milimetrado o cámara cenital | Repetibilidad ≤ ±2 mm *(propuesto)* |
| F7 Gemelo digital | URDF/xacro desde el CAD real (masas e inercias medidas en IMP-05/MEC-12); misma trayectoria en Gazebo y en el robot | Diferencia de pose articular y de base entre simulación y real |
| F8 Inverse Reachability | Mapa de poses de base factibles por estación; elegir la pose de máxima manipulabilidad | Manipulabilidad y holgura a límites en la pose elegida |
| F8 Docking LiDAR | Detección de la estación (perfil o marcador geométrico) y control en lazo cerrado | Error final de base ≤ ±5 mm y ±1° *(propuesto)*, medido externamente |
| F9 Experimentos | Mínimo 20 ensayos por método: Nav2 estándar vs. Nav2 + IR + docking | Error de pose final (media, desviación), repetibilidad, tasa de éxito de agarre, tiempo de ciclo |

**Medición externa** (para F6 y F9): marcador ArUco en el carro + cámara cenital calibrada, o plantilla impresa en el piso y calibre. La odometría interna no sirve como verdad de referencia.

---

## 4. Cronograma tentativo (ajustar a las fechas del curso)

| Semana | Mecánica / impresión | Electrónica | Software (en paralelo) |
|---|---|---|---|
| 1 | F0 + F1.1–F1.4 (probetas) | F0.4 arquitectura, compras | Corregir incoherencias del informe; INT-02 |
| 2 | F1.5–F1.6, F2.1–F2.3 | F4.1–F4.3 banco de pruebas | URDF con el CAD real |
| 3 | F2.4–F2.7, F3 | F4.4 cableado | Firmware de servos y pots |
| 4 | F5 integración | Pruebas ELE con todo montado | F6 calibración |
| 5+ | Correcciones | — | F7, F8, F9 |

**Hito del ensamble:** fin de la semana 4, con todas las pruebas IMP, MEC, ELE e INT en ✅.

---

## 5. Registro de pruebas

Crear `pruebas/registro_pruebas.csv` (una fila por ensayo) y una carpeta `pruebas/evidencias/` con fotos y videos nombrados con el código de la prueba.

```
fecha,codigo,pieza_o_subsistema,version_cad,responsable,instrumento,valor_medido,unidad,criterio,resultado(OK/FALLA),accion_correctiva,evidencia
2026-11-24,IMP-02,Acople ac_estriado_d=5.9,v2026-11-19,Quito,mano + llave,sin juego,-,sin juego visible,OK,-,IMP-02_acople59.jpg
```

Reglas:
1. Una prueba que falla genera una **acción correctiva** (cambio en `P` del script, en el CAD o en el cableado) y se **repite** con la nueva versión.
2. Toda medida que cambie un parámetro del modelo (masas, longitudes, χ, cuentas por vuelta) se lleva a `0_comun/parametros_robot.m` y se vuelve a correr `ejecutar_todo`.
3. Los cambios manuales del CAD siguen en `Brazo_4GDL/CAMBIOS_MANUALES.md` con prefijo `MAN_`.

## 6. Responsables y tareas por persona

Meta de esta etapa: **CAD terminado y validado, robot ensamblado sin electrónica, y electrónica probada en banco**, para unir las dos partes en F5.

| Equipo | Personas | Alcance | Termina cuando |
|---|---|---|---|
| Mecánica | **Gustavo** (dueño CAD brazo), **Renzo R** (dueño CAD carro) | F0.1–F0.3, F1, F2, F3 | Brazo y carro armados **sin electrónica**, con IMP-01…06, MEC-01…14 e INT-01 en OK |
| Esquemático | **Cesar** | F0.4, F4.1 | Esquemático y BOM electrónica aprobados por Mauricio y Renzo C |
| Banco electrónico | **Mauricio**, **Renzo C** | F4.2, F4.3, pruebas ELE-01…10 | Cada componente probado y medido en banco, listo para el cableado de F4.4 |
| Gemelo digital | **Boni** | F7 (adelantado) | Robot en Gazebo con el CAD real, moviendo ruedas y articulaciones |

### Gustavo — CAD del brazo + validación del CAD del carro
1. Instalar Fusion, clonar el repo y correr `generar_brazo_4gdl.py` para reproducir el `.f3d` y los STL (comprobar que salen iguales a los del repo).
2. Imprimir las probetas F1.2–F1.4 (acople 5.8–6.1, caja + tapa, probeta del rodamiento) y elegir `ac_estriado_d` y `bola_holg` → IMP-01…04.
3. Llevar cada ajuste al diccionario `P`, regenerar y subir por PR.
4. Imprimir y armar el brazo completo (F2.1–F2.7), probando cada subconjunto (MEC-01…08). Los servos se mueven con un probador de servos o a mano; todavía no hay electrónica.
5. Pesar todas las piezas (IMP-05) y pasarle las masas a Cesar y Boni.
6. Validar el CAD del carro de Renzo R (INT-01: interferencias carro + brazo).

### Renzo R — CAD del carro + validación del CAD del brazo
1. Actualizar `Robot_Movil_V0.SLDASM`: quitar el efector antiguo y montar el brazo nuevo desde `Brazo_4GDL_acople_directo.step`.
2. Diseñar la placa de montaje del brazo (130×130, patrón de 110 mm, 4×M3), el soporte del LiDAR D500 (F0.2) y la bandeja de batería y electrónica (F0.3). **Pedir a Cesar las medidas de las placas** (ESP32-S3, Raspberry Pi, drivers, buck) antes de cerrar la bandeja.
3. Exportar un `.step` del carro en cada hito.
4. Imprimir o fabricar y armar el carro (F3.1–F3.4) → MEC-10…14.
5. Validar el CAD del brazo de Gustavo (revisar interferencias y el montaje según `LEEME_montaje.md`).
6. Con Gustavo: montar el brazo en el carro y hacer INT-10 (barrido sin choques, moviendo a mano) e INT-11 (vuelco con el brazo extendido).

### Cesar — Esquemático
1. Cerrar la arquitectura (sección F4): batería, fusible, E-stop, buck de servos y de la Raspberry, driver de motores, cómo se leen los 4 pots (ADC directo del ESP32-S3 o multiplexor), enlace ESP32-S3 ⇄ Raspberry Pi.
2. Dibujar el esquemático en KiCad dentro de `electronica/` y exportar un PDF.
3. Hacer la lista de pines del ESP32-S3 y la BOM electrónica con precios.
4. Pasar a Renzo R las medidas y la ubicación de cada placa.
5. Actualizar `parametros_robot.m` con las masas reales (IMP-05, MEC-12) y correr INT-02 (vuelco con el brazo actual).
6. Llevar el registro de pruebas y las etiquetas de versión.

### Mauricio y Renzo C — Pruebas de electrónica en banco
Pueden empezar **antes de que esté el esquemático**, probando cada componente por separado con una fuente de laboratorio:
1. ELE-04: corriente de un servo de 1.8 N·m en reposo, en movimiento y bloqueado (shunt o pinza amperimétrica). Con ese dato Cesar dimensiona el buck.
2. ELE-05: un pot con el ESP32-S3: ruido y linealidad en 5 ángulos.
3. ELE-06 y ELE-07: un motor JGA25-370 con encoder y driver: cuentas por vuelta, sentido, velocidad máxima.
4. ELE-08: LiDAR D500 en la Raspberry Pi (o en una PC): escaneo de una pared a 0.5 y 1 m.
5. Cuando Cesar entregue el esquemático: revisarlo (son sus validadores), armar la distribución de potencia (F4.2) y hacer ELE-01, 02, 03, 09 y 10.
6. Dejar los programas de prueba en `electronica/banco/` y los resultados en `pruebas/registro_pruebas.csv`.

### Boni — Gazebo (F7)
1. Revisar `ros2_ws/src/robot_movil_4gdl_description` (URDF actual) y pasarlo a xacro con los parámetros del CAD real: d1 = 102.6, L2 = 110, L3 = 100, L4 = 125 mm (`0_comun/parametros_robot.m`).
2. Exportar mallas STL del brazo (del `.step`) y del carro (de Renzo R) para la parte visual; usar formas simples (cajas, cilindros) para las colisiones.
3. Agregar `ros2_control` y los plugins de Gazebo: tracción diferencial 4WD, control de posición en las 4 articulaciones y la garra, y el LiDAR simulado a la altura definida en F0.2.
4. Demo: el robot avanza, gira y mueve el brazo a HOME y a una pose de agarre.
5. Cambiar las masas e inercias estimadas por las medidas apenas Gustavo y Renzo R las tengan.

### Dependencias entre equipos
| Necesita | De quién | Para qué |
|---|---|---|
| Medidas de las placas electrónicas | Cesar → Renzo R | Bandeja del carro |
| Corriente de los servos (ELE-04) | Mauricio / Renzo C → Cesar | Dimensionar el buck de 6 V |
| Masas reales (IMP-05, MEC-12) | Gustavo / Renzo R → Cesar, Boni | Vuelco (INT-02) y modelo de Gazebo |
| Altura del LiDAR (F0.2) | Renzo R → Boni | Sensor simulado |
| `.step` del carro | Renzo R → Boni | Mallas de Gazebo |
