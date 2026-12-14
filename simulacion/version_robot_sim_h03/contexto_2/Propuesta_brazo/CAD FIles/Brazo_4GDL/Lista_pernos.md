# Lista de pernos – Brazo 4GDL (acople directo)

Largos calculados de los agujeros de `generar_brazo_4gdl.py` (avellanados, espesores y profundidad de rosca).

## Resumen de compra
| Perno | Cant. | Con tuerca | Recomendado comprar |
|---|---|---|---|
| M3×6 (cabeza Allen o redonda, Ø ≤ 6) | 16 | no | 20 |
| M3×8 | 4 | no | 6 |
| M3×10 | 5 | 3 | 8 + 4 tuercas M3 |
| M3×12 | 22 | no | 26 |
| M3×16 | 17 | no | 20 |
| M3 para el carro (largo según chasis) | 4 | sí | 4 + 4 tuercas M3 |
| M2 autorroscante (vienen con el MG90S) | 2 + 1 | no | usar los de la bolsa del servo |

## Detalle por unión
| # | Unión | Perno | Cant. | Cálculo / nota |
|---|---|---|---|---|
| 1 | Acople ↔ yugo (J2, J3, J4) y acople ↔ tornamesa (J1) | M3×6 | 4 × 4 = 16 | Roscan directo en el acople. No uses más largos: la punta tocaría el servo |
| 2 | Tornillo central del acople al eje del servo | M3×8 | 4 | 2–3 mm de placa bajo la cabeza + ~5 mm de rosca en el eje. Mide la rosca de tu servo: si tiene 7 mm o más, sirve M3×10 |
| 3 | Tapa + orejas del servo → caja | M3×16 autorroscante | 4 × 4 = 16 | La cabeza asienta 7 mm sobre las orejas y entra 10 mm en la caja |
| 4 | Caja J2 → tornamesa (desde abajo) | M3×12 autorroscante | 4 | 3 mm de tornamesa + 9 mm en la caja |
| 5 | Caja J3 → travesaño yugo L1 | M3×12 autorroscante | 4 | 3 mm de travesaño + 9 mm en la caja |
| 6 | Caja J4 → travesaño yugo L2 | M3×12 autorroscante | 4 | igual que la anterior |
| 7 | Garra → travesaño yugo L3 | M3×12 autorroscante | 4 | Atraviesa la brida (8 mm). Con M3×10 también queda bien y no asoma |
| 8 | Anillo_Rodamiento_Sup → Base_Carcasa | M3×12 autorroscante | 6 | 5 mm de anillo + 7 mm de rosca (el agujero tiene 12 mm, así que M3×16 también entra) |
| 9 | Caja J1 → base (desde abajo) | M3×10 autorroscante | 2 | 2 mm de base bajo la cabeza + 9 mm en la caja |
| 10 | Abrazadera del eje del pot (J2–J4) | M3×10 + tuerca M3 | 3 | La tuerca va atrapada en el hexágono del cubo |
| 11 | Eje del dedo B de la garra | M3×16 | 1 | El dedo gira sobre la caña; quedan ~8 mm de rosca en la base. Aprieta poco |
| 12 | Base → chasis del carro (patrón de 110 mm) | M3 + tuerca | 4 | Largo = 5 mm de base + espesor del chasis + 3 mm (con chasis de 3 mm → M3×12) |
| 13 | Orejas del MG90S → postes de la garra | M2 autorroscante | 2 | Vienen en la bolsa del MG90S (agujero Ø1.8) |
| 14 | Dedo A → estriado del MG90S | tornillo del horn | 1 | Viene con el MG90S |

## Otros consumibles
- 4 tuercas M7 + arandelas de Ø12.5 o más (vienen con los pots; el agujero del panel es de Ø11)
- 50 bolas de 6 mm (+ 22 si imprimes la probeta)
- Grasa o cinta PTFE para el buje de giro y las bolas
