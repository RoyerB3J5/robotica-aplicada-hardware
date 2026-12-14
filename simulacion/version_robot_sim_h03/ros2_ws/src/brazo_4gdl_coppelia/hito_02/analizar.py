"""Comprueba la respuesta física y guarda un gráfico junto al CSV."""
import csv
import math
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


mode, csv_name = sys.argv[1:]
path = Path(csv_name)
with path.open() as stream:
    rows = [{key: float(value) for key, value in row.items()} for row in csv.DictReader(stream)]
if not rows or rows[-1]["t_s"] < 8.9 or not all(
    math.isfinite(value) for row in rows for value in row.values()
):
    raise SystemExit("FALLO: ensayo incompleto o mediciones inválidas.")

figure, axes = plt.subplots(3, 1, sharex=True, figsize=(8, 6), layout="constrained")
times = [row["t_s"] for row in rows]
for axis, keys in zip(axes, (("referencia", "medicion"), ("error",), ("par_nm",))):
    for key in keys:
        axis.plot(times, [row[key] for row in rows], label=key)
    axis.grid(alpha=0.25)
    axis.legend()
units = "rad/s" if mode in ("rueda", "rueda_apoyada") else "rad"
axes[0].set_ylabel(units)
axes[1].set_ylabel(units)
axes[2].set_ylabel("N·m")
axes[2].set_xlabel("Tiempo de simulación [s]")
figure.suptitle("Rueda delantera izquierda" if mode in ("rueda", "rueda_apoyada") else "Articulación de cintura")
figure.savefig(path.with_suffix(".png"), dpi=150)
plt.close(figure)

if mode == "rueda_apoyada":
    limit = float(os.environ.get("RA_LIMITE", "0.0015"))
    stable = [r for r in rows if r["t_s"] >= 1]
    failures = []
    for key in ("contacto_di", "contacto_dd", "contacto_ti", "contacto_td"):
        count = sum(r[key] > 0 for r in stable)
        print(f"{key}: {count}/{len(stable)} muestras con contacto suelo")
        if not count:
            failures.append(f"sin evidencia de {key}")
    chassis_contacts = sum(r["contacto_chasis"] > 0 for r in stable)
    print(f"Contacto chasis-suelo: {chassis_contacts}/{len(stable)} muestras")
    print(f"Desplazamiento final: dx={rows[-1]['chasis_dx_m']:.4f} m, dy={rows[-1]['chasis_dy_m']:.4f} m")
    print(f"Lidar estación: inicial={rows[0]['lidar_m']:.4f} m, final={rows[-1]['lidar_m']:.4f} m (-1: sin detección)")
    lost = sum(r["lidar_m"] < 0 for r in rows)
    print(f"Lidar sin detección: {lost}/{len(rows)} muestras")
    if lost:
        failures.append("sensor perdió la estación")
    print(f"Velocidad medida: mínimo={min(r['medicion'] for r in rows):.4f}, máximo={max(r['medicion'] for r in rows):.4f} rad/s")
    peak = max(abs(r["par_nm"]) for r in rows)
    print(f"Par pico: {peak:.6f} N·m; límite: {limit:.6f} N·m")
    if peak <= 0.00001 or peak > limit * 1.05:
        failures.append("par medido fuera del límite")
    windows = (("positivo", 3, 3.9), ("negativo", 6, 6.9), ("parada", 8, 8.9))
    if os.environ.get("RA_CONTROL_CERO") == "1":
        windows = (("reposo 3 s", 3, 3.9), ("reposo 6 s", 6, 6.9), ("reposo 8 s", 8, 8.9))
    for label, start, stop in windows:
        segment = [r for r in rows if start <= r["t_s"] <= stop]
        error = max(abs(r["error"]) for r in segment)
        print(f"Error máximo {label}: {error:.4f} rad/s")
        if error > 0.30:
            failures.append(f"error {label} excede 0.30 rad/s")
    if chassis_contacts:
        failures.append("chasis en contacto con el suelo")
    if max(abs(r["chasis_dz_m"]) for r in rows) > 0.025 or min(r["chasis_vertical"] for r in rows) < 0.95:
        failures.append("chasis sin estabilidad")
    if failures:
        raise SystemExit("FALLO: " + "; ".join(failures))
    print(f"RESULTADO OK rueda_apoyada, {len(rows)} muestras")
    raise SystemExit(0)

tolerance, max_effort = (0.30, 0.0015) if mode == "rueda" else (0.05, 0.30)
for label, start, stop in (("positivo", 3, 3.9), ("negativo", 6, 6.9), ("parada", 8, 8.9)):
    segment = [row for row in rows if start <= row["t_s"] <= stop]
    maximum = max(abs(row["error"]) for row in segment)
    print(f"Error máximo ({label}): {maximum:.4f} {units}")
    if maximum > tolerance:
        raise SystemExit(f"FALLO: {label} excede {tolerance} {units}.")
peak_effort = max(abs(row["par_nm"]) for row in rows)
if not 0.00001 < peak_effort <= max_effort * 1.05:
    raise SystemExit(f"FALLO: par medido inesperado, {peak_effort:.4f} N·m.")
if max(abs(row["chasis_dz_m"]) for row in rows) > 0.025 or min(
    row["chasis_vertical"] for row in rows
) < 0.95:
    raise SystemExit("FALLO: el chasis perdió su apoyo o inclinación estable.")
print(f"RESULTADO OK {mode}, {len(rows)} muestras, par pico {peak_effort:.5f} N·m")
print(f"Gráfico: {path.with_suffix('.png')}")
