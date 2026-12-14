-- Linux/WSL: /proc/uptime mide tiempo transcurrido, no hora UTC.
-- Si no se puede leer o interpretar, fallar cerrado; nunca usar hora de pared.
local M = {}
function M.parsear(linea)
    assert(type(linea) == 'string', 'reloj_monotono_sin_datos')
    local primero, segundo = linea:match('^%s*(%d+%.?%d*)%s+(%d+%.?%d*)%s*$')
    local valor, inactivo = tonumber(primero), tonumber(segundo)
    assert(valor and inactivo and valor == valor and valor < math.huge and inactivo < math.huge, 'reloj_monotono_invalido')
    return valor
end
function M.leer()
    local f, err = io.open('/proc/uptime', 'r')
    assert(f, 'reloj_monotono_no_disponible: '..tostring(err))
    local linea = f:read('*l')
    f:close()
    return M.parsear(linea)
end
return M
