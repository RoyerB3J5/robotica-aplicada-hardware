-- Garra del brazo 4GDL en CoppeliaSim (script hijo del modelo importado desde brazo_4gdl.urdf)
-- El importador de URDF no aplica <mimic>: aqui se acopla el dedo B al dedo A (q_B = -q_A).
-- Ajusta las rutas '/garra_dedo_A' y '/garra_dedo_B' si tu escena las nombra distinto.

function sysCall_init()
    jA = sim.getObject('/garra_dedo_A')
    jB = sim.getObject('/garra_dedo_B')
    -- Opcion 1 (cinematica): B depende de A con factor -1
    pcall(function() sim.setJointDependency(jB, jA, 0, -1) end)
    abierta = -15 * math.pi / 180   -- 19 mm entre almohadillas (entra el tubo de 16 mm)
    cerrada = 0
    objetivo = abierta
end

function sysCall_actuation()
    -- Opcion 2 (dinamica, motores en control de posicion): comandar los dos dedos
    sim.setJointTargetPosition(jA, objetivo)
    sim.setJointTargetPosition(jB, -objetivo)
end

-- Para cerrar sobre el tubo: objetivo = -12 * math.pi / 180 (o 0 para cerrar del todo)
