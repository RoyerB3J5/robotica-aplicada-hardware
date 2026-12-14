# Registro de pruebas de validación

Una fila por ensayo en `registro_pruebas.csv`. Los códigos (`IMP-`, `MEC-`, `ELE-`, `INT-`) y los criterios de aceptación están en [PLAN_AVANCE.md](../PLAN_AVANCE.md).

| Columna | Qué poner | Ejemplo |
|---|---|---|
| fecha | AAAA-MM-DD | 2026-11-24 |
| codigo | código de la prueba | IMP-02 |
| pieza_o_subsistema | pieza y variante probada | Acople ac_estriado_d=5.9 |
| version_cad | etiqueta de git o hash corto del commit con el que se imprimió/armó | v0.1-impresion |
| responsable | quién midió | |
| instrumento | calibre, balanza, multímetro... | calibre 0.02 mm |
| valor_medido | número o descripción corta | 0.08 |
| unidad | mm, °, g, V, A, N·m | mm |
| criterio | criterio del plan | ≤ 0.15 mm |
| resultado | OK o FALLA | OK |
| accion_correctiva | qué se cambió si falló (parámetro de `P`, pieza, cable) | ac_estriado_d 5.9 → 5.95 |
| evidencia | nombre del archivo o enlace del Drive | IMP-02_acople59.jpg |

Reglas:
1. Si una prueba falla, se anota la acción correctiva y se **repite** con la nueva versión (nueva fila).
2. Usar comas solo como separador: escribir decimales con punto (0.15) y no poner comas dentro de los textos.
3. Cada quien agrega sus filas en su rama y las sube por Pull Request.
