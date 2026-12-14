-- Banco cinemático de prueba; no representa dinámica ni seguridad del prototipo.
function sysCall_init()
    sim = require('sim')
    local importer = require('simURDF')
    local model = importer.import(assert(os.getenv('RA_URDF_TMP')), 104)
    local joints = sim.getObjectsInTree(sim.handle_scene, sim.object_joint_type, 0)
    assert(#joints == 6, 'Se requieren cuatro articulaciones del brazo y dos dedos')
    sim.setBoolParam(sim.boolparam_dynamics_handling_enabled, false)
    for _, h in ipairs(joints) do
        sim.setJointMode(h, sim.jointmode_kinematic, 0)
        if sim.getObjectAlias(h) == 'q1_cintura' then joint = h end
    end
    assert(joint, 'No se encontró q1_cintura')
    -- Situar el banco de rayos alejado del brazo importado.
    wall = sim.createPrimitiveShape(sim.primitiveshape_cuboid, {0.1, 2, 2}, 0)
    -- El desplazamiento lateral evita que el rayo central caiga en la unión de triángulos.
    sim.setObjectPosition(wall, -1, {1.05, 3.3, 0.5})
    sensor = sim.createProximitySensor(sim.proximitysensor_ray_subtype, 16, 5,
        {0,0,0,0,0,0,0,0}, {0,5,0,0,0,0,0,0,0,0,0,0,0,0,0})
    sim.setObjectPosition(sensor, -1, {0,3,0.5})
    local f = assert(io.open(assert(os.getenv('RA_BRIDGE')), 'r'))
    local code = string.format('joint=%d; sensor=%d; wall=%d\n', joint, sensor, wall) .. f:read('*a')
    f:close()
    local script = sim.createScript(sim.scripttype_simulation, code, 0, 'lua')
    local holder = sim.createDummy(0.01)
    sim.setObjectParent(script, holder, true)
    print('RA_LISTO', model, #joints)
end
