local wheelMode, handle, logFile, limit, reference, step, baseHeight

function sysCall_init()
    sim = require('sim')
    wheelMode = os.getenv('RA_ENSAYO') ~= 'brazo'
    baseHeight = sim.getObjectPosition(chassis, -1)[3]
    local arm = {q1_cintura, q2_hombro, q3_codo, q4_muneca}
    for _, joint in ipairs(arm) do
        sim.setObjectInt32Param(joint, sim.jointintparam_dynctrlmode, sim.jointdynctrl_position)
        sim.setJointTargetPosition(joint, 0)
        sim.setJointTargetForce(joint, 1.8)
    end
    -- En este banco la garra permanece cerrada; no se ensaya su control.
    for _, joint in ipairs({garra_dedo_A, garra_dedo_B}) do
        sim.setObjectInt32Param(joint, sim.jointintparam_dynctrlmode, sim.jointdynctrl_position)
        sim.setJointTargetForce(joint, 0.18)
        sim.setJointTargetPosition(joint, 0)
    end
    if os.getenv('RA_ENSAYO') == 'rueda_apoyada' then
        -- Solo la rueda ensayada recibe par: las otras giran sin freno motor.
        for _, wheel in ipairs({giro_rueda_del_der, giro_rueda_tras_izq, giro_rueda_tras_der}) do
            sim.setObjectInt32Param(wheel, sim.jointintparam_dynctrlmode, sim.jointdynctrl_free)
        end
    end
    if wheelMode then
        handle, limit, step = giro_rueda_del_izq, 0.0015, 3.0
        if os.getenv('RA_ENSAYO') == 'rueda_apoyada' then
            limit = tonumber(os.getenv('RA_LIMITE') or '0.0015')
        end
        sim.setObjectInt32Param(handle, sim.jointintparam_dynctrlmode, sim.jointdynctrl_velocity)
        sim.setJointTargetVelocity(handle, 0)
    else
        handle, limit, step = q1_cintura, 0.3, 0.55
    end
    sim.setJointTargetForce(handle, limit)
    reference = 0
    logFile = assert(io.open(assert(os.getenv('RA_CSV')), 'w'))
    logFile:write('t_s,referencia,medicion,error,par_nm,chasis_dz_m,chasis_vertical,chasis_dx_m,chasis_dy_m,contacto_di,contacto_dd,contacto_ti,contacto_td,contacto_chasis,lidar_m,vel_dd,vel_ti,vel_td\n')
    basePosition = sim.getObjectPosition(chassis, -1)
    if os.getenv('RA_ENSAYO') == 'rueda_apoyada' then
        assert(rueda_del_izq_forma and rueda_del_der_forma and rueda_tras_izq_forma and rueda_tras_der_forma, 'Faltan formas de las ruedas')
    end
    print('RA_ENSAYO_INICIO', os.getenv('RA_ENSAYO'))
end

function sysCall_actuation()
    local time = sim.getSimulationTime()
    if time < 1 or time >= 7 then
        reference = 0
    elseif time < 4 then
        reference = step
    else
        reference = -step
    end
    if os.getenv('RA_ENSAYO') == 'rueda_apoyada' and os.getenv('RA_CONTROL_CERO') == '1' then reference = 0 end
    if wheelMode then
        sim.setJointTargetVelocity(handle, reference)
    else
        sim.setJointTargetPosition(handle, reference)
    end
end

function sysCall_sensing()
    local time = sim.getSimulationTime() + sim.getSimulationTimeStep()
    local measured
    if wheelMode then
        measured = sim.getJointVelocity(handle)
    else
        measured = sim.getJointPosition(handle)
    end
    local effort = sim.getJointForce(handle)
    local pose = sim.getObjectMatrix(chassis, -1)
    local contacts = {0, 0, 0, 0, 0}
    local shapes = {rueda_del_izq_forma, rueda_del_der_forma, rueda_tras_izq_forma, rueda_tras_der_forma, chassis}
    local i = 0
    while os.getenv('RA_ENSAYO') == 'rueda_apoyada' do
        local pair, point, force = sim.getContactInfo(sim.handle_all, sim.handle_all, i)
        if pair and pair[1] and os.getenv('RA_CONTACTOS_DETALLE') == '1' and
            time >= 1 and time < 1.11 then
            local trace = assert(io.open(os.getenv('RA_CSV') .. '.contactos', 'a'))
            trace:write(string.format('%.2f %s %s F=%.4f,%.4f,%.4f\n', time,
                sim.getObjectAlias(pair[1]), sim.getObjectAlias(pair[2]), force[1], force[2], force[3]))
            trace:close()
        end
        if not pair or not pair[1] then break end
        if pair[1] == suelo or pair[2] == suelo then
            for k = 1, 5 do
                if pair[1] == shapes[k] or pair[2] == shapes[k] then contacts[k] = contacts[k] + 1 end
            end
        end
        i = i + 1
    end
    local detected, distance = sim.checkProximitySensor(sensor, estacion)
    if detected ~= 1 then distance = -1 end
    logFile:write(string.format('%.6f,%.8f,%.8f,%.8f,%.8f,%.8f,%.8f,%.8f,%.8f,%d,%d,%d,%d,%d,%.8f,%.8f,%.8f,%.8f\n', time,
        reference, measured, reference - measured, effort, pose[12] - baseHeight, pose[11],
        pose[4] - basePosition[1], pose[8] - basePosition[2], contacts[1], contacts[2], contacts[3], contacts[4], contacts[5], distance,
        sim.getJointVelocity(giro_rueda_del_der), sim.getJointVelocity(giro_rueda_tras_izq),
        sim.getJointVelocity(giro_rueda_tras_der)))
    if time >= 8.95 then
        print('RA_ENSAYO_FIN', os.getenv('RA_ENSAYO'))
        sim.stopSimulation()
    end
end

function sysCall_cleanup()
    if logFile then logFile:close() end
end
