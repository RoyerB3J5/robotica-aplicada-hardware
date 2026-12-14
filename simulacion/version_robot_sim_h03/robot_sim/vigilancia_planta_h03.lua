-- Guardia local para una futura planta conectada al mux. No se conecta a ROS por si sola.
-- Tiempo monotono de pared proporcionado por el llamador, en segundos.
local M = {}
local function finito(x)
    return type(x) == 'number' and x == x and x ~= math.huge and x ~= -math.huge
end
function M.nueva(timeout)
    assert(finito(timeout) and timeout > 0, 'timeout invalido')
    local estado = {armada = false, tiempo = nil, v = 0, w = 0, timeout = timeout}
    function estado:parar()
        self.armada = false; self.tiempo = nil; self.v = 0; self.w = 0
    end
    function estado:recibir(v, w, ahora)
        if not finito(v) or not finito(w) or not finito(ahora) then self:parar(); return false end
        if self.tiempo and (ahora < self.tiempo or ahora - self.tiempo > self.timeout) then self:parar() end
        -- Orden cero fresca rearma; nunca aplicar orden distinta de cero en ese mismo paso.
        if not self.armada then
            if v == 0 and w == 0 then self.armada = true; self.tiempo = ahora end
            return false
        end
        self.v = math.max(-0.30, math.min(0.30, v))
        self.w = math.max(-2, math.min(2, w))
        self.tiempo = ahora
        return true
    end
    function estado:salida(ahora)
        if not finito(ahora) or not self.tiempo or ahora < self.tiempo or ahora - self.tiempo > self.timeout then
            self:parar()
        end
        return self.v, self.w, self.armada
    end
    return estado
end
return M
