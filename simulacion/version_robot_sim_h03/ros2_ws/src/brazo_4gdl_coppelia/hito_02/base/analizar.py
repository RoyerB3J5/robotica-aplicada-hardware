#!/usr/bin/env python3
import csv, math, sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(sys.argv[1]); rows=list(csv.DictReader(p.open()))
if len(rows)<80: raise SystemExit('FALLO: datos incompletos')
for r in rows:
    for k in r:
        if k!='phase': r[k]=float(r[k])
issues=[]
def segment(name): return [r for r in rows if r['phase']==name]
def avg(rs,k): return sum(r[k] for r in rs)/len(rs)
for phase, sign in [('avance',1),('retroceso',-1)]:
    s=segment(phase)[-8:]; v=avg(s,'v'); dx=s[-1]['x']-s[0]['x']; print(phase,'v=',v,'dx=',dx)
    if sign*v < 0.025 or sign*dx < 0.01: issues.append(phase+' sin desplazamiento o velocidad esperados')
    if any(sign*avg(s,k) < 0.5 for k in ('wheel_di','wheel_dd','wheel_ti','wheel_td')): issues.append(phase+' ruedas sin sentido esperado')
s=segment('giro')[-8:]; w=avg(s,'w'); dyaw=s[-1]['yaw']-s[0]['yaw']; print('giro w=',w,'dyaw=',dyaw)
if w < 0.1 or dyaw < 0.1 or avg(s,'wheel_di')>=0 or avg(s,'wheel_dd')<=0: issues.append('giro sin sentido esperado')
for phase in ('reposo','parada','silencio'):
    s=segment(phase)[-5:]; v=abs(avg(s,'v')); w=abs(avg(s,'w')); print(phase,'v=',v,'w=',w)
    if max(abs(r['v']) for r in s)>0.04 or max(abs(r['w']) for r in s)>0.25 or max(abs(r[k]) for r in s for k in ('wheel_di','wheel_dd','wheel_ti','wheel_td'))>1.4: issues.append(phase+' sin detenerse')
s=segment('saturacion')[-5:]; print('saturación v=', avg(s,'v'), 'ruedas=', avg(s,'wheel_di'), avg(s,'wheel_dd'))
if avg(s,'v') < 0.15 or abs(avg(s,'v')) > 0.36 or min(avg(s,'wheel_di'),avg(s,'wheel_dd')) < 4 or max(abs(r[k]) for r in s for k in ('wheel_di','wheel_dd','wheel_ti','wheel_td')) > 12.5: issues.append('saturación excedida')
if min(r['vertical'] for r in rows) < 0.95 or max(abs(r['z']-rows[0]['z']) for r in rows) > 0.025: issues.append('chasis inestable')
s=segment('reposo'); front=avg(s[-5:],'scan_front'); nearest=avg(s[-5:],'scan_min'); print('lidar frente=',front,'mínimo=',nearest)
if not (0.85<front<1.15 and 0.1<nearest<0.9): issues.append('lidar frente u obstáculo cercano inconsistente')
scanpath=p.with_name(p.stem+'_scan.csv')
with scanpath.open() as f: scans=list(csv.DictReader(f))
if not scans: issues.append('sin escaneos completos')
else:
    r=float(scans[0]['range_20'])
    print('lidar a -0,5 rad (obstáculo delante de estación B)=',r)
    behind=avg(segment('reposo')[-5:],'scan_behind')
    print('control estación B sin bloque a -0,5 rad=', behind)
    if not (0.65 < r < 0.85 and 1.05 < behind < 1.30 and r < behind): issues.append('control independiente de oclusión fallido')
fig,axs=plt.subplots(3,1,sharex=True,layout='constrained'); t=[r['t'] for r in rows]
for ax,keys in zip(axs, [('cmd_v','v'),('cmd_w','w'),('x','y','yaw')]):
    for k in keys: ax.plot(t,[r[k] for r in rows],label=k)
    ax.legend(); ax.grid(alpha=.3)
axs[-1].set_xlabel('tiempo [s]'); fig.savefig(p.with_suffix('.png')); plt.close(fig)
if issues: raise SystemExit('FALLO: '+'; '.join(issues))
print('OK:',len(rows),'muestras')
