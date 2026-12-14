# Lectura del informe de avance y aplicación al Hito 03

**Revisión:** 29 de noviembre de 2026. Fuente: `contexto/Avance_proyecto_final.pdf`, 35 páginas. El usuario confirmó que es un informe antiguo y que, ante diferencias de diseño, deben mantenerse el brazo y las decisiones actuales.

## Recorrido y toma propuestos en el informe

- Sección 4.3 y figura 13 (páginas físicas 31–33 del PDF): parte del origen, toma en A y entrega en B. Sus objetivos son A `[0.60, 0, 0.14]` m y B `[0.30, 0.60, 0.17]` m; las paradas de base calculadas en el modelo antiguo son `[0.45, 0, 0°]` y `[0.30, 0.45, 90°]`. Son ejemplos del informe, no cotas definitivas aprobadas para la escena actual. La figura muestra un recorrido con cambios de dirección; no indica estaciones en esquinas opuestas de un recinto.
- Sección 4.1 (página física 27): otro ensayo es un rectángulo de `0.40 × 0.30` m que vuelve al origen. Es una prueba de trayectoria de base, no la misma disposición de estaciones del ciclo A → B.
- Sección 4.2 y tabla 12 (página física 30): pinza vertical desde arriba, aproximación, descenso, cierre, ascenso y retorno a viaje; el modelo antiguo usa 40 mm de aproximación y perfiles quínticos. Se toma como referencia funcional, no como trayectoria ya válida con el brazo actual.
- Sección 4 (páginas físicas 26–27): la base se mueve con el brazo recogido y el brazo actúa con la base detenida; el recorrido usa giro, recta y giro. El control y los interbloqueos deberán verificarse en la integración.

## Diferencias y decisiones

- El informe exige un brazo extendido de 250 mm y usa una transmisión por cuatro barras. El URDF vigente `dibujo_brazo_2` tiene acople directo y longitud vertical de 437.6 mm. **Decisión explícita del usuario: conservar el modelo actual de 437.6 mm.** La discrepancia con el requisito histórico debe comunicarse al equipo para actualizar el informe; no se considera resuelta para el prototipo físico.
- El informe usa tubo de 16 mm de diámetro y 75 mm de altura; el banco estático actual usa 16 × 89 mm. Las dimensiones físicas del tubo quedan por confirmar; no asumir que el tubo ni la altura de la mesa del informe son las definitivas.
- La tolerancia de llegada de 24 mm, duración de 19.4 s, pares, límites y distancias se derivan del modelo anterior y de sus supuestos. No constituyen resultados medidos ni criterios aprobados para el nuevo brazo.
- Las estaciones cercanas del banco son provisionales. Antes de cerrar la configuración de la misión en el paso 4 se definirán las posiciones, alturas y orientación de A/B de acuerdo con el entorno previsto y las capacidades verificadas del modelo vigente. La distribución del PDF es una referencia para diseñar el recorrido, no una obligación sin acuerdo.
- El PDF confirma el descenso y ascenso rectos en la tarea conceptual, pero no valida que el brazo nuevo pueda hacer 40 mm de aproximación a las alturas de mesa descritas. La configuración actual y las pruebas se registran en `Hito_03_Paso_1.md`.

## Ensayos

Mantener separados el ensayo geométrico estático, la misión automática simulada y la comparación experimental posterior. Para el ciclo, registrar pose de llegada, estado de agarre, error de colocación, tiempos, versiones y datos de la base y el brazo. Las métricas y la cantidad de repeticiones se acuerdan con el equipo; se usa medición independiente para el prototipo físico. El detalle del atraque LiDAR y la comparación con/sin corrección están en el plan general y no se consideran implementados.
