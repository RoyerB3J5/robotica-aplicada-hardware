#!/usr/bin/env python3
"""Reconstruye TCP usando la FK de referencia y una fila CSV de simulacion."""
import ctypes,csv,math,sys
from pathlib import Path
rows=list(csv.DictReader(open(sys.argv[1],newline='')))
r=min(rows,key=lambda r:abs(float(r['t_s'])-float(sys.argv[2])))
code=Path(__file__).with_name('carro_h03_ros_mision.lua').read_text()
q=','.join(f"math.rad({float(r['q'+str(i)+'_deg'])})" for i in range(1,5))
code += f"""
local T=fk({{{q}}}); local ang=math.rad({float(r['th_real_deg'])})
local x={float(r['x_real'])}+math.cos(ang)*T[1][4]-math.sin(ang)*T[2][4]
local y={float(r['y_real'])}+math.sin(ang)*T[1][4]+math.cos(ang)*T[2][4]
print(string.format('TCP estimado por FK: %.9f %.9f %.9f',x,y,T[3][4]))
"""
lua=ctypes.CDLL('liblua5.1.so.0');lua.luaL_newstate.restype=ctypes.c_void_p
lua.luaL_openlibs.argtypes=[ctypes.c_void_p];lua.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lua.lua_pcall.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int];lua.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p];lua.lua_tolstring.restype=ctypes.c_char_p
st=lua.luaL_newstate();lua.luaL_openlibs(st);err=lua.luaL_loadstring(st,code.encode())
if not err: err=lua.lua_pcall(st,0,0,0)
if err: raise RuntimeError(lua.lua_tolstring(st,-1,None).decode())
