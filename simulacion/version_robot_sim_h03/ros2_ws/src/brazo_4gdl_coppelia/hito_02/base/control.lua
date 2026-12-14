local wheels, joints, targets, refs, cmd, last, scanPub, odomPub, statePub, sub, obstacles, sensorPos, armed, probePub, simTimePub, jointSubs, jointPubs
local gripPub, gripSub, gripGoal, gripState, objectState, gripReason, gripPending, gripStarted
local tubePub, tubeSub, tubePosePub, tubePhase, tubeReason, tubeMotion, tubeTakePose, lastZero
local tomaPub, tomaSub, tomaGoalPub, tomaPhase, tomaReason, tomaObjective, tomaMotion, tomaRobotCollection
local tubeTravel = {math.rad(35.435898), math.rad(70.361774), math.rad(74.202327)}
local gripOpen, gripClosed = -39 * math.pi / 180, -12 * math.pi / 180
local jointLimit, jointSpeed = 1.5708, 0.35
local radius, track, maxWheel, maxTorque, timeout = 0.03, 0.165, 12, 0.12, 0.5
local missionMode = os.getenv('RA_MISION_H03') == '1'
local stopSub, missionTimedOut
local function commandTopic(name)
    return missionMode and ('/ra_sim/autorizado/' .. name) or ('/ra_sim/' .. name)
end
local atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local function invalidateToma(reason)
    if tomaObjective then
        if tomaMotion then
            for i, j in ipairs(joints) do
                targets[i], refs[i] = sim.getJointPosition(j), sim.getJointPosition(j)
                sim.setJointTargetPosition(j, refs[i])
            end
        end
        tomaMotion = nil
        tomaObjective, tomaPhase, tomaReason = nil, 'cancelada', reason
    end
end
-- Proyecta un vector expresado en mundo en los ejes del chasis.
local function enMarcoBase(m, v)
    return {m[1]*v[1]+m[5]*v[2]+m[9]*v[3],
            m[2]*v[1]+m[6]*v[2]+m[10]*v[3],
            m[3]*v[1]+m[7]*v[2]+m[11]*v[3]}
end
local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
local function gripMoving()
    if not h03_tubo then return false end
    return math.abs(sim.getJointVelocity(garra_dedo_A)) > 0.05 or math.abs(sim.getJointVelocity(garra_dedo_B)) > 0.05
        or (gripGoal ~= nil and (math.abs(sim.getJointPosition(garra_dedo_A)-gripGoal) > 0.035
        or math.abs(sim.getJointPosition(garra_dedo_B)+gripGoal) > 0.035))
end
local function armMoving()
    for i, j in ipairs(joints) do
        if math.abs(sim.getJointPosition(j) - targets[i]) > 0.03 or math.abs(sim.getJointVelocity(j)) > 0.05 then return true end
    end
    return false
end
local function baseMoving()
    if sim.getSystemTime() - last <= timeout and (cmd[1] ~= 0 or cmd[2] ~= 0) then return true end
    local lv, av = sim.getObjectVelocity(chassis + sim.handleflag_axis)
    if math.sqrt(lv[1]^2 + lv[2]^2 + lv[3]^2) > 0.015 or math.sqrt(av[1]^2 + av[2]^2 + av[3]^2) > 0.05 then return true end
    for _, j in ipairs(wheels) do if math.abs(sim.getJointVelocity(j)) > 0.5 then return true end end
    return false
end
local function tubeVertical()
    local m = sim.getObjectMatrix(h03_tubo, -1)
    return m[11] >= math.cos(math.rad(8))
end
local function baseAllowedWithTube()
    return not h03_tubo or objectState ~= 'sujeto' or (tubePhase == 'viaje' and not tubeMotion and tubeVertical())
end
function onTwist(msg)
    local v, w = msg.linear.x, msg.angular.z
    if v ~= v or w ~= w or math.abs(v) == math.huge or math.abs(w) == math.huge then return end
    if v == 0 and w == 0 then lastZero = sim.getSystemTime() end
    if not armed then
        if v == 0 and w == 0 then armed = true; last = sim.getSystemTime() end
        return
    end
    if (v ~= 0 or w ~= 0) and (armMoving() or gripMoving() or tubeMotion or tomaMotion or not baseAllowedWithTube()) then
        cmd, last = {0, 0}, sim.getSystemTime()
        return
    end
    if v ~= 0 or w ~= 0 then invalidateToma('base_movimiento') end
    cmd = {clamp(v, -0.30, 0.30), clamp(w, -2.0, 2.0)}
    last = sim.getSystemTime()
end
local function onJoint(msg, i)
    local target = tonumber(msg.data)
    if h03_tubo and (objectState == 'sujeto' or tubeMotion or tomaMotion) then return end
    if not target or target ~= target or math.abs(target) > jointLimit or not armed or baseMoving() or gripMoving() then return end
    invalidateToma('articulacion_manual')
    targets[i] = target
end
function onQ1(msg) onJoint(msg, 1) end
function onQ2(msg) onJoint(msg, 2) end
function onQ3(msg) onJoint(msg, 3) end
function onQ4(msg) onJoint(msg, 4) end
local function subscribeJoints()
    jointSubs = {}
    for i = 1, 4 do
        jointSubs[i] = simROS2.createSubscription(commandTopic('q' .. i .. '_cmd'), 'std_msgs/msg/String', 'onQ' .. i)
    end
end
-- Geometría provisional: TCP 15.5 mm por encima del centro del tubo,
-- 9.5 mm lateral respecto al chasis; tolerancia 10 mm y orientación 15°.
local function graspGeometry()
    local t, p, m = sim.getObjectPosition(h03_tubo, -1), sim.getObjectPosition(h03_tcp, -1), sim.getObjectMatrix(chassis, -1)
    local q1 = sim.getJointPosition(joints[1])
    local lateral = {-math.sin(q1)*m[1]+math.cos(q1)*m[2],
                     -math.sin(q1)*m[5]+math.cos(q1)*m[6],
                     -math.sin(q1)*m[9]+math.cos(q1)*m[10]}
    local dx, dy, dz = t[1] - (p[1]-0.0095*lateral[1]), t[2] - (p[2]-0.0095*lateral[2]), t[3] - (p[3]-0.0155)
    local mt = sim.getObjectMatrix(h03_tubo, -1)
    local pitch = sim.getJointPosition(joints[2]) + sim.getJointPosition(joints[3]) + sim.getJointPosition(joints[4])
    return math.sqrt(dx*dx+dy*dy+dz*dz) <= 0.010 and m[11] >= math.cos(math.rad(15))
        and mt[11] >= math.cos(math.rad(15)) and math.cos(pitch) <= -math.cos(math.rad(15))
end
-- IK geométrica para herramienta vertical hacia abajo. La colisión se consulta con las
-- poses dinámicas actuales en cada paso; esta comprobación no evalúa autocolisiones.
local function solveDownwardIK(targetWorld, baseMatrix, shoulderWorld, reference)
    local dx, dy, dz = targetWorld[1]-shoulderWorld[1], targetWorld[2]-shoulderWorld[2], targetWorld[3]-shoulderWorld[3]
    -- Proyectar el objetivo sobre los ejes del padre de q1 (convención de matriz CoppeliaSim).
    local x = baseMatrix[1]*dx + baseMatrix[5]*dy + baseMatrix[9]*dz
    local y = baseMatrix[2]*dx + baseMatrix[6]*dy + baseMatrix[10]*dz
    local z = baseMatrix[3]*dx + baseMatrix[7]*dy + baseMatrix[11]*dz
    local q1, radial = atan2(y, x), math.sqrt(x*x + y*y)
    local zWrist = z + 0.125 -- longitud muñeca-TCP; orientación final apunta hacia abajo
    local l1, l2 = 0.110, 0.100
    local c3 = (radial*radial + zWrist*zWrist - l1*l1 - l2*l2) / (2*l1*l2)
    if c3 < -1-1e-8 or c3 > 1+1e-8 then return nil, 'fuera_alcance' end
    c3 = clamp(c3, -1, 1)
    local elbow = math.acos(c3)
    local candidates = {}
    for _, q3 in ipairs({elbow, -elbow}) do
        local q2 = atan2(radial, zWrist) - atan2(l2*math.sin(q3), l1 + l2*math.cos(q3))
        local q4 = math.pi - q2 - q3
        local candidate = {q1, q2, q3, q4}
        local valid = true
        for _, q in ipairs(candidate) do
            if math.abs(q) > jointLimit then valid = false; break end
        end
        if valid then candidates[#candidates+1] = candidate end
    end
    if #candidates == 0 then return nil, 'fuera_limite' end
    local best, bestCost
    for _, candidate in ipairs(candidates) do
        local cost = 0
        for i=1,4 do cost = cost + math.abs(candidate[i] - (reference and reference[i] or sim.getJointPosition(joints[i]))) end
        if not bestCost or cost < bestCost then best, bestCost = candidate, cost end
    end
    return best
end
local function calculateTomaTargets()
    local chassisMatrix = sim.getObjectMatrix(chassis, -1)
    if chassisMatrix[11] < math.cos(math.rad(8)) then return nil, nil, 'orientacion_base' end
    local tubeMatrix = sim.getObjectMatrix(h03_tubo, -1)
    if tubeMatrix[11] < math.cos(math.rad(8)) then return nil, nil, 'inclinacion' end
    local q1Parent = sim.getObjectParent(joints[1])
    if not q1Parent or q1Parent == -1 then return nil, nil, 'modelo_invalido' end
    local baseMatrix = sim.getObjectMatrix(q1Parent, -1)
    local alignment = baseMatrix[3]*tubeMatrix[3] + baseMatrix[7]*tubeMatrix[7] + baseMatrix[11]*tubeMatrix[11]
    if alignment < math.cos(math.rad(15)) then return nil, nil, 'orientacion_tubo' end
    local tubePosition = sim.getObjectPosition(h03_tubo, -1)
    local shoulder = sim.getObjectPosition(joints[2], -1)
    -- El centro de los dedos está a -9.5 mm en Y de la muñeca. Ese eje
    -- gira con q1: resolver la desviación lateral antes de obtener el TCP.
    local dx, dy, dz = tubePosition[1]-shoulder[1], tubePosition[2]-shoulder[2], tubePosition[3]-shoulder[3]
    local x = baseMatrix[1]*dx + baseMatrix[5]*dy + baseMatrix[9]*dz
    local y = baseMatrix[2]*dx + baseMatrix[6]*dy + baseMatrix[10]*dz
    local distance = math.sqrt(x*x+y*y)
    if distance <= 0.0095 then return nil, nil, 'fuera_alcance' end
    local yaw = atan2(y, x) + math.asin(0.0095/distance)
    local target = {
        tubePosition[1] + 0.0095*(-math.sin(yaw)*baseMatrix[1]+math.cos(yaw)*baseMatrix[2]),
        tubePosition[2] + 0.0095*(-math.sin(yaw)*baseMatrix[5]+math.cos(yaw)*baseMatrix[6]),
        tubePosition[3] + 0.0095*(-math.sin(yaw)*baseMatrix[9]+math.cos(yaw)*baseMatrix[10]) + 0.0195
    }
    local take, reason = solveDownwardIK(target, baseMatrix, shoulder)
    if not take then return nil, nil, reason end
    -- El tubo mide 89 mm de alto. Con los dedos abiertos la malla
    -- sobresale hasta 6.9 mm por debajo del TCP: 40 mm sobre la toma deja
    -- aproximadamente 4 mm de holgura vertical sobre el borde del tubo.
    -- Si esta pose no es alcanzable, rechazar la toma en vez de rodear el tubo.
    local approachTarget = {target[1], target[2], target[3]+0.040}
    local approach, approachReason = solveDownwardIK(approachTarget, baseMatrix, shoulder)
    if not approach then return nil, nil, approachReason end
    local descent, previous = {}, approach
    for step=1,10 do
        local height = 0.040*(1-step/10)
        local point, pointReason = solveDownwardIK({target[1], target[2], target[3]+height}, baseMatrix, shoulder, previous)
        if not point then return nil, nil, pointReason end
        descent[#descent+1] = point
        previous = point
    end
    return approach, descent[#descent], nil, descent
end
local function checkTomaCollision()
    if not tomaRobotCollection or not h03_a or not h03_b or not h03_tubo then return false, 'colision_api' end
    local function query(entity)
        local result, collidingObjects = sim.checkCollision(tomaRobotCollection, entity)
        return result, collidingObjects
    end
    local ok, hitA, objectsA, hitB, objectsB, hitTube, objectsTube = pcall(function()
        local a, aObjects = query(h03_a)
        local b, bObjects = query(h03_b)
        local t, tObjects = query(h03_tubo)
        return a, aObjects, b, bObjects, t, tObjects
    end)
    if not ok then return false, 'colision_api' end
    local function alias(objects, index)
        local handle = type(objects) == 'table' and objects[index] or nil
        if not handle or handle < 0 then return 'desconocido' end
        local value = sim.getObjectAlias(handle)
        return string.gsub(value or 'objeto', '[^%w_%-]', '_')
    end
    if hitA > 0 then return false, 'colision_estacion_a_' .. alias(objectsA, 1) .. '_' .. alias(objectsA, 2) end
    if hitB > 0 then return false, 'colision_estacion_b_' .. alias(objectsB, 1) .. '_' .. alias(objectsB, 2) end
    if hitTube > 0 then
        if os.getenv('RA_DIAG_TOMA') then
            local p, t = sim.getObjectPosition(h03_tcp, -1), sim.getObjectPosition(h03_tubo, -1)
            local f = io.open(os.getenv('RA_DIAG_TOMA'), 'a')
            if f then f:write(string.format('RA_DIAG_TOMA fase=%s tcp=%.5f,%.5f,%.5f tubo=%.5f,%.5f,%.5f q=%.5f,%.5f,%.5f,%.5f\n',
                tomaPhase or 'inicio', p[1],p[2],p[3],t[1],t[2],t[3],
                sim.getJointPosition(joints[1]),sim.getJointPosition(joints[2]),sim.getJointPosition(joints[3]),sim.getJointPosition(joints[4]))); f:close() end
        end
        return false, 'colision_tubo_' .. alias(objectsTube, 1) .. '_' .. alias(objectsTube, 2)
    end
    return true
end
local function startTomaMotion(destination, phase)
    local start, maxDelta = {}, 0
    for i, j in ipairs(joints) do
        start[i] = sim.getJointPosition(j)
        maxDelta = math.max(maxDelta, math.abs(destination[i] - start[i]))
    end
    tomaMotion = {start=start, destination=destination, started=sim.getSimulationTime(),
        duration=math.max(0.5, maxDelta/jointSpeed), stable=0, phase=phase}
    tomaPhase, tomaReason = phase, 'ninguna'
end
local function stopTomaMotion(phase, reason)
    for i, j in ipairs(joints) do
        targets[i], refs[i] = sim.getJointPosition(j), sim.getJointPosition(j)
        sim.setJointTargetPosition(j, refs[i])
    end
    tomaMotion, tomaPhase, tomaReason = nil, phase, reason
    if phase == 'error' then tomaObjective = nil end
end
local function updateTomaMotion()
    if not tomaMotion then return end
    if not armed then stopTomaMotion('error', 'sin_rearme'); return end
    if not lastZero or sim.getSystemTime() - lastZero > timeout then stopTomaMotion('error', 'telemetria_ausente'); return end
    if baseMoving() then stopTomaMotion('error', 'base_movimiento'); return end
    if objectState ~= 'libre' then stopTomaMotion('error', 'tubo_no_disponible'); return end
    if gripState ~= 'abierta' or gripMoving() or gripPending then stopTomaMotion('error', 'pinza_no_abierta'); return end
    if not tubeVertical() then stopTomaMotion('error', 'inclinacion'); return end
    local clear, reason = checkTomaCollision()
    if not clear then stopTomaMotion('error', reason); return end
    local elapsed = sim.getSimulationTime() - tomaMotion.started
    if elapsed > tomaMotion.duration + 5 then stopTomaMotion('error', 'timeout'); return end
    local progress = clamp(elapsed/tomaMotion.duration, 0, 1)
    for i=1,4 do
        refs[i] = tomaMotion.start[i] + progress*(tomaMotion.destination[i]-tomaMotion.start[i])
        targets[i] = refs[i]
    end
    if progress == 1 then
        local stable = true
        for i,j in ipairs(joints) do
            if math.abs(sim.getJointPosition(j)-tomaMotion.destination[i]) > 0.03 or math.abs(sim.getJointVelocity(j)) > 0.05 then stable=false; break end
        end
        tomaMotion.stable = stable and tomaMotion.stable+1 or 0
        if tomaMotion.stable >= 5 then
            if tomaMotion.phase == 'aproximando' or tomaMotion.phase == 'descendiendo' then
                tomaObjective.descentIndex = (tomaObjective.descentIndex or 0) + 1
                local nextPoint = tomaObjective.descent[tomaObjective.descentIndex]
                if nextPoint then startTomaMotion(nextPoint, 'descendiendo')
                else tomaMotion = nil; tomaPhase, tomaReason = 'listo', 'ninguna' end
            else
                tomaMotion = nil
                tomaPhase, tomaReason = 'listo', 'ninguna'
            end
        end
    end
end
function onToma(msg)
    local action = msg.data
    if action == 'cancelar' then
        if tomaMotion then stopTomaMotion('cancelada', 'cancelada') end
        tomaObjective, tomaPhase, tomaReason = nil, 'cancelada', 'cancelada'
        return
    end
    if action ~= 'preparar' then
        if tomaMotion then stopTomaMotion('error', 'comando_invalido') end
        tomaObjective, tomaPhase, tomaReason = nil, 'error', 'comando_invalido'
        return
    end
    if tomaMotion then return end
    tomaObjective = nil
    if not armed then tomaPhase, tomaReason = 'error', 'sin_rearme'; return end
    if objectState == 'sujeto' then tomaPhase, tomaReason = 'error', 'tubo_sujeto'; return end
    if objectState ~= 'libre' then tomaPhase, tomaReason = 'error', 'tubo_no_disponible'; return end
    if baseMoving() then tomaPhase, tomaReason = 'error', 'base_movimiento'; return end
    if armMoving() then tomaPhase, tomaReason = 'error', 'brazo_movimiento'; return end
    if gripState ~= 'abierta' or gripMoving() or gripPending then tomaPhase, tomaReason = 'error', 'pinza_no_abierta'; return end
    if not lastZero or sim.getSystemTime() - lastZero > timeout then tomaPhase, tomaReason = 'error', 'telemetria_ausente'; return end
    local clear, collisionReason = checkTomaCollision()
    if not clear then tomaPhase, tomaReason = 'error', collisionReason; return end
    local approach, take, reason, descent = calculateTomaTargets()
    if not approach then tomaPhase, tomaReason = 'error', reason; return end
    tomaObjective = {approach=approach, take=take, descent=descent}
    startTomaMotion(approach, 'aproximando')
end
local function inDeliveryZone()
    local p, m = sim.getObjectPosition(h03_tubo, -1), sim.getObjectMatrix(h03_tubo, -1)
    return math.abs(p[1]-0.19) <= 0.04 and math.abs(p[2]+0.6595) <= 0.04
        and math.abs(p[3]-0.1245) <= 0.005 and m[11] >= math.cos(math.rad(15))
end
function onGarra(msg)
    local action = msg.data
    if tubeMotion or tomaMotion then gripReason = 'brazo_movimiento'; return end
    if action ~= 'abrir' and action ~= 'cerrar' then gripReason = 'comando_invalido'; return end
    if not armed then gripReason = 'sin_rearme'; return end
    if baseMoving() then gripReason = 'base_movimiento'; return end
    if armMoving() then gripReason = 'brazo_movimiento'; return end
    if gripMoving() or gripPending then gripReason = 'pinza_movimiento'; return end
    if action == 'cerrar' and objectState == 'sujeto' then gripReason = 'ninguna'; return end
    if action == 'cerrar' and not graspGeometry() then
        tubeTakePose = nil
        objectState, gripReason = 'fallo', 'fuera_rango'
        return
    end
    gripReason = 'ninguna'
    gripGoal = action == 'abrir' and gripOpen or gripClosed
    invalidateToma('pinza_manual')
    gripPending, gripStarted = action, sim.getSimulationTime()
    gripState = 'moviendo'
    sim.setJointTargetPosition(garra_dedo_A, gripGoal)
    sim.setJointTargetPosition(garra_dedo_B, -gripGoal)
end
local function finishGrip()
    if not gripPending then return end
    if sim.getSimulationTime() - gripStarted > 5 then
        if gripPending == 'cerrar' then tubeTakePose = nil end
        sim.setJointTargetPosition(garra_dedo_A, sim.getJointPosition(garra_dedo_A))
        sim.setJointTargetPosition(garra_dedo_B, sim.getJointPosition(garra_dedo_B))
        gripPending, gripGoal, gripState, gripReason = nil, nil, 'detenida', 'timeout_pinza'
        return
    end
    if gripMoving() or baseMoving() or armMoving() then return end
    local action = gripPending
    gripPending = nil
    if action == 'cerrar' then
        gripState = 'cerrada'
        if not graspGeometry() then
            tubeTakePose = nil
            objectState, gripReason = 'fallo', 'fuera_rango'
            return
        end
        -- Conservar la pose articulada que produjo la toma geométricamente válida.
        tubeTakePose = {sim.getJointPosition(joints[2]), sim.getJointPosition(joints[3]), sim.getJointPosition(joints[4])}
        -- Conservar pose mundial; tubo estático y no respondable evita contactos ficticios.
        sim.setObjectParent(h03_tubo, h03_tcp, true)
        objectState, gripReason = 'sujeto', 'ninguna'
        tubePhase, tubeReason = 'lista', 'ninguna'
    else
        gripState = 'abierta'
        if objectState == 'sujeto' then
            local delivered = inDeliveryZone()
            sim.setObjectParent(h03_tubo, -1, true)
            objectState, gripReason = delivered and 'entregado' or 'fallo', delivered and 'ninguna' or 'fuera_zona'
            tubePhase, tubeReason = 'lista', 'ninguna'
        elseif objectState ~= 'entregado' then objectState = 'libre' end
        tubeTakePose = nil
    end
end
local function tubeStop(reason)
    tubeMotion, tubePhase, tubeReason = nil, 'error', reason
    cmd, last = {0, 0}, -math.huge
    for i, j in ipairs(joints) do
        targets[i] = sim.getJointPosition(j)
        refs[i] = targets[i]
        sim.setJointTargetPosition(j, refs[i])
    end
end
local function nearPose(pose)
    for i = 2, 4 do
        if math.abs(sim.getJointPosition(joints[i]) - pose[i-1]) > math.rad(1.5) then return false end
    end
    return true
end
function onTuboMovimiento(msg)
    local action = msg.data
    local function reject(reason) tubeReason = reason end
    if action == 'detener' then
        invalidateToma('detenido_usuario')
        if tubeMotion then tubeStop('detenido_usuario') end
        if gripPending then
            if gripPending == 'cerrar' then tubeTakePose = nil end
            sim.setJointTargetPosition(garra_dedo_A, sim.getJointPosition(garra_dedo_A))
            sim.setJointTargetPosition(garra_dedo_B, sim.getJointPosition(garra_dedo_B))
            gripPending, gripGoal, gripState, gripReason = nil, nil, 'detenida', 'detenido_usuario'
        end
        return
    end
    if tomaMotion then reject('brazo_movimiento'); return end
    if action ~= 'elevar' and action ~= 'bajar' then reject('comando_invalido'); return end
    if not armed then reject('sin_rearme'); return end
    if objectState ~= 'sujeto' then reject('sin_tubo'); return end
    if tubeMotion or armMoving() then reject('brazo_movimiento'); return end
    if gripMoving() or gripPending then reject('pinza_movimiento'); return end
    if baseMoving() then reject('base_movimiento'); return end
    if not lastZero or sim.getSystemTime() - lastZero > timeout then reject('telemetria_ausente'); return end
    if not tubeVertical() then reject('inclinacion'); return end
    if not tubeTakePose then reject('posicion_inicial'); return end
    local from = action == 'elevar' and tubeTakePose or tubeTravel
    if not nearPose(from) then reject('posicion_inicial'); return end
    if action == 'bajar' then
        local p = sim.getObjectPosition(h03_tubo, -1)
        if math.abs(p[1]-0.19) > 0.04 or math.abs(p[2]+0.6595) > 0.04 then reject('fuera_zona'); return end
    end
    local destination = action == 'elevar' and tubeTravel or tubeTakePose
    local start, maxDelta = {}, 0
    for i = 2, 4 do
        start[i] = sim.getJointPosition(joints[i])
        maxDelta = math.max(maxDelta, math.abs(destination[i-1] - start[i]))
    end
    tubeMotion = {start=start, destination=destination, started=sim.getSimulationTime(),
        duration=math.max(2, maxDelta/0.08), stable=0, action=action}
    tubePhase, tubeReason = action == 'elevar' and 'elevando' or 'bajando', 'ninguna'
    cmd = {0, 0}
end
local function updateTube()
    if objectState == 'sujeto' and not tubeVertical() then
        if tubeMotion or tubePhase ~= 'error' then tubeStop('inclinacion') end
        return
    end
    if not tubeMotion then return end
    if not lastZero or sim.getSystemTime() - lastZero > timeout then tubeStop('telemetria_ausente'); return end
    local elapsed = sim.getSimulationTime() - tubeMotion.started
    if elapsed > tubeMotion.duration + 5 then tubeStop('timeout'); return end
    local phase = clamp(elapsed / tubeMotion.duration, 0, 1)
    for i = 2, 4 do
        refs[i] = tubeMotion.start[i] + phase * (tubeMotion.destination[i-1] - tubeMotion.start[i])
        targets[i] = refs[i]
    end
    if phase == 1 then
        if nearPose(tubeMotion.destination) and not armMoving() then tubeMotion.stable = tubeMotion.stable + 1
        else tubeMotion.stable = 0 end
        if tubeMotion.stable >= 5 then
            tubePhase = tubeMotion.action == 'elevar' and 'viaje' or 'toma'
            tubeReason, tubeMotion = 'ninguna', nil
        end
    end
end
function onParada(msg)
    if msg.data ~= 'PARAR' then return end
    cmd, last, armed, lastZero = {0, 0}, -math.huge, false, nil
    invalidateToma('parada')
    tubeMotion = nil
    if h03_tubo then
        if tubePhase == 'elevando' or tubePhase == 'bajando' then tubePhase, tubeReason = 'error', 'parada' end
        gripPending, gripGoal = nil, nil
        for _, j in ipairs({garra_dedo_A, garra_dedo_B}) do sim.setJointTargetPosition(j, sim.getJointPosition(j)) end
        gripState, gripReason = 'detenida', 'parada'
    end
    for i, j in ipairs(joints) do
        targets[i] = sim.getJointPosition(j); refs[i] = targets[i]
        sim.setJointTargetPosition(j, refs[i])
    end
    for _, j in ipairs(wheels) do sim.setJointTargetVelocity(j, 0) end
end
function sysCall_init()
    sim = require('sim')
    simROS2 = require('simROS2')
    wheels = {giro_rueda_del_izq, giro_rueda_del_der, giro_rueda_tras_izq, giro_rueda_tras_der}
    for _, j in ipairs(wheels) do
        sim.setObjectInt32Param(j, sim.jointintparam_dynctrlmode, sim.jointdynctrl_velocity)
        sim.setJointTargetForce(j, maxTorque)
        sim.setJointTargetVelocity(j, 0)
    end
    joints = {q1_cintura, q2_hombro, q3_codo, q4_muneca}
    targets, refs = {}, {}
    for i, j in ipairs(joints) do
        sim.setObjectInt32Param(j, sim.jointintparam_dynctrlmode, sim.jointdynctrl_position)
        sim.setJointTargetForce(j, 1.8)
        targets[i], refs[i] = sim.getJointPosition(j), sim.getJointPosition(j)
        sim.setJointTargetPosition(j, refs[i])
    end
    -- Inicializar los dedos centrados; H03 aplica objetivos abrir/cerrar por comando.
    for _, j in ipairs({garra_dedo_A, garra_dedo_B}) do
        sim.setObjectInt32Param(j, sim.jointintparam_dynctrlmode, sim.jointdynctrl_position)
        sim.setJointTargetForce(j, 0.18)
        sim.setJointTargetPosition(j, 0)
    end
    cmd, last, armed, lastZero = {0, 0}, -math.huge, true, nil
    gripPending, gripStarted, tubeMotion, tubeTakePose = nil, nil, nil, nil
    if h03_tubo then
        gripGoal, gripState, objectState, gripReason = 0, 'cerrada', 'libre', 'ninguna'
        tubePhase, tubeReason = 'lista', 'ninguna'
        tomaPhase, tomaReason, tomaObjective = 'inactiva', 'ninguna', nil
        tomaMotion = nil
        tomaRobotCollection = sim.createCollection(0)
        sim.addItemToCollection(tomaRobotCollection, sim.handle_tree, robot, 0)
        tubePub = simROS2.createPublisher('/ra_sim/tubo_movimiento_estado', 'std_msgs/msg/String')
        tubePosePub = simROS2.createPublisher('/ra_sim/tubo_pose', 'std_msgs/msg/String')
        tubeSub = simROS2.createSubscription(commandTopic('tubo_movimiento_cmd'), 'std_msgs/msg/String', 'onTuboMovimiento')
        gripPub = simROS2.createPublisher('/ra_sim/garra_estado', 'std_msgs/msg/String')
        gripSub = simROS2.createSubscription(commandTopic('garra_cmd'), 'std_msgs/msg/String', 'onGarra')
        tomaPub = simROS2.createPublisher('/ra_sim/toma_estado', 'std_msgs/msg/String')
        tomaGoalPub = simROS2.createPublisher('/ra_sim/toma_objetivo', 'std_msgs/msg/String')
        tomaSub = simROS2.createSubscription(commandTopic('toma_cmd'), 'std_msgs/msg/String', 'onToma')
    end
    sensorPos = sim.getObjectPosition(sensor, chassis)
    obstacles = sim.createCollection(0)
    sim.addItemToCollection(obstacles, sim.handle_all, -1, 0)
    sim.addItemToCollection(obstacles, sim.handle_tree, robot, 1)
    -- El tubo se excluye también al quedar sujeto; las estaciones H03 sí son visibles.
    if h03_tubo then sim.addItemToCollection(obstacles, sim.handle_single, h03_tubo, 1) end
    sub = simROS2.createSubscription(commandTopic('cmd_vel'), 'geometry_msgs/msg/Twist', 'onTwist')
    scanPub = simROS2.createPublisher('/ra_sim/scan', 'sensor_msgs/msg/LaserScan')
    odomPub = simROS2.createPublisher('/ra_sim/odom', 'nav_msgs/msg/Odometry')
    statePub = simROS2.createPublisher('/ra_sim/wheels_raw', 'std_msgs/msg/String')
    probePub = simROS2.createPublisher('/ra_sim/lidar_control', 'std_msgs/msg/String')
    simTimePub = simROS2.createPublisher('/ra_sim/sim_time', 'std_msgs/msg/String')
    jointPubs = {}
    for i = 1, 4 do jointPubs[i] = simROS2.createPublisher('/ra_sim/q' .. i .. '_estado', 'std_msgs/msg/String') end
    subscribeJoints()
    if missionMode then stopSub = simROS2.createSubscription('/ra_sim/autorizado/parada', 'std_msgs/msg/String', 'onParada') end
    missionTimedOut = false
end
function sysCall_actuation()
    local v, w = 0, 0
    if missionMode and armed and sim.getSystemTime() - last > timeout then
        onParada({data='PARAR'}); missionTimedOut = true
    end
    if h03_tubo then updateTomaMotion() end
    if h03_tubo then updateTube() end
    if armMoving() or gripMoving() or gripPending or tubeMotion or tomaMotion or not baseAllowedWithTube() then cmd = {0, 0} end
    if armed and sim.getSystemTime() - last <= timeout then v, w = cmd[1], cmd[2] end
    local step = jointSpeed * sim.getSimulationTimeStep()
    for i, j in ipairs(joints) do
        if not tubeMotion and not tomaMotion then refs[i] = refs[i] + clamp(targets[i] - refs[i], -step, step) end
        sim.setJointTargetPosition(j, refs[i])
    end
    local l = clamp((v - track * w / 2) / radius, -maxWheel, maxWheel)
    local r = clamp((v + track * w / 2) / radius, -maxWheel, maxWheel)
    sim.setJointTargetVelocity(wheels[1], l); sim.setJointTargetVelocity(wheels[3], l)
    sim.setJointTargetVelocity(wheels[2], r); sim.setJointTargetVelocity(wheels[4], r)
end
function sysCall_sensing()
    if h03_tubo then finishGrip() end
    local p = sim.getObjectPosition(chassis, -1)
    local q = sim.getObjectQuaternion(chassis, -1)
    local m = sim.getObjectMatrix(chassis, -1)
    local lv, av = sim.getObjectVelocity(chassis + sim.handleflag_axis)
    local linearBase, angularBase = enMarcoBase(m, lv), enMarcoBase(m, av)
    local stamp = simROS2.getTime()
    if simTimePub then simROS2.publish(simTimePub, {data=string.format('%.9f', sim.getSimulationTime())}) end
    local frame = {stamp=stamp, frame_id='odom'}
    if tubePosePub then
        local pos, mat = sim.getObjectPosition(h03_tubo, -1), sim.getObjectMatrix(h03_tubo, -1)
        simROS2.publish(tubePosePub, {data=string.format('%d,%d,%.9f,%.9f,%.9f,%.9f', stamp.sec,stamp.nanosec,pos[1],pos[2],pos[3],mat[11])})
    end
    if tubePub then simROS2.publish(tubePub, {data=string.format('%d,%d,%s,%s', stamp.sec, stamp.nanosec, tubePhase, tubeReason)}) end
    if gripPub then simROS2.publish(gripPub, {data=string.format('%d,%d,1,%s,%s,%s', stamp.sec, stamp.nanosec, gripState, objectState, gripReason)}) end
    if tomaPub then simROS2.publish(tomaPub, {data=string.format('%d,%d,%s,%s', stamp.sec, stamp.nanosec, tomaPhase, tomaReason)}) end
    if tomaGoalPub and tomaObjective then
        local a, t = tomaObjective.approach, tomaObjective.take
        simROS2.publish(tomaGoalPub, {data=string.format('%d,%d,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f',
            stamp.sec, stamp.nanosec, a[1],a[2],a[3],a[4],t[1],t[2],t[3],t[4])})
    end
    simROS2.publish(odomPub, {header=frame, child_frame_id='base_link',
        pose={pose={position={x=p[1],y=p[2],z=p[3]}, orientation={x=q[1],y=q[2],z=q[3],w=q[4]}}, covariance={}},
        twist={twist={linear={x=linearBase[1],y=linearBase[2],z=linearBase[3]},angular={x=angularBase[1],y=angularBase[2],z=angularBase[3]}}, covariance={}}})
    for i, j in ipairs(joints) do
        simROS2.publish(jointPubs[i], {data=string.format('%d,%d,%.9f,%.9f,%.9f', stamp.sec, stamp.nanosec, sim.getJointPosition(j), sim.getJointVelocity(j), targets[i])})
    end
    local vals = {}
    for _, j in ipairs(wheels) do vals[#vals+1] = string.format('%.9f,%.9f', sim.getJointPosition(j), sim.getJointVelocity(j)) end
    simROS2.publish(statePub, {data=string.format('%d,%d,', stamp.sec, stamp.nanosec) .. table.concat(vals, ',') .. string.format(',%.9f,%.9f,%.9f', sensorPos[1], sensorPos[2], sensorPos[3])})
    local ranges, n, amin, inc = {}, 61, -1.5, 0.05
    for i=0,n-1 do
        local a = amin + inc*i + 0.00001
        local c, s = math.cos(a), math.sin(a)
        sim.setObjectMatrix(sensor, chassis, {-s,0,c,sensorPos[1], c,0,s,sensorPos[2], 0,1,0,sensorPos[3]})
        local detected, distance = sim.checkProximitySensor(sensor, obstacles)
        if i == 20 then
            local behind, far = sim.checkProximitySensor(sensor, estacionB)
            simROS2.publish(probePub, {data=string.format('%.9f,%.9f', detected > 0 and distance or -1, behind > 0 and far or -1)})
        end
        ranges[#ranges+1] = detected > 0 and distance or math.huge
    end
    simROS2.publish(scanPub, {header={stamp=stamp, frame_id='ra_laser'}, angle_min=amin, angle_max=amin+inc*(n-1), angle_increment=inc,
        time_increment=0, scan_time=sim.getSimulationTimeStep(), range_min=0.01, range_max=5, ranges=ranges, intensities={}})
end
function sysCall_suspend()
    invalidateToma('pausa')
    armed, cmd, last, lastZero = false, {0, 0}, -math.huge, nil
    for i, j in ipairs(joints) do
        targets[i] = sim.getJointPosition(j)
        refs[i] = targets[i]
        sim.setJointTargetPosition(j, refs[i])
    end
    for _, j in ipairs(wheels) do sim.setJointTargetVelocity(j, 0) end
    if gripSub then simROS2.shutdownSubscription(gripSub); gripSub = nil end
    if tubeSub then simROS2.shutdownSubscription(tubeSub); tubeSub = nil end
    if tomaSub then simROS2.shutdownSubscription(tomaSub); tomaSub = nil end
    if h03_tubo and objectState == 'sujeto' then tubeMotion, tubePhase, tubeReason = nil, 'error', 'pausa' end
    if h03_tubo then
        if gripPending == 'cerrar' then tubeTakePose = nil end
        gripPending = nil
        gripGoal = nil
        sim.setJointTargetPosition(garra_dedo_A, sim.getJointPosition(garra_dedo_A))
        sim.setJointTargetPosition(garra_dedo_B, sim.getJointPosition(garra_dedo_B))
        gripState, gripReason = 'detenida', 'sin_rearme'
    end
    if sub then simROS2.shutdownSubscription(sub); sub = nil end
    for _, subscription in ipairs(jointSubs or {}) do simROS2.shutdownSubscription(subscription) end
    jointSubs = {}
end
function sysCall_resume()
    armed, cmd, last, lastZero = false, {0, 0}, -math.huge, nil
    sub = simROS2.createSubscription(commandTopic('cmd_vel'), 'geometry_msgs/msg/Twist', 'onTwist')
    subscribeJoints()
    if h03_tubo then
        gripSub = simROS2.createSubscription(commandTopic('garra_cmd'), 'std_msgs/msg/String', 'onGarra')
        tubeSub = simROS2.createSubscription(commandTopic('tubo_movimiento_cmd'), 'std_msgs/msg/String', 'onTuboMovimiento')
        tomaSub = simROS2.createSubscription(commandTopic('toma_cmd'), 'std_msgs/msg/String', 'onToma')
    end
end
function sysCall_cleanup()
    if stopSub then simROS2.shutdownSubscription(stopSub) end
    if tubeSub then simROS2.shutdownSubscription(tubeSub) end
    if tomaSub then simROS2.shutdownSubscription(tomaSub) end
    if tubePub then simROS2.shutdownPublisher(tubePub) end
    if tubePosePub then simROS2.shutdownPublisher(tubePosePub) end
    if tomaPub then simROS2.shutdownPublisher(tomaPub) end
    if tomaGoalPub then simROS2.shutdownPublisher(tomaGoalPub) end
    if gripSub then simROS2.shutdownSubscription(gripSub) end
    if gripPub then simROS2.shutdownPublisher(gripPub) end
    if sub then simROS2.shutdownSubscription(sub) end
    for _, subscription in ipairs(jointSubs or {}) do simROS2.shutdownSubscription(subscription) end
    for _, publisher in ipairs(jointPubs or {}) do simROS2.shutdownPublisher(publisher) end
    for _, p in ipairs({scanPub, odomPub, statePub, probePub, simTimePub}) do if p then simROS2.shutdownPublisher(p) end end
    if obstacles then sim.destroyCollection(obstacles) end
    if tomaRobotCollection then sim.destroyCollection(tomaRobotCollection) end
end

-- Registrar errores incluso cuando CoppeliaSim muestra la consola solo en la ventana.
for _, name in ipairs({'sysCall_init', 'sysCall_actuation', 'sysCall_sensing'}) do
    local original = _G[name]
    _G[name] = function(...)
        local ok, err = xpcall(original, debug.traceback, ...)
        if not ok then
            local f = io.open(assert(os.getenv('RA_DEBUG')), 'a')
            if f then f:write(name .. ': ' .. tostring(err) .. '\n'); f:close() end
            error(err)
        end
    end
end
