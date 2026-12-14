"""Prueba sin simulador: compilacion Lua 5.1 y rechazo IK inalcanzable."""
import ctypes
import sys
from pathlib import Path

lua = ctypes.CDLL('liblua5.1.so.0')
lua.luaL_newstate.restype = ctypes.c_void_p
lua.luaL_openlibs.argtypes = [ctypes.c_void_p]
lua.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lua.lua_pcall.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
lua.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
lua.lua_tolstring.restype = ctypes.c_char_p
lua.lua_close.argtypes = [ctypes.c_void_p]
source = Path(__file__).with_name(sys.argv[1] if len(sys.argv)>1 else 'carro_h03_experimental.lua').read_text(encoding='utf-8')
if 'carro_h03_ros_mision.lua' in (sys.argv[1:] or []):
    source = source.replace('local function iniciar_brazo(o, e)', 'function iniciar_brazo(o, e)', 1)
    source = source.replace('local function paso_brazo(t)', 'function paso_brazo(t)', 1)
    source = source.replace('local function revisar_guardia_navegacion(armado)', 'function revisar_guardia_navegacion(armado)', 1)
    source = source.replace('local ros, guardia, reloj, objetivos_ros, velocidades_ros, pubs_ros, subs_ros, ultima_publicacion_ros, apertura_objetivo', '', 1)
    source = source.replace('local nav_destino, nav_activa, nav_motivo, nav_v, nav_w, modo_ros, modo_recibido', 'nav_destino, nav_activa, nav_motivo, nav_v, nav_w, modo_ros, modo_recibido', 1)
guard = Path(__file__).with_name('vigilancia_planta_h03.lua').read_text(encoding='utf-8')
program = "sim={addStatusbarMessage=function(_) end}\n" + source + "\nassert(ik({100,100,100},{0,0,0,0}) == nil, 'IK inalcanzable debe fallar')\n"
program += "\nlocal guard = (function()\n" + guard + "\nend)()\n" + """
local g = guard.nueva(0.5)
assert(not g:recibir(0.1, 0, 0))
local v,w,armada = g:salida(0); assert(v==0 and w==0 and not armada)
assert(not g:recibir(0, 0, 0.1)); assert(g:recibir(0.1, 0.2, 0.2))
v,w,armada=g:salida(0.3); assert(v==0.1 and w==0.2 and armada)
v,w,armada=g:salida(0.8); assert(v==0 and w==0 and not armada)
assert(not g:recibir(0.2, 0, 0.9)); assert(not g:recibir(0, 0, 1))
assert(g:recibir(0.2, 0, 1.1)); g:parar()
v,w,armada=g:salida(1.2); assert(v==0 and w==0 and not armada)
assert(not g:recibir(0/0, 0, 1.3)); assert(not g:recibir(0, 0, 1.4))
assert(g:recibir(0.1, 0, 1.5)); v,w,armada=g:salida(1.4)
assert(v==0 and w==0 and not armada)
"""
if 'carro_h03_ros_mision.lua' in (sys.argv[1:] or []):
    clock_source = Path(__file__).with_name('reloj_monotono_h03.lua').read_text(encoding='utf-8')
    program += "\nlocal reloj_test = (function()\n" + clock_source + "\nend)()\n"
    program += """
assert(reloj_test.parsear('123.45 20.00') == 123.45)
assert(not pcall(reloj_test.parsear, 'no disponible'))
assert(not pcall(reloj_test.parsear, '123xyz'))
assert(not pcall(reloj_test.parsear, '123.45 20.00 basura'))
assert(not pcall(reloj_test.parsear, '123.45'))
local abierto=io.open; io.open=function() return nil,'sin permiso' end
assert(not pcall(reloj_test.leer)); io.open=abierto
local r1=reloj_test.leer(); local r2=reloj_test.leer(); assert(r2>=r1)
-- El salto ficticio del reloj UTC no cambia los plazos de la guardia.
local local_guard=guard.nueva(0.5); local utc=5000
assert(not local_guard:recibir(0,0,100))
assert(local_guard:recibir(0.02,0,100.1)); utc=utc+2.4
local vl,wl,armed=local_guard:salida(100.2); assert(armed and vl==0.02)
vl,wl,armed=local_guard:salida(100.7); assert(not armed and vl==0 and wl==0)
assert(not local_guard:recibir(0.02,0,100.8))

-- Ejercitar callbacks reales con reloj simulado independiente de UTC.
local mono, utc = 100, 5000
reloj = {leer=function() return mono end}; sim.getSystemTime=function() error('no usar hora UTC') end
guardia=guard.nueva(0.5); _G.v=0; _G.w=0; con_tubo=false
q_brazo={0,0,0,0}; objetivos_ros={0,0,0,0}; ap_garra=0; apertura_objetivo=0
onModoRos({data='AUTO,ninguna'}); assert(modo_recibido == 100)
onVelocidadAutorizada({linear={x=0},angular={z=0}})
mono=100.1; onVelocidadAutorizada({linear={x=0.02},angular={z=0}})
utc=utc+2.4; mono=100.2; onModoRos({data='AUTO,ninguna'})
onVelocidadAutorizada({linear={x=0.02},angular={z=0}})
local vv,ww,aa=guardia:salida(mono); assert(aa and vv==0.02 and modo_recibido==mono)
mono=100.8; vv,ww,aa=guardia:salida(mono); assert(not aa and vv==0 and ww==0)
nav_activa=true; fase='nav'; nav_v=0.1; nav_w=0.2; revisar_guardia_navegacion(true)
assert(nav_activa and fase=='nav' and nav_v==0.1)
revisar_guardia_navegacion(false)
assert(not nav_activa and fase=='bloqueado' and nav_motivo=='guardia_sin_rearme' and nav_v==0 and nav_w==0)
revisar_guardia_navegacion(true); assert(not nav_activa and fase=='bloqueado')
-- Fallo en callback real: parada local inmediata, fallo visible y enclavado.
_G.v=0.1; _G.w=0.2; q_brazo={0.1,0.2,0.3,0.4}; objetivos_ros={1,1,1,1}
nav_activa=true; nav_v=0.1; nav_w=0.2; fase='nav'; nav_destino='A'
local publicados={}; ros={publish=function(pub,msg) publicados[pub]=msg.data or msg end}
pubs_ros={auto='auto',nav='nav',guardia='guardia'}
reloj.leer=function() error('sin reloj') end
onVelocidadAutorizada({linear={x=0.1},angular={z=0.2}})
assert(_G.v==0 and _G.w==0 and not nav_activa and fase=='bloqueado' and nav_motivo=='reloj_monotono_fallido')
assert(objetivos_ros[1]==q_brazo[1] and objetivos_ros[4]==q_brazo[4])
assert(publicados.nav=='error,reloj_monotono_fallido,A' and publicados.guardia=='desarmada,reloj_monotono_fallido')
reloj.leer=function() return 101 end; onVelocidadAutorizada({linear={x=0},angular={z=0}})
local _,_,rearmada=guardia:salida(101); assert(not rearmada and not nav_activa)

local r={{0,-1,0},{1,0,0},{0,0,1}}
local p=objetivo_tcp_para_tubo({1,2,0.07},r,{0.001,0.002,-0.03})
assert(math.abs(p[1]-1.002)<1e-10 and math.abs(p[2]-1.999)<1e-10 and math.abs(p[3]-0.10)<1e-10)
local destino={0.8,0.765,0.02}
assert(comprobar_colocacion({0.8,0.765,0.07},destino,1))
assert(not comprobar_colocacion({0.796790166,0.764903104,0.069999999},destino,1))
assert(not comprobar_colocacion({0.8,0.765,0.074},destino,1))
assert(not comprobar_colocacion({0.8,0.765,0.07},destino,math.cos(math.rad(4))))
odo={0.8,0.61,math.pi/2}; q_brazo=assert(ik(P_TRANSPORTE,{0,0,0,0}))
con_tubo=true; tubo_offset={0.001,0.0005,-0.03}
assert(iniciar_brazo(MISION[2],ESTACIONES.B), 'plan de entrega debe existir')
local objetivo=acciones[3].p
local q=assert(ik(objetivo,q_brazo)); local T=fk(q)
local tx=T[1][4]+T[1][1]*tubo_offset[1]+T[1][2]*tubo_offset[2]+T[1][3]*tubo_offset[3]
local ty=T[2][4]+T[2][1]*tubo_offset[1]+T[2][2]*tubo_offset[2]+T[2][3]*tubo_offset[3]
local tz=T[3][4]+T[3][1]*tubo_offset[1]+T[3][2]*tubo_offset[2]+T[3][3]*tubo_offset[3]
assert(math.sqrt((tx-0.155)^2+ty^2+(tz-0.07)^2)<0.0003, 'plan no compensa offset')
-- Recorrer los tramos que se usan en A y B con paso de 50 ms. Los simuladores
-- de handles no comprueban colisiones ni contacto fisico.
sim.setJointPosition=function() end; sim.setObjectOrientation=function() end
H={q={1,2,3,4},engranaje=1,marco=1,dedo_A=1,dedo_B=1}; robot=1
q_transporte=assert(ik(P_TRANSPORTE,{0,0,0,0})); print(string.format('TRANSPORTE_GRADOS %.9f %.9f %.9f %.9f',math.deg(q_transporte[1]),math.deg(q_transporte[2]),math.deg(q_transporte[3]),math.deg(q_transporte[4]))); q_brazo={q_transporte[1],q_transporte[2],q_transporte[3],q_transporte[4]}
ap_garra=AP_ABIERTA; con_tubo=false; odo={1.11,0.30,0}
local tiempo=0
local function ejecutar_acciones(lista)
    acciones=lista; accion=nil
    for paso=1,1000 do
        local resultado=paso_brazo(tiempo)
        assert(resultado~=nil,'IK fallo durante trayectoria')
        if resultado then return end
        tiempo=tiempo+0.05
    end
    error('tiempo agotado en trayectoria')
end
assert(iniciar_brazo(MISION[1],ESTACIONES.A),'toma nominal inalcanzable')
local toma=acciones; ejecutar_acciones({toma[2],toma[3],toma[4]})
ap_garra=AP_TUBO; ejecutar_acciones({toma[7],toma[8],toma[9]})
con_tubo=true; tubo_offset={0.001,0.0005,-0.03}; odo={0.8,0.61,math.pi/2}
assert(iniciar_brazo(MISION[2],ESTACIONES.B),'entrega nominal inalcanzable')
local entrega=acciones; ejecutar_acciones({entrega[1],entrega[2],entrega[3]})
con_tubo=false; ejecutar_acciones({entrega[6],entrega[7],entrega[8],entrega[9]})

"""
state = lua.luaL_newstate()
assert state
try:
    lua.luaL_openlibs(state)
    result = lua.luaL_loadstring(state, program.encode())
    if result == 0:
        result = lua.lua_pcall(state, 0, 0, 0)
    if result:
        raise RuntimeError(lua.lua_tolstring(state, -1, None).decode())
    print('OK: Lua 5.1, IK inalcanzable y vigilancia local')
finally:
    lua.lua_close(state)
