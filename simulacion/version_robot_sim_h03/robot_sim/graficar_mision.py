"""
graficar_mision.py - Figuras de la etapa 5 (misión con un obstáculo en el camino).
Uso:  python graficar_mision.py C:/robot_sim/
Lee resultado_mision.csv y guarda mision_resumen.png:
  (a) trayectoria del carro en el área, con las estaciones;
  (b) ángulos de las 4 articulaciones del brazo en el tiempo;
  (c) apertura de la garra y momento en que lleva el tubo.
"""
import sys, os, csv, math
import matplotlib.pyplot as plt

ESTACIONES = {'A': dict(cara=(1.30, 0.30), normal=180, ancho=0.20, fondo=0.08),
              'B': dict(cara=(0.80, 0.80), normal=-90, ancho=0.20, fondo=0.08)}
car = sys.argv[1] if len(sys.argv) > 1 else '.'
d = list(csv.DictReader(open(os.path.join(car, 'resultado_mision.csv'), encoding='utf-8')))
f = lambda k: [float(r[k]) for r in d]
t, xr, yr = f('t_s'), f('x_real'), f('y_real')
q = [f(f'q{i}_deg') for i in range(1, 5)]
gar, tubo = f('garra_deg'), f('con_tubo')
fase = [r['fase'] for r in d]
fin = max(i for i, r in enumerate(d) if r['fase'] != 'nav' or int(r['paso']) <= 2) + 1

fig = plt.figure(figsize=(14, 8))
gs = fig.add_gridspec(2, 2, width_ratios=[1.2, 1], height_ratios=[1.4, 1])
ax = fig.add_subplot(gs[:, 0])
ax.plot([0, 1.4, 1.4, 0, 0], [0, 0, 0.9, 0.9, 0], 'k-', lw=1)
for x, y in ((0.1, 0.1), (1.3, 0.1), (1.3, 0.8), (0.1, 0.8)):
    ax.add_patch(plt.Rectangle((x - 0.04, y - 0.04), 0.08, 0.08, color='0.25'))
for k, e in ESTACIONES.items():
    n = math.radians(e['normal']); nx, ny = math.cos(n), math.sin(n); tx, ty = -ny, nx
    cx, cy = e['cara']; a, fo = e['ancho'] / 2, e['fondo']
    ax.add_patch(plt.Polygon([(cx + tx * a, cy + ty * a), (cx - tx * a, cy - ty * a), (cx - tx * a - nx * fo, cy - ty * a - ny * fo),
                              (cx + tx * a - nx * fo, cy + ty * a - ny * fo)], color='#EF9F27', alpha=0.85))
    gf, ga = 0.05, 0.06                           # gradilla delante del tablero
    ax.add_patch(plt.Polygon([(cx + tx * ga, cy + ty * ga), (cx - tx * ga, cy - ty * ga), (cx - tx * ga + nx * gf, cy - ty * ga + ny * gf),
                              (cx + tx * ga + nx * gf, cy + ty * ga + ny * gf)], color='#85B7EB', alpha=0.9))
    ax.plot(cx + nx * 0.035, cy + ny * 0.035, 'o', mfc='none', mec='k', ms=4)
    ax.text(cx - nx * fo / 2, cy - ny * fo / 2, k, ha='center', va='center', fontsize=12, weight='bold')
lleva = [i for i in range(fin) if tubo[i] > 0.5]
fo_ = os.path.join(car, 'resumen_obstaculos.csv')
if os.path.exists(fo_):
    primero = {'real': True, 'estimado': True, 'paso': True}
    for r in csv.DictReader(open(fo_)):
        v = [float(r[k]) for k in ('x0', 'y0', 'x1', 'y1', 'x2', 'y2', 'x3', 'y3')]
        if r['tipo'] == 'real':
            ax.add_patch(plt.Polygon(list(zip(v[0::2], v[1::2])), color='0.45', label='obstáculo (real)' if primero['real'] else None)); primero['real'] = False
        elif r['tipo'] == 'estimado':
            qq = list(zip(v[0::2], v[1::2])); qq.append(qq[0])
            ax.plot(*zip(*qq), '--', color='tab:pink', lw=1.2, label='obstáculo estimado por el LiDAR' if primero['estimado'] else None); primero['estimado'] = False
        else:
            ax.plot(v[0], v[1], 'D', color='tab:cyan', ms=5, label='puntos de paso del desvío' if primero['paso'] else None); primero['paso'] = False
ax.plot(xr[:fin], yr[:fin], color='tab:blue', lw=1.5, label='trayectoria del carro')
ax.plot([xr[i] for i in lleva], [yr[i] for i in lleva], '.', color='tab:red', ms=2, label='llevando el tubo')
ax.set_aspect('equal'); ax.grid(alpha=.3); ax.legend(fontsize=8, loc='lower left')
ax.set_xlabel('x (m)'); ax.set_ylabel('y (m)'); ax.set_title('(a) Misión: coger en A y dejar en B')

def sombrear(a):
    i = 0
    while i < fin:
        if fase[i] == 'brazo':
            j = i
            while j < fin and fase[j] == 'brazo': j += 1
            a.axvspan(t[i], t[j - 1], color='tab:green', alpha=0.12); i = j
        else: i += 1
a1 = fig.add_subplot(gs[0, 1])
for i, c in enumerate(['tab:blue', 'tab:orange', 'tab:green', 'tab:red']):
    a1.plot(t[:fin], q[i][:fin], color=c, label=f'q{i + 1}')
sombrear(a1); a1.grid(alpha=.3); a1.legend(fontsize=8, ncol=4); a1.set_ylabel('ángulo (°)')
a1.set_title('(b) Articulaciones del brazo (verde = brazo trabajando)')
a2 = fig.add_subplot(gs[1, 1], sharex=a1)
a2.plot(t[:fin], gar[:fin], color='tab:purple', label='giro de cada dedo (apertura)')
a2.fill_between(t[:fin], 0, [22 * x for x in tubo[:fin]], color='tab:red', alpha=0.12, label='tubo sujeto')
sombrear(a2); a2.grid(alpha=.3); a2.legend(fontsize=8); a2.set_xlabel('t (s)'); a2.set_ylabel('apertura (°)')
a2.set_title('(c) Garra')
plt.tight_layout(); plt.savefig(os.path.join(car, 'mision_resumen.png'), dpi=140)
print('Guardado:', os.path.join(car, 'mision_resumen.png'))
