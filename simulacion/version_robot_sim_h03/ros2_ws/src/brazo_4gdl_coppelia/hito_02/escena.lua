local function bloque(alias, dimensions, position, color)
    local handle = sim.createPrimitiveShape(sim.primitiveshape_cuboid, dimensions, 0)
    sim.setObjectAlias(handle, alias)
    sim.setObjectPosition(handle, -1, position)
    sim.setObjectInt32Param(handle, sim.shapeintparam_static, 1)
    sim.setObjectInt32Param(handle, sim.shapeintparam_respondable, 1)
    sim.setShapeColor(handle, nil, sim.colorcomponent_ambient_diffuse, color)
    return handle
end

function sysCall_init()
    sim = require('sim')
    local importer = require('simURDF')
    local model = importer.import(assert(os.getenv('RA_URDF_TMP')), 104)
    local joints = sim.getObjectsInTree(sim.handle_scene, sim.object_joint_type, 0)
    assert(#joints == 10, 'Se requieren cuatro ruedas, cuatro articulaciones y dos dedos')

    local handles = {}
    for _, handle in ipairs(joints) do
        local alias = sim.getObjectAlias(handle)
        handles[alias] = handle
        sim.setJointMode(handle, sim.jointmode_dynamic, 0)
        if alias:match('^giro_rueda_') then
            sim.setJointInterval(handle, true, {0, 0})
        end
    end
    for _, name in ipairs({'giro_rueda_del_izq', 'giro_rueda_del_der', 'giro_rueda_tras_izq', 'giro_rueda_tras_der',
        'q1_cintura', 'q2_hombro', 'q3_codo', 'q4_muneca', 'garra_dedo_A', 'garra_dedo_B'}) do
        assert(handles[name], 'Falta articulacion importada: ' .. name)
    end
    local chassis = sim.getObject('/chasis_respondable', {noError=true})
    if chassis == -1 then chassis = sim.getObject('/chasis') end
    local tcp = sim.getObject('/tcp_joint')
    local tcpPose = sim.getObjectPosition(tcp, -1)
    assert(math.abs(tcpPose[1] - 0.03) < 1e-4 and math.abs(tcpPose[2]) < 1e-4
        and math.abs(tcpPose[3] - 0.5576) < 1e-4,
        string.format('TCP de montaje inesperado: %.4f %.4f %.4f', table.unpack(tcpPose)))

    local defaultFloor = sim.getObject('/Floor', {noError=true})
    if defaultFloor ~= -1 and (os.getenv('RA_ENSAYO') == 'rueda_apoyada' or os.getenv('RA_ENSAYO') == 'base') then
        sim.setObjectInt32Param(defaultFloor, sim.shapeintparam_respondable, 0)
    end
    local floor = bloque('Suelo_banco', {4, 4, 0.04}, {0, 0, -0.019}, {0.6, 0.63, 0.66})
    local station = bloque('Estacion_A', {0.3, 0.5, 0.35}, {1.26, 0.04, 0.175}, {0.16, 0.46, 0.68})
    local stationB = bloque('Estacion_B', {0.3, 0.5, 0.35}, {1.26, -0.65, 0.175}, {0.25, 0.57, 0.38})
    if os.getenv('RA_ENSAYO') == 'base' then
        bloque('Obstaculo_ocultacion', {0.1, 0.1, 0.3}, {0.8, -0.375, 0.15}, {0.7, 0.3, 0.15})
    end
    local sensor = sim.createProximitySensor(sim.proximitysensor_ray_subtype, 16, 5,
        {0,0,0,0,0,0,0,0}, {0,5,0,0,0,0,0,0,0,0,0,0,0,0,0})
    sim.setObjectAlias(sensor, 'lidar_virtual')
    -- El eje Z del sensor es el rayo. Un ligero giro evita la alineaciÃ³n exacta con X.
    local c, s = math.cos(0.025), math.sin(0.025)
    sim.setObjectMatrix(sensor, -1, {-s,0,c,0.11, c,0,s,0, 0,1,0,0.065})
    sim.setObjectParent(sensor, chassis, true)
    local detected, distance = sim.checkProximitySensor(sensor, station)
    assert(detected == 1 and math.abs(distance - 1) < 0.02, 'La estaciÃ³n A debe verse a 1 m')
    local detectedB = sim.checkProximitySensor(sensor, stationB)
    assert(detectedB == 0, 'El sensor no debe detectar la estaciÃ³n B fuera del haz')
    print('RA_LIDAR_CONTROL_NEGATIVO', detectedB)
    -- Banco H03 aislado; las estaciones H02 y su comprobación LiDAR permanecen.
    if os.getenv('RA_ENSAYO') == 'base' and os.getenv('RA_PINZA_H03') == '1' then
        handles.h03_a = bloque('H03_Estacion_A', {0.30, 0.50, 0.08}, {0.31, 0, 0.04}, {0.18, 0.48, 0.72})
        handles.h03_b = bloque('H03_Estacion_B', {0.30, 0.50, 0.08}, {0.31, -0.65, 0.04}, {0.25, 0.58, 0.38})
        local tubo = sim.createPrimitiveShape(sim.primitiveshape_cylinder, {0.016, 0.016, 0.089}, 0)
        sim.setObjectAlias(tubo, 'H03_Tubo')
        sim.setObjectPosition(tubo, -1, {0.19, -0.0095, 0.1245})
        -- Objeto cinemático, sin contacto físico: el agarre es una unión por evento.
        sim.setObjectInt32Param(tubo, sim.shapeintparam_static, 1)
        sim.setObjectInt32Param(tubo, sim.shapeintparam_respondable, 0)
        sim.setShapeColor(tubo, nil, sim.colorcomponent_ambient_diffuse, {0.95, 0.35, 0.25})
        local tapa = sim.createPrimitiveShape(sim.primitiveshape_cylinder, {0.016, 0.016, 0.003}, 0)
        sim.setObjectAlias(tapa, 'H03_Tapa_referencia')
        sim.setObjectPosition(tapa, -1, {0.19, -0.0095, 0.1705})
        sim.setObjectInt32Param(tapa, sim.shapeintparam_static, 1)
        sim.setObjectInt32Param(tapa, sim.shapeintparam_respondable, 0)
        sim.setObjectSpecialProperty(tapa, 0)
        sim.setShapeColor(tapa, nil, sim.colorcomponent_ambient_diffuse, {0.15, 0.25, 0.85})
        sim.setObjectParent(tapa, tubo, true)
        if os.getenv('RA_PINZA_INICIO_B') == '1' then
            sim.setObjectPosition(tubo, -1, {0.19, -0.6595, 0.1245})
            local root = chassis
            while sim.getObjectParent(root) ~= -1 do root = sim.getObjectParent(root) end
            local pos = sim.getObjectPosition(root, -1)
            sim.setObjectPosition(root, -1, {pos[1], pos[2] - 0.65, pos[3]})
        end
        handles.h03_tubo, handles.h03_tcp = tubo, tcp
    end
    if os.getenv('RA_ENSAYO') == 'rueda' then
        -- Banco de rueda suspendida. La tracciÃ³n sobre el piso se validarÃ¡ con la base completa.
        local position = sim.getObjectPosition(chassis, -1)
        position[3] = position[3] + 0.035
        sim.setObjectPosition(chassis, -1, position)
        sim.setObjectInt32Param(chassis, sim.shapeintparam_static, 1)
        bloque('Soporte_delantero', {0.035, 0.095, 0.12}, {0.05, 0, 0.06}, {0.86, 0.49, 0.18})
        bloque('Soporte_trasero', {0.035, 0.095, 0.12}, {-0.05, 0, 0.06}, {0.86, 0.49, 0.18})
    end
    sim.setBoolParam(sim.boolparam_dynamics_handling_enabled, true)
    if os.getenv('RA_VISUAL') == '1' then
        sim.setBoolParam(sim.boolparam_realtime_simulation, true)
    end

    if os.getenv('RA_ENSAYO') == 'base' then
        local root = chassis
        while sim.getObjectParent(root) ~= -1 do root = sim.getObjectParent(root) end
        handles.robot = root
    end
    handles.chassis = chassis
    handles.suelo = floor
    handles.sensor = sensor
    handles.estacion = station
    if os.getenv('RA_ENSAYO') == 'base' then handles.estacionB = stationB end
    if os.getenv('RA_ENSAYO') == 'rueda_apoyada' then
    for _, shape in ipairs(sim.getObjectsInTree(sim.handle_scene, sim.object_shape_type, 0)) do
        local alias = sim.getObjectAlias(shape)
        print('RA_FORMA', alias, shape)
        for _, name in ipairs({'rueda_del_izq', 'rueda_del_der', 'rueda_tras_izq', 'rueda_tras_der'}) do
            if alias == name .. '_respondable' then handles[name .. '_forma'] = shape end
        end
    end
    end
    local header = {}
    for alias, handle in pairs(handles) do
        header[#header+1] = string.format('%s=%d', alias, handle)
    end
    local source = assert(io.open(assert(os.getenv('RA_CONTROL')), 'r'))
    local code = table.concat(header, '\n') .. '\n' .. source:read('*a')
    source:close()
    local script = sim.createScript(sim.scripttype_simulation, code, 0, 'lua')
    local holder = sim.createDummy(0.01)
    sim.setObjectAlias(holder, 'Ensayo_dinamico')
    sim.setObjectParent(script, holder, true)
    sim.setObjectSelection({})
    print(string.format('RA_ESCENA %s ruedas=4 juntas_brazo=4 dedos=2 tcp_z=%.4f lidar=%.4f',
        model, tcpPose[3], distance))
end

if os.getenv('RA_ENSAYO') == 'base' then
    local inicializar = sysCall_init
    function sysCall_init()
        local ok, err = xpcall(inicializar, debug.traceback)
        if not ok then
            local f = io.open(assert(os.getenv('RA_DEBUG')), 'a')
            if f then f:write('escena: ' .. tostring(err) .. '\n'); f:close() end
            error(err)
        end
    end
end
