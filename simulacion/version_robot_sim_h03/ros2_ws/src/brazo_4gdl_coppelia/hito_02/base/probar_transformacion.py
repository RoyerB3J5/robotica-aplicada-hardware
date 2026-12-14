#!/usr/bin/env python3
"""Ejecuta en Lua la función de proyección utilizada por el controlador."""
import ctypes, ctypes.util, re
from pathlib import Path
text = (Path(__file__).parent / 'control.lua').read_text()
function = re.search(r'local function enMarcoBase\(m, v\).*?\nend', text, re.S)
if function is None: raise SystemExit('FALLO: función no encontrada')
source = function.group() + """
local function check(m,v,x,y,z)
  local r = enMarcoBase(m,v)
  assert(math.abs(r[1]-x)<1e-9 and math.abs(r[2]-y)<1e-9 and math.abs(r[3]-z)<1e-9)
end
-- Identidad, giro en Z y rotación inclinada de 90° alrededor de Y.
check({1,0,0,0, 0,1,0,0, 0,0,1,0},{1,2,3},1,2,3)
check({0,-1,0,0, 1,0,0,0, 0,0,1,0},{1,0,0},0,-1,0)
check({0,0,1,0, 0,1,0,0, -1,0,0,0},{0,0,1},-1,0,0)
"""
lib = ctypes.CDLL(ctypes.util.find_library('lua5.3') or 'liblua5.3.so.0')
lib.luaL_newstate.restype=ctypes.c_void_p
lib.luaL_openlibs.argtypes=[ctypes.c_void_p]
lib.luaL_loadstring.argtypes=[ctypes.c_void_p,ctypes.c_char_p]; lib.luaL_loadstring.restype=ctypes.c_int
lib.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_void_p]; lib.lua_pcallk.restype=ctypes.c_int
lib.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p]; lib.lua_tolstring.restype=ctypes.c_char_p
lib.lua_close.argtypes=[ctypes.c_void_p]
state=lib.luaL_newstate(); lib.luaL_openlibs(state)
try:
    status=lib.luaL_loadstring(state,source.encode()) or lib.lua_pcallk(state,0,0,0,0,None)
    if status: raise SystemExit('FALLO: '+lib.lua_tolstring(state,-1,None).decode())
finally: lib.lua_close(state)
print('OK: proyección Lua en identidad, yaw e inclinación')
