-- Banco geométrico estático del Hito 03; no manda movimiento ni controla hardware.
local rad = math.pi / 180
local poses = {
    -- Elevar el tubo sin invertirlo; esta postura no pretende plegar el brazo.
    viaje = {0, 35.435898, 70.361774, 74.202327},
    aproximacion = {0, 35.435898, 70.361774, 74.202327},
    toma = {0, 39.258043, 76.065809, 64.676148},
    entrega = {0, 39.258043, 76.065809, 64.676148},
}

local function bloque(nombre, tamano, posicion, color)
    local h = sim.createPrimitiveShape(sim.primitiveshape_cuboid, tamano, 0)
    sim.setObjectAlias(h, nombre)
    sim.setObjectPosition(h, -1, posicion)
    sim.setObjectInt32Param(h, sim.shapeintparam_static, 1)
    sim.setShapeColor(h, nil, sim.colorcomponent_ambient_diffuse, color)
    return h
end

function sysCall_init()
    sim = require('sim')
    local importer = require('simURDF')
    local opcion = os.getenv('RA_POSE') or 'toma'
    local q = assert(poses[opcion], 'Pose desconocida')
    importer.import(assert(os.getenv('RA_URDF_TMP')), 104)
    -- El importador devuelve información del modelo, no necesariamente un handle.
    local modelo = sim.getObject('/chasis_respondable', {noError=true})
    if modelo == -1 then modelo = sim.getObject('/chasis') end
    while sim.getObjectParent(modelo) ~= -1 do modelo = sim.getObjectParent(modelo) end
    local joints = sim.getObjectsInTree(modelo, sim.object_joint_type, 0)
    local encontrados = {}
    for _, j in ipairs(joints) do encontrados[sim.getObjectAlias(j)] = j end
    local nombres = {'q1_cintura', 'q2_hombro', 'q3_codo', 'q4_muneca'}
    for i, nombre in ipairs(nombres) do
        local joint = assert(encontrados[nombre], 'No se encontró la junta ' .. nombre)
        sim.setJointPosition(joint, q[i] * rad)
    end
    -- El importador no garantiza <mimic>; fijar ambos dedos explícitamente.
    local apertura = -35 * rad
    sim.setJointPosition(assert(encontrados.garra_dedo_A, 'Falta dedo A'), apertura)
    sim.setJointPosition(assert(encontrados.garra_dedo_B, 'Falta dedo B'), -apertura)
    if opcion == 'entrega' then
        local p = sim.getObjectPosition(modelo, -1)
        p[2] = p[2] - 0.65
        sim.setObjectPosition(modelo, -1, p)
    end
    local floor = sim.getObject('/Floor', {noError=true})
    if floor ~= -1 then sim.setObjectInt32Param(floor, sim.shapeintparam_respondable, 0) end
    bloque('Suelo_H03', {4, 4, 0.04}, {0, 0, -0.02}, {0.6, 0.63, 0.66})
    local a = bloque('Estacion_A_H03', {0.30, 0.50, 0.08}, {0.31, 0, 0.04}, {0.16, 0.46, 0.68})
    local b = bloque('Estacion_B_H03', {0.30, 0.50, 0.08}, {0.31, -0.65, 0.04}, {0.25, 0.57, 0.38})
    -- Indicador de montaje aproximado, no es un sensor LiDAR funcional.
    local lidar = bloque('Referencia_LiDAR', {0.025, 0.025, 0.02}, {0.11, opcion == 'entrega' and -0.65 or 0, 0.065}, {0.95, 0.8, 0.1})
    sim.setObjectInt32Param(lidar, sim.shapeintparam_respondable, 0)
    -- El tubo es una referencia geométrica estática. No representa todavía una pinza operativa.
    local tubo = sim.createPrimitiveShape(sim.primitiveshape_cylinder, {0.016, 0.016, 0.089}, 0)
    sim.setObjectAlias(tubo, 'Tubo_referencia_A')
    sim.setObjectPosition(tubo, -1, {0.19, -0.0095, 0.1245})
    sim.setObjectInt32Param(tubo, sim.shapeintparam_static, 1)
    sim.setShapeColor(tubo, nil, sim.colorcomponent_ambient_diffuse, {0.95, 0.35, 0.25})
    -- Una tapa visual permite comprobar qué extremo del tubo queda arriba.
    local tapa = sim.createPrimitiveShape(sim.primitiveshape_cylinder, {0.016, 0.016, 0.003}, 0)
    sim.setObjectAlias(tapa, 'Tapa_referencia')
    sim.setObjectPosition(tapa, -1, {0.19, -0.0095, 0.1705})
    sim.setObjectInt32Param(tapa, sim.shapeintparam_static, 1)
    sim.setObjectInt32Param(tapa, sim.shapeintparam_respondable, 0)
    sim.setObjectSpecialProperty(tapa, 0)
    sim.setShapeColor(tapa, nil, sim.colorcomponent_ambient_diffuse, {0.15, 0.25, 0.85})
    sim.setObjectParent(tapa, tubo, true)
    local tcp = sim.getObject('/tcp_joint')
    local function posicionTuboViaje()
        -- El marco importado de tcp_joint no coincide con el del URDF. Para
        -- esta familia de poses verticales aplicar la cota en marco mundo y
        -- el desfase lateral en el marco del chasis, conservando el cilindro vertical.
        local pos = sim.getObjectPosition(tcp, -1)
        local chasis = sim.getObject('/chasis_respondable', {noError=true})
        if chasis == -1 then chasis = sim.getObject('/chasis') end
        local matriz = sim.getObjectMatrix(chasis, -1)
        sim.setObjectPosition(tubo, -1, {pos[1]-0.0095*matriz[2], pos[2]-0.0095*matriz[6], pos[3]-0.0155})
    end
    if opcion == 'viaje' then
        -- Referencia visual estática: el tubo aún no está agarrado dinámicamente.
        posicionTuboViaje()
    end
    local p = sim.getObjectPosition(tcp, -1)
    local coleccion = sim.createCollection(0)
    sim.addItemToCollection(coleccion, sim.handle_tree, modelo, 0)
    local colA = sim.checkCollision(coleccion, a)
    local colB = sim.checkCollision(coleccion, b)
    local informe = os.getenv('RA_REPORT')
    if informe then
        local f = assert(io.open(informe, 'w'))
        local origen = sim.getObjectPosition(modelo, -1)
        if opcion == 'entrega' then origen[2] = origen[2] + 0.65 end
        local verificar = os.getenv('RA_ALL') == '1' and {'viaje','aproximacion','toma','entrega'} or {opcion}
        for _, nombrePose in ipairs(verificar) do
            local angulos = poses[nombrePose]
            sim.setObjectPosition(modelo, -1, {origen[1], origen[2] + (nombrePose == 'entrega' and -0.65 or 0), origen[3]})
            sim.setObjectPosition(tubo, -1, {0.19, -0.0095 + (nombrePose == 'entrega' and -0.65 or 0), 0.1245})
            for i, nombre in ipairs(nombres) do sim.setJointPosition(encontrados[nombre], angulos[i] * rad) end
            local angulo = -35 * rad
            sim.setJointPosition(encontrados.garra_dedo_A, angulo)
            sim.setJointPosition(encontrados.garra_dedo_B, -angulo)
            if nombrePose == 'viaje' then posicionTuboViaje() end
            local pos = sim.getObjectPosition(tcp, -1)
            f:write(string.format('pose=%s tcp=%.6f,%.6f,%.6f dedo_A=%.6f dedo_B=%.6f colision_A=%d colision_B=%d colision_tubo=%d\n',
                nombrePose, pos[1], pos[2], pos[3], sim.getJointPosition(encontrados.garra_dedo_A),
                sim.getJointPosition(encontrados.garra_dedo_B), sim.checkCollision(coleccion,a), sim.checkCollision(coleccion,b),
                sim.checkCollision(coleccion,tubo)))
            if nombrePose == 'toma' then
                for _, forma in ipairs(sim.getObjectsInTree(modelo, sim.object_shape_type, 0)) do
                    if sim.checkCollision(forma, tubo) > 0 then f:write('tubo_intersecta=' .. sim.getObjectAlias(forma) .. '\n') end
                end
            end
        end
        if os.getenv('RA_ALL') == '1' then
            local prueba1 = bloque('Prueba_colision_1', {0.02,0.02,0.02}, {1.5,1.5,0.5}, {1,1,1})
            local prueba2 = bloque('Prueba_colision_2', {0.02,0.02,0.02}, {1.5,1.5,0.5}, {1,1,1})
            local positivo = sim.checkCollision(prueba1, prueba2)
            sim.setObjectPosition(prueba2, -1, {1.7,1.5,0.5})
            local negativo = sim.checkCollision(prueba1, prueba2)
            f:write(string.format('control_colisiones_superpuesto=%d separado=%d\n', positivo, negativo))
            sim.removeObjects({prueba1, prueba2})
            sim.setObjectPosition(modelo, -1, origen)
            sim.setObjectPosition(tubo, -1, {0.19, -0.0095, 0.1245})
            sim.setJointPosition(encontrados.garra_dedo_A, -35 * rad)
            sim.setJointPosition(encontrados.garra_dedo_B, 35 * rad)
            for k = 0, 10 do
                for i, nombre in ipairs(nombres) do
                    local q = poses.aproximacion[i] + (poses.toma[i]-poses.aproximacion[i]) * k/10
                    sim.setJointPosition(encontrados[nombre], q * rad)
                end
                f:write(string.format('aproximacion_muestra=%d colision_estacion=%d colision_tubo=%d\n',
                    k, sim.checkCollision(coleccion, a), sim.checkCollision(coleccion, tubo)))
            end
            -- Elevación de toma a viaje. El cilindro se mueve como marcador estático.
            for k = 0, 10 do
                for i, nombre in ipairs(nombres) do
                    local q = poses.toma[i] + (poses.viaje[i]-poses.toma[i]) * k/10
                    sim.setJointPosition(encontrados[nombre], q * rad)
                end
                posicionTuboViaje()
                local angulo = sim.getJointPosition(encontrados.q2_hombro) + sim.getJointPosition(encontrados.q3_codo) + sim.getJointPosition(encontrados.q4_muneca)
                local posicionTubo = sim.getObjectPosition(tubo, -1)
                f:write(string.format('elevacion_muestra=%d eje_urdf_z=%.6f tubo_z=%.6f colision_estacion=%d colision_tubo_estacion=%d\n',
                    k, math.cos(angulo),posicionTubo[3],sim.checkCollision(coleccion,a),sim.checkCollision(tubo,a)))
            end
            -- Maniobra geométrica candidata: girar, avanzar lateralmente y orientar de nuevo.
            for i, nombre in ipairs(nombres) do sim.setJointPosition(encontrados[nombre], poses.viaje[i] * rad) end
            sim.setJointPosition(encontrados.garra_dedo_A, -35 * rad)
            sim.setJointPosition(encontrados.garra_dedo_B, 35 * rad)
            for k = 0, 20 do
                local yaw, y
                if k <= 5 then yaw, y = -math.pi/2 * k/5, 0
                elseif k <= 15 then yaw, y = -math.pi/2, -0.65 * (k-5)/10
                else yaw, y = -math.pi/2 * (20-k)/5, -0.65 end
                sim.setObjectPosition(modelo, -1, {origen[1], origen[2]+y, origen[3]})
                sim.setObjectOrientation(modelo, -1, {0,0,yaw})
                posicionTuboViaje()
                f:write(string.format('recorrido_muestra=%d colision_A=%d colision_B=%d tubo_colision_A=%d tubo_colision_B=%d\n', k,
                    sim.checkCollision(coleccion,a), sim.checkCollision(coleccion,b),sim.checkCollision(tubo,a), sim.checkCollision(tubo,b)))
            end
        end
        f:close()
    end
    print(string.format('H03 pose=%s q_grados=%.3f,%.3f,%.3f,%.3f', opcion, q[1],q[2],q[3],q[4]))
    print(string.format('H03 TCP_m=%.6f,%.6f,%.6f colision_estacion_A=%d colision_estacion_B=%d', p[1],p[2],p[3],colA,colB))
    print('H03 Diagnóstico parcial: no comprueba autocolisiones, tubo ni trayectorias.')
    sim.setBoolParam(sim.boolparam_dynamics_handling_enabled, false)
end
