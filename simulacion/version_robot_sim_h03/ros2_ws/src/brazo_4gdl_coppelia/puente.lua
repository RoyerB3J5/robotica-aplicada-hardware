function sysCall_init()
    sim = require('sim')
    simROS2 = require('simROS2')
    command = simROS2.createSubscription('/ra_prueba/q1_cmd', 'std_msgs/msg/Float64', 'onCommand')
    position = simROS2.createPublisher('/ra_prueba/q1_pos', 'std_msgs/msg/Float64')
    scanPub = simROS2.createPublisher('/ra_prueba/scan', 'sensor_msgs/msg/LaserScan')
    target = 0
    sensorOrigin = sim.getObjectPosition(sensor, -1)
    print('RA_ROS_LISTO', 'q1_cmd, q1_pos, scan')
end
function onCommand(msg)
    target = math.max(-1.5708, math.min(1.5708, msg.data))
end
function sysCall_actuation()
    sim.setJointPosition(joint, target)
end
function sysCall_sensing()
    simROS2.publish(position, {data=sim.getJointPosition(joint)})
    local ranges = {}
    -- Evitar el caso de detección exactamente alineado con el eje de la escena.
    local angleMin, angleStep = -0.175, 0.1
    for i=0,4 do
        local a = angleMin + i*angleStep
        local c, s = math.cos(a), math.sin(a)
        -- El rayo apunta por +Z del sensor. Girarlo en el plano XY global.
        sim.setObjectMatrix(sensor, -1, {
            -s, 0, c, sensorOrigin[1],
             c, 0, s, sensorOrigin[2],
             0, 1, 0, sensorOrigin[3]
        })
        local detected, distance = sim.checkProximitySensor(sensor, wall)
        ranges[#ranges+1] = detected > 0 and distance or math.huge
    end
    simROS2.publish(scanPub, {header={stamp=simROS2.getTime(), frame_id='ra_laser'},
        angle_min=angleMin, angle_max=angleMin + 4*angleStep, angle_increment=angleStep, time_increment=0,
        scan_time=sim.getSimulationTimeStep(), range_min=0, range_max=5,
        ranges=ranges, intensities={}})
end
function sysCall_cleanup()
    if command then simROS2.shutdownSubscription(command) end
    if position then simROS2.shutdownPublisher(position) end
    if scanPub then simROS2.shutdownPublisher(scanPub) end
end
