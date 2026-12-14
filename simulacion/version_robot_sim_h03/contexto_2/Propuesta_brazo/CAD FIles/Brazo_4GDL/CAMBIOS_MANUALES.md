# Cambios manuales – módulo de articulación (caja + tapa + servo + pot + acople)

Documento de Fusion: el que genera `generar_modulo_articulacion.py` (copia local `Modulo_Articulacion.f3d`).
Después de cada cambio, pásaselo a Claude para llevarlo a `generar_brazo_4gdl.py`. Así el brazo completo y los STL quedan iguales a lo que hiciste.

## Reglas para editar en Fusion
1. **Activa el componente** antes de editar: en el navegador, clic derecho en `Caja_Servo_Pot` y luego *Activar*. Así el cambio queda dentro de esa pieza y no en la raíz.
2. **Renombra cada operación** de la línea de tiempo con el prefijo `MAN_`, por ejemplo `MAN_ranura_cable_ancho9`. Con eso Claude encuentra tus cambios.
3. Si una medida puede variar, créala como **parámetro de usuario** (Modificar → Cambiar parámetros) con el mismo nombre que tiene en `P`, si ya existe (por ejemplo `pot_r`, `buje_re`, `holg`).
4. No muevas la `Caja_Servo_Pot`, que está fija. El resto se ve separado con `explotar(des, 1)` y se vuelve a juntar con `explotar(des, 0)`.

## Registro
Copia una fila por cada cambio. Basta con anotar “qué” y “por qué”; las medidas ayudan mucho.

| # | Fecha | Pieza | Operación en Fusion (`MAN_…`) | Qué cambié (medida antes → después) | Por qué | Parámetro de `P` relacionado |
|---|---|---|---|---|---|---|
| 1 | 2026-11-__ | Tapa_Caja_Servo | MAN_ejemplo | agujero del acople r11 → r11.5 | el acople roza | `ac_r` |
|   |   |   |   |   |   |   |

## Referencia rápida: piezas y parámetros
| Pieza | Función en el script | Parámetros principales |
|---|---|---|
| Caja_Servo_Pot | `pieza_caja(con_pot=True)` | `pared_x, piso, caja_z0, caja_z1, holg, pot_cara_y, pot_panel_t, pot_r, pot_buje_d, pot_pin_r, pot_pin_d, buje_ri, buje_re, buje_y0, patron` |
| Tapa_Caja_Servo | `pieza_tapa()` | `s_ala_y0, tapa_y1, ac_r` (agujero = `ac_r` + 1), tornillos de las orejas en x = 5/15, z = -43.5/3.5 |
| Acople | `pieza_acople()` | `ac_r, ac_y0, ac_y1, ac_estriado_d, ac_pcd, ac_tor_d, ac_paso_d, ac_cab_d, ac_cab_h` |
| Servo_1p8Nm / Potenciometro | importados (`Servo.f3d`, `Potencimetro_1.f3d`) | no se editan; solo sirven de referencia |
| Yugo_ref (oculto) | `pieza_yugo(L1)` | `yugo_r, buje_*, cubo_r, cubo_y0, eje_pot_d`: enciéndelo para ver el brazo del pot |

Ejes (marco S del servo): **x** = ancho del servo (0…20), **y** = eje del servo (+y hacia el acople, −y hacia el pot), **z** = largo del servo (−40…0). El eje de giro pasa por x = 10, z = −10.

### Aplicados por Claude
- 2026-11-19: `pot_buje_d` 10.5 → 11.0; agujero de la pestaña antirrotación pasado de +x a −x (`pot_pin_lado=-1`), en la caja y en la torre del pot J0. El modelo `Potencimetro_1.f3d` todavía trae la pestaña en +x, así que en Fusion verás un choque de ~2.7 mm³ en el panel. Es solo visual.
