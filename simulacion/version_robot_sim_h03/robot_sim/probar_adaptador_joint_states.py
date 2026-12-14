#!/usr/bin/env python3
"""Pruebas deterministas de marcas, antiguedad, reinicios y cambios de reloj."""
from adaptador_joint_states import Agrupador, NAMES

def msg(stamp,q=0.1,dq=0.2):
    sec,ns=divmod(stamp,1_000_000_000)
    return f'{sec},{ns},{q},{dq},0.3'
def group(g, stamp, mono, now):
    return [g.receive(i,msg(stamp,i+0.1,i+0.2),mono,now) for i in range(4)]
base=100_000_000_000; g=Agrupador(); g.simulation('5',1.0,base)
# Valores y nombres se propagan sin cambios; mismo sello en las cuatro muestras.
r=group(g,base,1.0,base); m=r[-1]
assert all(x is None for x in r[:-1]) and m is not None
assert m.name==list(NAMES) and list(m.position)==[.1,1.1,2.1,3.1]
assert list(m.velocity)==[.2,1.2,2.2,3.2] and len(m.effort)==0
assert (m.header.stamp.sec,m.header.stamp.nanosec)==(100,0)
# Repetir un sello publicado, incluso tras caducar el cache, no vuelve a emitir.
g.simulation('6',1.7,base+700_000_000)
assert all(x is None for x in group(g,base,1.7,base+700_000_000))
# Un conjunto entero atrasado no debe pasar aunque llegue simultaneo.
assert all(x is None for x in group(g,base+100_000_000,1.7,base+700_000_000))
# Mensajes demasiado futuros y no finitos se rechazan.
assert all(x is None for x in group(g,base+900_000_000,1.7,base+700_000_000))
for i in range(4): assert g.receive(i,msg(base+700_000_000,float('nan')),1.7,base+700_000_000) is None
# Reinicio invalida muestras anteriores aunque su sello aun parezca reciente.
old=base+710_000_000; now=base+720_000_000
g.receive(0,msg(old),1.71,old)
g.simulation('0',1.72,now)
assert all(x is None for x in group(g,old,1.72,now))
new=base+730_000_000; assert group(g,new,1.73,new)[-1] is not None
# Al retroceder reloj de pared no se emite hasta superar el ultimo sello.
g.simulation('1',1.74,base-1_000_000_000)
assert all(x is None for x in group(g,base-1_000_000_000,1.74,base-1_000_000_000))
# Salto hacia delante invalida los fragmentos recibidos antes de la correccion.
g=Agrupador(); g.simulation('2',2.0,base); g.receive(0,msg(base),2.0,base)
g.simulation('2.1',2.1,base+2_400_000_000)
assert all(x is None for x in group(g,base,2.1,base+2_400_000_000))
next_stamp=base+2_410_000_000; assert group(g,next_stamp,2.11,next_stamp)[-1] is not None
# Duplicado ambiguo y ausencia de reloj de simulacion fresco no producen salida.
g=Agrupador(); g.simulation('1',1,base); g.receive(0,msg(base),1,base); g.receive(0,msg(base),1,base)
assert all(g.receive(i,msg(base),1,base) is None for i in range(1,4))
assert all(x is None for x in group(g,base+1_000_000_000,2,base+1_000_000_000))
print('OK: muestra completa y rechazos de atraso, repeticion, salto, reinicio y falta de reloj')
