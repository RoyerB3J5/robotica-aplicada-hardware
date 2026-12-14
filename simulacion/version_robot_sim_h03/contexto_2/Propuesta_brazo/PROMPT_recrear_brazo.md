# Prompt: brazo de 4 GDL + garra con lazo cerrado por potenciómetro (Fusion)

Copia el bloque siguiente y pégalo en una sesión nueva de Claude con el conector de Autodesk Fusion activo.

---

```
Actúa como diseñador CAD paramétrico usando las herramientas de Autodesk Fusion (fusion_mcp_*).

## Contexto del proyecto
Robot móvil con brazo de 4 GDL + garra en el efector final y un LIDAR en la plataforma.
Mi aporte es el CAD del brazo, pensado para control en LAZO CERRADO: cada articulación mide
su ángulo real con un potenciómetro acoplado al eje de salida del servo.
Diseño de referencia (NO importar ni convertir sus mallas; solo para tomar medidas e ideas):
  C:\CEJU\UNT\CICLO X\ROBOTICA_APLICADA\UNIDAD 3\robot_movil_4gdl_Robotica\Propuesta_brazo\CAD FIles\Individual STL Files\
Servo para todas las articulaciones (y la garra):
  ...\Propuesta_brazo\CAD FIles\Brazo\Servo.f3d
Potenciómetro:
  ...\Propuesta_brazo\CAD FIles\Brazo\Potenciometr.stp
Trabajo previo que debes revisar y reutilizar (copiar, nunca modificar):
  ...\CAD FIles\Base_Joint_recreado\Base_Joint_Ensamble.f3d  (+ STL_impresion\ y STL_pruebas_tolerancia\)
  ...\CAD FIles\Brazo\STL_impresion\  (marco, placa_superior, tapa_inferior, engranajes)
Las pruebas de tolerancia pot_tolmas0.0–0.4 y servo_tolmas0.0–0.4 ya existen: pregúntame cuál
ajustó mejor y usa ese valor.

## Arquitectura del brazo
| GDL | Articulación        | Basado en                                               |
|-----|---------------------|---------------------------------------------------------|
| J0  | Giro de base (yaw)  | Base Joint: rodamiento impreso Ø130 + engranaje 20T→pot |
| J1  | Hombro (pitch)      | Módulo de articulación normal (Joint Box ≈60.5×46.6×24) |
| J2  | Codo (pitch)        | Mismo módulo                                            |
| J3  | Muñeca (pitch)      | Mismo módulo (versión aligerada si el par no alcanza)   |
| —   | Garra               | Diseño nuevo, 1 servo, 2 dedos paralelos con engranajes |
Los eslabones toman como referencia Servo Arm (≈13.5×54.6×24) y Potentiometer Arm (≈15.9×55.6×24),
pero su longitud es un parámetro (L1, L2, L3) fijado por el presupuesto de par.
Ignora "Test FIles", "Final Joint" y las versiones obsoletas (usa V3/V2 cuando existan).

## Requisitos de lazo cerrado (prioridad del diseño)
1. Acople servo→potenciómetro por engranajes con relación parametrizada (rel_pot). Calcula la
   relación que aprovecha la carrera del potenciómetro (mídela, típicamente 270–300°) para los
   180° del servo, y justifica el valor elegido (resolución en el ADC de 12 bits).
2. Minimizar el juego (backlash): perfil de evolvente real, módulo y dientes como parámetros,
   distancia entre centros exacta + holgura mínima parametrizada; el potenciómetro debe quedar
   sin juego radial (ajuste con la tolerancia validada).
3. Topes mecánicos o marcas de referencia en cada junta para una calibración min/max repetible.
4. Canal pasacables y espacio para conector en cada módulo (servo 3 hilos + pot 3 hilos).

## Restricciones de sistema
- Presupuesto de par: antes de fijar L1–L3, calcula el par estático en J1, J2, J3 en la pose más
  desfavorable (brazo horizontal) con la masa estimada de las piezas (PLA, densidad ~1.24 g/cm³,
  infill supuesto), servos, garra y una carga útil parametrizada (carga_g). Compáralo con el par
  real del servo (léelo de Servo.f3d o pregúntame; el archivo SLDPRT se llama "Servo 1.8Nm") con
  un factor de seguridad ≥ 1.5. Si no cumple, propone acortar eslabones o usar Big Servo Mount en J1.
- LIDAR: va en la plataforma móvil, no en el brazo. Define una zona de exclusión parametrizada
  (altura del plano de escaneo, lidar_z) y verifica en qué poses el brazo invade el plano.
- Interfaz con la plataforma: placa base con patrón de agujeros parametrizado (M3/M4).

## Organización de archivos: UNA PIEZA = UN ARCHIVO
Cada pieza se modela en su propio diseño de Fusion (documento independiente), con su propio
origen colocado en el eje de giro o en la cara de montaje principal. Al final, un documento de
ensamble inserta todas las piezas como referencias externas (Insert into Current Design / XRef),
de modo que un cambio en una pieza se propague al ensamble.

Proyecto de Fusion: "Brazo_4GDL". Exporta además cada documento a .f3d y .stl en:
  ...\Propuesta_brazo\CAD FIles\Brazo_4GDL\
    00_parametros\parametros.csv          ← tabla maestra de parámetros (nombre, valor, unidad, comentario)
    01_compras\servo.f3d, potenciometro.f3d   ← componentes comprados (solo referencia)
    02_base\anillo_inferior.f3d, anillo_superior.f3d, anillo_interior.f3d,
            separador.f3d, soporte_servo_base.f3d, engranaje_servo_base.f3d,
            engranaje_pot_base.f3d, placa_interfaz_plataforma.f3d
    03_modulo_articulacion\caja_articulacion.f3d, tapa_caja.f3d,
            engranaje_servo.f3d, engranaje_pot.f3d
    04_eslabones\eslabon_servo.f3d, eslabon_pot.f3d   (parametrizados por longitud; uno por L1–L3 si difieren)
    05_garra\base_garra.f3d, dedo.f3d, engranaje_garra.f3d
    99_ensamble\brazo_4gdl_ensamble.f3d
    STL_impresion\<nombre_pieza>.stl
Reglas:
- Todos los documentos usan los MISMOS nombres de parámetros de usuario que parametros.csv
  (servo_L, servo_W, servo_H, servo_eje_x, tol, mod_engr, z_servo, z_pot, rel_pot, L1, L2, L3,
  carga_g, lidar_z, …); al crear cada pieza, cárgalos desde el CSV.
- Unidades mm. Nombres de componentes y cuerpos en español. Solo geometría paramétrica
  (bocetos totalmente acotados + extrusión/revolución/patrón); nada de mallas convertidas.
- Las cavidades se derivan de las cotas medidas del servo y del potenciómetro + tol, nunca a ojo.
- No modifiques ningún archivo existente fuera de Brazo_4GDL\.

## Ensamble final (99_ensamble)
- Inserta cada pieza como referencia externa; el servo y el pot se reutilizan en cada junta.
- Joints de Fusion: revolute en J0–J3 con límites 0–180°, mecanismo de la garra con su joint
  (o motion link entre engranajes), rígidos en el resto. Usa Motion Link servo↔pot con rel_pot.
- Comprueba interferencias en todo el rango de cada junta y el alcance máximo; reporta el
  espacio de trabajo (alcance horizontal y vertical) y las poses que invaden lidar_z.

## Fases y puntos de control (espera mi OK al final de cada una)
0. Inspección: mide servo, pot y STL de referencia; revisa Base_Joint_recreado; entrega la tabla
   de parámetros y el presupuesto de par preliminar con L1–L3 propuestos.
1. HITO 1 – Módulo de articulación (03): caja, tapa y engranajes servo/pot, más un mini-ensamble
   de prueba de una sola junta. Debe poder imprimirse y probarse solo con el lazo cerrado.
2. Base (02), reutilizando/adaptando Base_Joint_recreado.
3. Eslabones (04).
4. Garra (05).
5. Ensamble final (99) + verificación de interferencias, par y LIDAR.
En cada pieza: captura isométrica, comparación con su STL de referencia (bounding box y volumen
aproximado) y exportación a .f3d y .stl.

## Entregables
- Archivos organizados como arriba, parametros.csv y el ensamble enlazado.
- BOM: piezas impresas (con cantidades), servos, potenciómetros, tornillería, rodamientos/bolas.
- Informe breve: relación de engranajes y resolución angular resultante, presupuesto de par,
  espacio de trabajo, diferencias con el diseño original y todas las suposiciones.
```

---

## Notas para ti
- Las cotas "≈" salen del bounding box de los STL originales; son el punto de partida, no el diseño final.
- La garra quedó como 2 dedos paralelos con engranajes. Si prefieres una pinza simple, cambia la fila "Garra" y la carpeta `05_garra`.
- Fusion guarda los diseños en la nube. Por eso el prompt pide un proyecto "Brazo_4GDL" y además la exportación local a `.f3d`/`.stl`, para que también tengas los archivos en tu carpeta.
