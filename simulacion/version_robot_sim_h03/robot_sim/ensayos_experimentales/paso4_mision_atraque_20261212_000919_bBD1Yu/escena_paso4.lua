-- Add-on de banco aislado: inserta el script de simulacion en escena nueva.
function sysCall_init()
    sim = require('sim')
    sim.setBoolParam(sim.boolparam_realtime_simulation, true)
    print('PASO4_TIEMPO_REAL='..tostring(sim.getBoolParam(sim.boolparam_realtime_simulation)))
    local archivo = assert(io.open(assert(os.getenv('RA_CONTROL_EXPERIMENTAL')), 'r'))
    local codigo = archivo:read('*a')
    archivo:close()
    local script = sim.createScript(sim.scripttype_simulation, codigo, 0, 'lua')
    local soporte = sim.createDummy(0.01)
    sim.setObjectAlias(soporte, 'Control_robot_sim_experimental')
    sim.setObjectParent(script, soporte, true)
    print('RA_EXPERIMENTAL_ESCENA_CREADA')
end
