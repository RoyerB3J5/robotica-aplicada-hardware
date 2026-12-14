# Brazo 4GDL – acople directo + potenciómetro coaxial

Basado en el acople del CAD E14 (`Joint Test v10.f3d`: *Servo Plate* + *Servo Arm*),
adaptado al servo de 1.8 N·m (`Servo.f3d` / `Servo 1.8Nm.SLDPRT`) y con garra de engranajes.

> **Medida real del servo:** del fondo del servo a la cara inferior de las orejas hay **29 mm** (`Servo.f3d` dice 27). Las cajas son 2 mm más altas y la tapa, el acople y todo lo de arriba suben 2 mm (eje del hombro a 102.6 mm de la placa). En Fusion el modelo del servo está subido 2 mm, así que bajo su fondo queda un hueco de 2 mm: ahí va la parte que el modelo no tiene.

Igual que la *Joint Box* del E14, cada caja de J2–J4 aloja un **potenciómetro** (`CAD FIles/Potencimetro_1.f3d`, rotativo de 16 mm con buje M7) bajo el servo y en el mismo eje. Del lado opuesto al acople, el yugo tiene el **brazo del potenciómetro**: un cubo que abraza el eje de 6 mm con una ranura y un tornillo M3 de apriete con tuerca atrapada. El potenciómetro lee el ángulo real del eslabón sin engranajes. A diferencia del E14, la carga no pasa por el eje del pot: el yugo gira sobre un buje impreso de 25 mm alrededor del alojamiento. Los pots de J2–J4 son los de **eje 5 mm más corto** (9 mm desde la cara de la tuerca), por eso el cubo del yugo termina en y = −24, 1.5 mm después de la punta del eje.

**Pot de la cintura (J0/J1).** El eje de la base queda del lado fijo, así que no lleva pot coaxial. Para medir su ángulo se usa el pot **largo** (14 mm desde la cara de la tuerca hasta la punta), montado en una torre que es parte de la `Base_Carcasa`, en dirección 30° entre dos orejas del anillo. En su eje va el `Engranaje_Pot_J0` (z = 60, m = 1), que engrana con 92 dientes tallados en el borde de la `Tornamesa`. La relación es 92/60 = 1.53 y el sentido de giro es inverso: 180° de cintura equivalen a 276° del pot. En Fusion el piñón está enlazado a J1 con un *motion link*, así que gira solo al mover la cintura.

**Rodamiento de la cintura (J0).** La tornamesa gira sobre un rodamiento de 50 bolas de 6 mm, como la *Base Joint* del E14. La pista interior es la falda de la `Tornamesa` (una pieza). La exterior está partida en el plano de las bolas: la mitad inferior es parte de la `Base_Carcasa` y la superior es el `Anillo_Rodamiento_Sup`, que se atornilla después de cargar las bolas. Las ranuras son en V de 90° con fondo plano: cada bola apoya a 45° en 4 puntos, el rodamiento soporta el vuelco del brazo y las piezas se imprimen sin soportes. Círculo de bolas Ø99, holgura 0.15 mm normal al flanco (`bola_d`, `bola_holg`, `rod_*` en `P`).

Archivos:
- `generar_brazo_4gdl.py` – genera todo en Fusion (abrir un documento nuevo y ejecutar `build()`); los parámetros están en el diccionario `P`.
- `Brazo_4GDL_acople_directo.f3d` / `.step` – ensamble con juntas J1…J4 y dedos móviles.
- `STL_impresion/` – piezas para imprimir. Están en el sistema de ejes del modelo, así que hay que orientarlas en el slicer.
- `vista_ensamble.png`, `vista_articulacion_pot.png`, `vista_tapa_caja.png`

## Piezas a imprimir
| STL | Cant. | Nota |
|---|---|---|
| Base_Carcasa | 1 | placa 130×130 + carcasa Ø112 con la mitad inferior de la pista exterior + oreja y torre del pot J0 |
| Anillo_Rodamiento_Sup | 1 | mitad superior de la pista exterior; imprimir boca abajo |
| Tornamesa | 1 | disco con 92 dientes (m=1) + falda con la pista interior; imprimir con el disco sobre la cama |
| Engranaje_Pot_J0 | 1 | piñón z=60 con cubo; entra a presión en el eje moleteado del pot largo |
| Calza_Pot_J0 | 1 | tubo Ø16 × 25.9 con lengua; va suelto bajo el pot de J0, dentro de la torre (imprímelo de pie, con la lengua abajo) |
| Probeta_Interior / Ext_Inf / Ext_Sup | 1 c/u | opcional: rodamiento de prueba (Ø44, 22 bolas) con el mismo perfil de pista |
| Caja_Servo_Base | 1 | J1, sin potenciómetro |
| Caja_Servo_Pot | 3 | J2…J4, con alojamiento de pot y buje de giro (con tus empalmes, agujero del panel Ø11, pestaña en −x y canal de cables más hondo) |
| Tapa_Caja_Servo | 4 | igual para las 4 cajas; encierra el servo y aprisiona sus orejas |
| Acople | 4 | un disco por servo, a presión sobre el estriado |
| Yugo_L1_110 | 1 | hombro → codo |
| Yugo_L2_100 | 1 | codo → muñeca |
| Yugo_L3_60 | 1 | muñeca → garra (misma geometría que L2, se exporta aparte) |
| Garra_Base | 1 | |
| Garra_Dedo_A_motor / B_libre | 1 + 1 | engranaje m=1, z=20 en el mismo cuerpo que el dedo |

## Tornillería y comprados
- 4 servos de 1.8 N·m y 1 MG90S
- 4 potenciómetros como `Potencimetro_1.f3d`, con su tuerca M7 (2 mm) y arandela: 3 de eje corto (J2–J4) y 1 de eje largo (J0, en la torre). Como el agujero del panel ahora es de Ø11, la arandela tiene que ser de Ø12.5 o más.
- 3 tornillos M3×10 con tuerca para la abrazadera del eje del pot
- 50 bolas de 6 mm (caben 51; dejar una libre) + 22 si se imprime la probeta
- 6 tornillos M3×12 autorroscantes (anillo superior → base)
- Grasa para el buje de giro (o cinta PTFE) y un poco para las bolas
- 4 tornillos M3 centrales para el acople (al eje del servo; la longitud depende del servo, ≈M3×10)
- 16 tornillos M3×6, cabeza Allen o redonda de Ø6 o menos (acople ↔ yugo o tornamesa; roscan directo en el acople). No uses más largos: la punta tocaría el servo
- 16 tornillos M3×12 (caja ↔ tornamesa/travesaño, garra ↔ travesaño)
- 16 tornillos M3×16 autorroscantes (tapa + orejas del servo → caja) y 2 M3×10 (caja J1 ↔ base)
- 4 tornillos M3 para fijar la base al carro (patrón de 110 mm)
- Garra: 2 tornillos M2 para las orejas del MG90S, 1 M3×16 (eje del dedo B) y el tornillo del horn del MG90S

## Orden de montaje
1. **Pruebas de ajuste:** imprime primero el `Acople` y una `Caja_Servo_Pot` para probar el estriado, el pot y el buje, como hiciste antes con `*_tolmas`. El parámetro del estriado es `ac_estriado_d` (6.0 nominal; prueba de 5.8 a 6.1).
2. **Probeta del rodamiento (opcional):** carga las 22 bolas en la probeta como en el paso 4 y comprueba que gira sin juego. Si queda dura, sube `bola_holg`; si cabecea, bájalo.
3. **Base:** fija la `Caja_Servo_Base` a la base con 2 M3 desde abajo. Después mete el servo J1, pon la tapa encima y atornilla los 4 M3×16 a través de la tapa y las orejas.
4. **Tornamesa y bolas:** atornilla el acople J1 a la tornamesa (4 M3×6 desde arriba) y deja puesto el M3 central. Luego fija la caja J2, vacía, a la tornamesa (4 M3 desde abajo). Encaja la tornamesa en el estriado y aprieta el M3 central con una llave Allen que entra por el agujero de acceso del fondo de la caja J2. Con la tornamesa puesta, deja caer las 50 bolas por fuera de la falda: cada una entra en diagonal a la ranura (sin el anillo superior hay paso). Pon el `Anillo_Rodamiento_Sup` y atornilla los 6 M3. Al final mete el servo J2.
   - El rodamiento y el estriado fijan los dos la altura de la tornamesa. Si al apretar el M3 central el giro se pone duro, calza el acople o afloja un poco ese tornillo para que el servo no quede empujado.
5. **Cada articulación de cabeceo (J2, J3, J4):**
   1. **Potenciómetro, antes que el servo:** mete el pot por dentro de la caja hasta su bolsillo, con los terminales hacia el canal y la pestaña antirrotación en su agujero de 3 mm (lado −x; en los pots reales la patita está al lado contrario al del modelo 3D). Saca los cables por el canal lateral y aprieta la tuerca M7 por fuera; el anillo del buje deja paso a una llave de vaso.
   2. Mete el servo, pon la tapa y atornilla los 4 M3×16 a través de la tapa y las orejas. Después pon el acople en el estriado: queda dentro del hueco de 22 mm de la tapa y gira libre.
   3. Desliza la caja entre las placas del yugo: el lado del pot entra en el buje de 25 mm (engrasado) y el cubo queda sobre el eje del pot.
   4. Lado servo: M3 central y 4 M3×6 a través de la placa del yugo hasta el acople.
   5. Con el servo en su cero, gira el pot a la mitad de su carrera y recién ahí aprieta el M3 de la abrazadera.
   - La caja del eslabón siguiente se atornilla sobre el travesaño con 4 M3, metidos desde dentro de la U.
6. **Pot de la cintura:** mete el pot largo por la ventana de la torre, con los terminales hacia afuera. Pasa el buje por el panel con la pestaña en su agujero y aprieta la tuerca. Luego mete la `Calza_Pot_J0` por la misma ventana, por debajo del cuerpo del pot, empujándola por la lengua hasta que el tubo quede centrado bajo el pot (queda 0.2 mm de juego). Con la cintura en su cero y el pot en la mitad de su carrera, encaja a presión el `Engranaje_Pot_J0` en el eje: tiene que quedar al ras de la punta y engranado con la tornamesa. La calza aguanta el empuje: así la tuerca y el panel no se doblan.
7. **Garra:** el MG90S va bajo la palma. El dedo A entra en el estriado del MG90S y el dedo B gira sobre un M3. Engrana los dedos con la garra cerrada y el servo en su posición de “cerrado”.

**Calibración:** pon cada servo a 90° (1500 µs) con el brazo vertical y atornilla el acople o yugo. Después registra la lectura del pot en esa pose y en ±90°, como el `j*_min/j*_max` de `CheapRobotArm_FinalCode.ino`. El pot de J2–J4 mide el ángulo real del eslabón, holgura incluida. El de J0 gira 1.53 veces el ángulo de la cintura y en sentido contrario: calíbralo igual, con su min/max a ±90°.

## Verificaciones hechas en el CAD
- Rodamiento J0: con bolas de 6.00 mm quedan 0.15 mm a la falda, a la base y al anillo superior en 0°, 37°, 90° y 180° de J1, sin interferencias entre tornamesa, base, caja y tapa del servo J1. La falda deja 1 mm a la caja del servo J1. La geometría permite cargar las bolas con el anillo superior quitado (labio de la falda a 1.8 mm del centro de la bola).
- Interferencias en HOME y en poses extremas: sin choques en J3/J4 a ±135°. J2 queda limitado a **±100°**: a 120° el yugo toca la tornamesa y, si la cintura apunta a la torre del pot J0 (J1 entre ≈ −10° y 70°), el codo toca el piñón a partir de ≈103°. Con un servo de 180° (±90°) nunca se llega.
- Engranaje J0: sin interferencias entre piñón, tornamesa, torre, pot y anillo en J1 = 0°, 17°, 45° y ±90°. La distancia entre ejes tiene 0.2 mm de juego (`j0_holg`) y el cubo queda 0.5 mm sobre el buje roscado del pot.
- Pares estáticos con el brazo horizontal, carga de 150 g, masas de PLA al 55 % efectivo, pots de 9.4 g y tapas de 10 g: J2 1.03 N·m (FS 1.75), J3 0.54 N·m (FS 3.3) y J4 0.22 N·m (FS 8).
- Tapas: sin interferencias con el servo, el acople ni el yugo en ningún extremo de giro.
- Pot dentro de la caja: sin interferencias con la caja, el servo ni el yugo en ningún extremo de giro.
- El servo del archivo tiene un prensacables que sobresale 7 mm. La caja lleva una ranura para él y la base saca los cables por un túnel en −Y, por debajo de la pista.
