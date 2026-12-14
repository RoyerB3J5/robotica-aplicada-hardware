-- =====================================================================
--  carro_mision_obstaculo.lua  -  CoppeliaSim 4.1 (script hijo NO enhebrado)
--  Etapa 5: la misma mision de la etapa 4 (coger el tubo en A y dejarlo
--  en B con el brazo de acople directo), pero con un OBSTACULO en el camino
--  que el robot NO conoce. El LiDAR lo detecta mientras avanza, el robot se
--  detiene, lo mide, elige el lado por donde rodearlo y retoma la ruta.
--  Basado en carro_mision_v4.lua.
--
--  Colores: area (negro), ruta programada (verde), objetivos (rojo),
--  trayectoria real (azul), odometria (naranja), puntos LiDAR (magenta),
--  desvio planificado (celeste).
--  Archivos: resultado_mision.csv, resumen_docking.csv, resumen_mision.csv,
--            resumen_obstaculos.csv
-- =====================================================================

-- ------------------------------------------------------------ AJUSTES
-- Configuracion explicita: nunca utilizar rutas ni resultados de la referencia.
CARPETA = assert(os.getenv('RA_ROBOT_SIM_ASSETS'), 'Definir RA_ROBOT_SIM_ASSETS con separador final')
SALIDA = assert(os.getenv('RA_ROBOT_SIM_SALIDA'), 'Definir RA_ROBOT_SIM_SALIDA con separador final')

-- Estaciones (cajas con la gradilla). cara = punto central de la cara que mira
-- al robot; normal = hacia donde mira esa cara (grados); ancho/fondo/alto en m.
-- Cada estacion = tablero (lo que ve el LiDAR, 12 cm de alto) + gradilla baja delante
-- (5 cm de alto, 5 cm de fondo) con el agujero del tubo a 3,5 cm del tablero.
ESTACIONES = {
    A = {cara = {1.30, 0.30}, normal = 180, ancho = 0.20, fondo = 0.08, alto = 0.12},   -- recogida
    B = {cara = {0.80, 0.80}, normal = -90, ancho = 0.20, fondo = 0.08, alto = 0.12},   -- destino
}
GRAD_FONDO, GRAD_ANCHO, GRAD_ALTO = 0.05, 0.12, 0.05   -- gradilla [m]
HOYO_DIST = 0.035        -- del tablero al eje del agujero del tubo [m]
TUBO_Z0 = 0.02           -- fondo del tubo cuando esta en la gradilla (agujero de 3 cm) [m]
D_DOCK = 0.19            -- centro del robot -> cara del tablero [m]: deja 2,3 cm entre el frente del carro y la gradilla

INICIO = {0.20, 0.30, 0}                 -- pose que cree el robot al arrancar (etapa 5: 10 cm mas atras)
ERROR_INICIO = {0.010, -0.012, 3.0}      -- error real de colocacion (m, m, grados)

-- Mision: pose nominal (por odometria) y estacion para el docking (nil = sin docking)
-- Las poses de llegada quedan 10 cm ANTES de la pose de docking (D_DOCK): la odometria llega con
-- hasta ~7 cm de error y la gradilla esta a solo 2,3 cm del frente del carro en la pose final.
-- El ultimo tramo lo hace el docking, guiado por el LiDAR.
MISION = {
    {1.11, 0.30, 0,  'A', 'coger'},   -- pose de docking: x = 1.30 - 0.19 = 1.11
    {0.80, 0.61, 90, 'B', 'dejar'},   -- pose de docking: y = 0.80 - 0.19 = 0.61
}
RETROCESO = 0.07         -- tras usar el brazo, el carro retrocede esto antes de girar [m]

-- ------------------------------------------------------------ OBSTACULOS (el robot NO los conoce)
-- caja: centro {x, y} [m], lados {a lo largo de x, a lo largo de y} [m], alto [m], giro [grados]
-- Tiene que ser mas alta que el plano del LiDAR (8,9 cm) para que se vea.
OBSTACULOS = {
    {centro = {0.65, 0.31}, lados = {0.08, 0.10}, alto = 0.15, giro = 0},
}
AREA = {0.0, 0.0, 1.40, 0.90}   -- limites del area de pruebas (x0, y0, x1, y1) [m]
D_DETECCION = 0.30       -- si hay algo a menos de esto (desde el centro del robot) en el pasillo, se detiene [m]
PASILLO = 0.15           -- medio ancho del pasillo que se vigila delante del robot [m]
R_ROBOT = 0.17           -- radio del circulo que encierra al carro (esquinas de ruedas y soporte del LiDAR) [m]
MARGEN = 0.03            -- holgura extra al rodear [m]
PROF_SUPUESTA = 0.10     -- profundidad que se supone del obstaculo (el LiDAR solo ve la cara de adelante) [m]
MAX_DESVIOS = 4          -- seguridad: si tiene que desviarse mas veces, se detiene y avisa

-- Brazo de acople directo (marco del robot: x adelante, y izquierda, z arriba; origen en el
-- piso bajo el centro). Ejes medidos del STEP Brazo_4GDL_acople_directo (pose cero = la del STEP).
EJES = {
    {w = {0.000000, 0.000000, 1.000000}, p = {0.000000, 0.000000, 0.064100}},
    {w = {-0.500000, 0.866025, 0.000000}, p = {-0.013950, 0.024160, 0.166700}},
    {w = {-0.500000, 0.866025, 0.000000}, p = {0.047280, 0.059520, 0.250960}},
    {w = {-0.500000, 0.866025, 0.000000}, p = {0.128660, 0.106500, 0.216760}},
}
-- Centro efectivo: seccion de las dos mallas cerradas en z=102,1 mm.
-- Cada dedo abarca u=[-14,5,-4,5] mm respecto al TCP anterior; el centro
-- queda a -9,5 mm sobre u, eje comun de los pivotes. Se conserva la orientacion.
-- u = eje de articulaciones, v = w x u, w = eje vertical del tubo.
M_HOME = {{-0.500000, -0.866025, 0.000000, 0.147358}, {0.866025, -0.500000, 0.000000, 0.0741077625},
          {0.000000, 0.000000, 1.000000, 0.102100}, {0, 0, 0, 1}}
PIV_A = {0.152690, 0.084980, 0.136760}   -- dedo A (lo mueve el MG90S)
PIV_B = {0.139910, 0.066920, 0.136760}   -- dedo B (lo arrastra el engranaje)
ENGR_POT = {0.065990, 0.038100}          -- engranaje del potenciometro de q1 (eje vertical)
RELACION_POT = 45.2 / 31.0               -- tornamesa / engranaje del potenciometro
AP_ABIERTA, AP_TUBO = 20.0, 9.25         -- apertura geometrica provisional para tubo de 13 mm
P_TRANSPORTE = {0.09, 0.0, 0.20}         -- TCP durante los traslados (tubo sobre el LiDAR)
Z_AGARRE = 0.10          -- altura del TCP al coger/dejar (z del piso): fondo del tubo = TUBO_Z0
Z_ARRIBA = 0.15          -- altura del TCP sobre la gradilla (el tubo sale del agujero)
VIA_ATRAS, Z_VIA = 0.02, 0.19   -- punto de paso: 2 cm mas cerca del robot y a 19 cm (el tubo no roza el LiDAR)
TUBO_D, TUBO_H = 0.013, 0.100
T_ARTICULAR, T_CARTESIANO, T_GARRA = 2.0, 1.5, 1.0   -- duraciones [s]
USAR_DOCKING = false
REANCLAR_ODOMETRIA = true    -- tras el docking, la odometria se corrige con la medida del LiDAR

-- Robot
R_RUEDA, B_VIA = 0.0386, 0.1956
LIDAR_X = 0.0947             -- posicion del LiDAR delante del centro del robot [m] (V4: 4 mm mas adelante)
LIDAR_Z = 0.089              -- altura del plano de escaneo [m]
CHI_REAL = 1.30              -- deslizamiento real al girar
CHI_ODOM = 1.25              -- deslizamiento supuesto por la odometria (calibrada con error)

-- LiDAR D500 (aprox.): 450 puntos por vuelta, 10 Hz, ruido de distancia
LIDAR_N, LIDAR_RUIDO, LIDAR_RMAX = 450, 0.005, 8.0
LIDAR_PROMEDIO = 5           -- barridos que se juntan en cada medicion (robot quieto 0,5 s)
LIDAR_VENTANA = 70           -- solo se usan los puntos a +-70 grados del frente (V4: la cara queda a 8,5 cm del LiDAR)

-- Controlador
V_MAX, W_MAX = 0.12, 0.9
V_DOCK, W_DOCK = 0.04, 0.35
ACEL_V, ACEL_W = 0.25, 2.0
K_V, K_W = 1.2, 2.5
TOL_POS, TOL_ANG = 0.002, math.rad(0.5)
DOCK_TOL_POS, DOCK_TOL_ANG, DOCK_MAX_ITER = 0.003, math.rad(0.8), 5
-- Filtro provisional de referencia lateral para este sensor/escenario simulado.
-- No demuestra que ambos extremos observados sean los verdaderos ni garantiza
-- precision de 2 mm: una oclusion pequena o una cara ajena pueden pasar.
DOCK_ANCHO_DEFICIT_MAX, DOCK_ANCHO_EXCESO_MAX = 0.004, 0.006  -- metros
DOCK_BARRIDOS = 40  -- escaneos sinteticos espaciados 0,1 s de simulacion
PAUSA = 1.0
SEMILLA = 7                  -- cambia para otra realizacion del ruido del LiDAR

-- ------------------------------------------------------------ utilidades
local atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local function envolver(a) return (a + math.pi) % (2 * math.pi) - math.pi end
local function limitar(x, l) if x > l then return l elseif x < -l then return -l else return x end end
local function rampa(a, d, p) return a + limitar(d - a, p) end
local function gauss(s) local u1, u2 = math.max(math.random(), 1e-12), math.random()
    return s * math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2) end
local function msg(s) sim.addStatusbarMessage(s) end

-- compone pose p (x,y,th) con desplazamiento local q
local function componer(p, q)
    local c, s = math.cos(p[3]), math.sin(p[3])
    return {p[1] + c * q[1] - s * q[2], p[2] + s * q[1] + c * q[2], p[3] + q[3]}
end

-- esquinas (en el mapa) de la huella de una estacion
local function esquinas_estacion(e)
    local n = math.rad(e.normal)
    local nx, ny = math.cos(n), math.sin(n)          -- normal saliente de la cara
    local tx, ty = -ny, nx                            -- direccion a lo largo de la cara
    local cx, cy = e.cara[1], e.cara[2]
    local a, f = e.ancho / 2, e.fondo
    return {
        {cx + tx * a, cy + ty * a}, {cx - tx * a, cy - ty * a},
        {cx - tx * a - nx * f, cy - ty * a - ny * f}, {cx + tx * a - nx * f, cy + ty * a - ny * f},
    }
end

-- pose ideal del robot frente a una estacion
local function pose_ideal(e)
    local n = math.rad(e.normal)
    return {e.cara[1] + D_DOCK * math.cos(n), e.cara[2] + D_DOCK * math.sin(n), envolver(n + math.pi)}
end

-- ------------------------------------------------------------ LiDAR simulado
local function lidar_escanear(pose)
    -- devuelve puntos {x,y} en el marco del ROBOT
    local ox, oy = pose[1] + LIDAR_X * math.cos(pose[3]), pose[2] + LIDAR_X * math.sin(pose[3])
    local pts = {}
    for i = 0, LIDAR_N - 1 do
        local a_rel = -math.pi + 2 * math.pi * i / LIDAR_N
        local a = pose[3] + a_rel
        local dx, dy = math.cos(a), math.sin(a)
        local best = LIDAR_RMAX
        for _, q in ipairs(POLIGONOS) do
            for k = 1, 4 do
                local p1, p2 = q[k], q[k % 4 + 1]
                local ex, ey = p2[1] - p1[1], p2[2] - p1[2]
                local den = dx * ey - dy * ex
                if math.abs(den) > 1e-12 then
                    local wx, wy = p1[1] - ox, p1[2] - oy
                    local t = (wx * ey - wy * ex) / den
                    local u = (wx * dy - wy * dx) / den
                    if t > 0.02 and u >= 0 and u <= 1 and t < best then best = t end
                end
            end
        end
        if tubo_pos and math.abs(tubo_pos[3] - LIDAR_Z) < TUBO_H / 2 then   -- el tubo cruza el plano de escaneo
            local wx, wy = ox - tubo_pos[1], oy - tubo_pos[2]
            local bq = wx * dx + wy * dy
            local cq = wx * wx + wy * wy - (TUBO_D / 2) ^ 2
            local disc = bq * bq - cq
            if disc >= 0 then
                local t = -bq - math.sqrt(disc)
                if t > 0.02 and t < best then best = t end
            end
        end
        if best < LIDAR_RMAX then
            local r = best + gauss(LIDAR_RUIDO)
            pts[#pts + 1] = {LIDAR_X + r * math.cos(a_rel), r * math.sin(a_rel)}
        end
    end
    return pts
end

-- ajuste de recta por minimos cuadrados totales + rechazo de puntos lejanos
local function ajustar_cara(pts)
    -- Combinar los rayos del mismo angulo antes de ajustar; los 40 barridos
    -- son muestras sinteticas independientes de ruido de una misma pose.
    local bins, paso = {}, 2*math.pi/LIDAR_N
    for _, p in ipairs(pts) do
        local a = atan2(p[2], p[1]-LIDAR_X)
        if p[1] > LIDAR_X and math.abs(a) < math.rad(LIDAR_VENTANA) then
            local i = math.floor((a+math.pi)/paso+0.5)%LIDAR_N
            local b = bins[i] or {0,0,0}; bins[i] = b
            b[1],b[2],b[3] = b[1]+p[1],b[2]+p[2],b[3]+1
        end
    end
    local sel = {}
    for i=0,LIDAR_N-1 do
        local b = bins[i]
        if b then sel[#sel+1]={b[1]/b[3],b[2]/b[3]} end
    end
    if #sel < 8 then return nil end
    local nx, ny, c
    for it = 1, 4 do
        local mx, my = 0, 0
        for _, p in ipairs(sel) do mx = mx + p[1]; my = my + p[2] end
        mx, my = mx / #sel, my / #sel
        local sxx, syy, sxy = 0, 0, 0
        for _, p in ipairs(sel) do
            local a, b = p[1] - mx, p[2] - my
            sxx = sxx + a * a; syy = syy + b * b; sxy = sxy + a * b
        end
        local ang = 0.5 * atan2(2 * sxy, sxx - syy)        -- direccion de la recta
        nx, ny = -math.sin(ang), math.cos(ang)             -- normal
        c = nx * mx + ny * my
        if it < 4 then
            -- V4: rechazo robusto. La banda se centra en la MEDIANA de los residuos (no en la
            -- media), asi el tubo que esta delante del tablero no arrastra la recta; banda = 3 sigma.
            local r = {}
            for i, p in ipairs(sel) do r[i] = nx * p[1] + ny * p[2] - c end
            local ord = {}
            for i = 1, #r do ord[i] = r[i] end
            table.sort(ord)
            local med = ord[math.floor((#ord + 1) / 2)]
            local sel2 = {}
            for i, p in ipairs(sel) do
                if math.abs(r[i] - med) < 3 * LIDAR_RUIDO then sel2[#sel2 + 1] = p end
            end
            if #sel2 >= 8 then sel = sel2 end
        end
    end
    if c > 0 then nx, ny, c = -nx, -ny, -c end             -- normal apuntando hacia el robot
    -- El borde se encuentra entre el ultimo rayo de la cara y el siguiente.
    -- La posicion de medio paso angular es un estimador, no prueba de que el
    -- cambio corresponda al borde del tablero ni de ausencia de oclusion.
    local tx, ty = -ny, nx
    local amin, amax = 1e9, -1e9
    for _, p in ipairs(sel) do
        local a = atan2(p[2], p[1]-LIDAR_X)
        amin, amax = math.min(amin,a), math.max(amax,a)
    end
    local function proyeccion(a)
        local dx,dy=math.cos(a),math.sin(a)
        local den=nx*dx+ny*dy
        if math.abs(den)<1e-8 then return nil end
        local d=(c-nx*LIDAR_X)/den
        if d<=0 then return nil end
        return tx*(LIDAR_X+d*dx)+ty*d*dy
    end
    local smin,smax=proyeccion(amin-paso/2),proyeccion(amax+paso/2)
    if not smin or not smax then return nil end
    local sm = (smin + smax) / 2
    local m = {nx * c + tx * sm, ny * c + ty * sm}          -- centro de la cara (marco robot)
    return {m = m, n = {nx, ny}, ancho = math.abs(smax-smin), npts = #sel}
end

-- a partir de la cara medida: pose objetivo (marco del robot) y pose del robot en el mapa
local function evaluar_docking(cara, e)
    local g = {cara.m[1] + D_DOCK * cara.n[1], cara.m[2] + D_DOCK * cara.n[2],
               envolver(atan2(-cara.n[2], -cara.n[1]))}
    local beta = atan2(cara.n[2], cara.n[1])
    local th_map = envolver(math.rad(e.normal) - beta)
    local c, s = math.cos(th_map), math.sin(th_map)
    local pos_map = {e.cara[1] - (c * cara.m[1] - s * cara.m[2]), e.cara[2] - (s * cara.m[1] + c * cara.m[2]), th_map}
    return g, pos_map
end

-- La anchura es una condicion necesaria, no prueba suficiente de identidad o
-- de visibilidad total. Fallar cerrado si no hay una cara compatible.
local function referencia_lateral_valida(cara, e)
    local a = cara and cara.ancho
    local nominal = e and e.ancho
    if type(a) ~= 'number' or a ~= a or math.abs(a) == math.huge or
       type(nominal) ~= 'number' or nominal ~= nominal or nominal <= 0 or math.abs(nominal) == math.huge then
        return false
    end
    return a >= nominal - DOCK_ANCHO_DEFICIT_MAX and a <= nominal + DOCK_ANCHO_EXCESO_MAX
end


-- ------------------------------------------------------------ cinematica del brazo
local function mat_mul(A, B)
    local C = {}
    for i = 1, 4 do C[i] = {}
        for j = 1, 4 do local s = 0
            for k = 1, 4 do s = s + A[i][k] * B[k][j] end
            C[i][j] = s end end
    return C
end
local function eye4() return {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}} end
-- rotacion de angulo q alrededor del eje (w unitario) que pasa por p
local function exp_rot(w, p, q)
    local c, s, v = math.cos(q), math.sin(q), 1 - math.cos(q)
    local x, y, z = w[1], w[2], w[3]
    local R = {{c + x * x * v, x * y * v - z * s, x * z * v + y * s},
               {y * x * v + z * s, c + y * y * v, y * z * v - x * s},
               {z * x * v - y * s, z * y * v + x * s, c + z * z * v}}
    local T = eye4()
    for i = 1, 3 do
        for j = 1, 3 do T[i][j] = R[i][j] end
        T[i][4] = p[i] - (R[i][1] * p[1] + R[i][2] * p[2] + R[i][3] * p[3])
    end
    return T
end
function fk(q)
    local T = eye4()
    for i = 1, 4 do T = mat_mul(T, exp_rot(EJES[i].w, EJES[i].p, q[i])) end
    return mat_mul(T, M_HOME)
end
local function error_tarea(q, pos)
    local T = fk(q)
    -- orientacion: el eje del tubo (columna 3) debe quedar vertical; se mide su giro alrededor del eje u
    local wx, wy, wz = T[1][3], T[2][3], T[3][3]
    local cx, cy, cz = wy * 1 - wz * 0, wz * 0 - wx * 1, 0       -- w x (0,0,1)
    local e4 = cx * T[1][1] + cy * T[2][1] + cz * T[3][1]
    return {pos[1] - T[1][4], pos[2] - T[2][4], pos[3] - T[3][4], math.asin(math.max(-1, math.min(1, e4)))}
end
local function resolver4(A, b)            -- Gauss con pivoteo
    local n = 4
    for i = 1, n do A[i][n + 1] = b[i] end
    for c = 1, n do
        local piv = c
        for r = c + 1, n do if math.abs(A[r][c]) > math.abs(A[piv][c]) then piv = r end end
        A[c], A[piv] = A[piv], A[c]
        for r = c + 1, n do
            local f = A[r][c] / A[c][c]
            for k = c, n + 1 do A[r][k] = A[r][k] - f * A[c][k] end
        end
    end
    local x = {}
    for i = n, 1, -1 do
        local s = A[i][n + 1]
        for k = i + 1, n do s = s - A[i][k] * x[k] end
        x[i] = s / A[i][i]
    end
    return x
end
-- cinematica inversa numerica (minimos cuadrados amortiguados, pasos limitados)
local function ik_desde(pos, q0)
    local q = {q0[1], q0[2], q0[3], q0[4]}
    for it = 1, 80 do
        local e = error_tarea(q, pos)
        if math.abs(e[1]) + math.abs(e[2]) + math.abs(e[3]) < 1e-6 and math.abs(e[4]) < 1e-6 then break end
        local J = {}
        for i = 1, 4 do J[i] = {} end
        for j = 1, 4 do
            local q2 = {q[1], q[2], q[3], q[4]}; q2[j] = q2[j] + 1e-6
            local e2 = error_tarea(q2, pos)
            for i = 1, 4 do J[i][j] = -(e2[i] - e[i]) / 1e-6 end
        end
        local A, b = {}, {}
        for i = 1, 4 do A[i] = {}
            for j = 1, 4 do local s = (i == j) and 1e-3 or 0
                for k = 1, 4 do s = s + J[k][i] * J[k][j] end
                A[i][j] = s end
            local t = 0
            for k = 1, 4 do t = t + J[k][i] * e[k] end
            b[i] = t
        end
        local dq = resolver4(A, b)
        local m = 0
        for i = 1, 4 do m = math.max(m, math.abs(dq[i])) end
        local f = m > 0.2 and 0.2 / m or 1                       -- paso maximo 0,2 rad
        for i = 1, 4 do q[i] = q[i] + f * dq[i] end
    end
    local e = error_tarea(q, pos)
    return q, math.sqrt(e[1] ^ 2 + e[2] ^ 2 + e[3] ^ 2) + math.abs(e[4]) * 0.01
end
LIMITES = {{-150, 150}, {-120, 120}, {-120, 120}, {-120, 120}}   -- grados, respecto a la pose del STEP (ajustar a los servos)
local function dentro(q)
    for i = 1, 4 do
        local d = math.deg(q[i])
        if d < LIMITES[i][1] or d > LIMITES[i][2] then return false end
    end
    return true
end
function ik(pos, q0)
    local semillas = {q0, {q0[1], 0, 0, 0}, {0, 0, 0, 0}, {q0[1], -0.7, 0, 0.7}, {q0[1], -0.2, -0.1, 0.3}, {q0[1], 0.3, -0.6, 0.9}}
    local mejor, costo = nil, 1e9
    for _, s0 in ipairs(semillas) do
        local q, err = ik_desde(pos, s0)
        if err < 1e-4 and dentro(q) then
            local c = 0
            for i = 1, 4 do c = c + (q[i] - q0[i]) ^ 2 end
            if c < costo then mejor, costo = q, c end
            if s0 == q0 and c < 0.05 then break end               -- la solucion cercana basta
        end
    end
    if not mejor then
        msg('ERROR: posicion fuera del alcance o de los limites del brazo'); return nil
    end
    return mejor
end
local function quintica(t) t = math.max(0, math.min(1, t)); return t * t * t * (10 - 15 * t + 6 * t * t) end

-- ------------------------------------------------------------ escena
local function importar(nombre, color, padre)
    local h = sim.importShape(4, CARPETA .. nombre .. '.stl', 0, 0.0001, 0.001)
    sim.setObjectName(h, nombre)
    sim.setShapeColor(h, nil, sim.colorcomponent_ambient_diffuse, color)
    sim.setObjectInt32Parameter(h, sim.shapeintparam_static, 1)
    sim.setObjectInt32Parameter(h, sim.shapeintparam_respondable, 0)
    if padre then sim.setObjectParent(h, padre, true) end
    return h
end

local function matriz_marco(o, z)
    -- marco con eje z = z (unitario) y origen o; x cualquiera perpendicular
    local ax = math.abs(z[1]) < 0.9 and {1, 0, 0} or {0, 1, 0}
    local x = {ax[2] * z[3] - ax[3] * z[2], ax[3] * z[1] - ax[1] * z[3], ax[1] * z[2] - ax[2] * z[1]}
    local n = math.sqrt(x[1] ^ 2 + x[2] ^ 2 + x[3] ^ 2); x = {x[1] / n, x[2] / n, x[3] / n}
    local y = {z[2] * x[3] - z[3] * x[2], z[3] * x[1] - z[1] * x[3], z[1] * x[2] - z[2] * x[1]}
    return {x[1], y[1], z[1], o[1], x[2], y[2], z[2], o[2], x[3], y[3], z[3], o[3]}
end

local function dummy_en(nombre, m, padre)
    local d = sim.createDummy(0.008, nil)
    sim.setObjectName(d, nombre)
    sim.setObjectMatrix(d, -1, m)
    if padre then sim.setObjectParent(d, padre, true) end
    return d
end

local function borrar_arbol(nombre)
    local h = sim.getObjectHandle(nombre .. '@silentError')
    if h ~= -1 then
        local objs = sim.getObjectsInTree(h, sim.handle_all, 0)
        for i = #objs, 1, -1 do sim.removeObject(objs[i]) end
    end
end

local function construir_robot()
    for _, n in ipairs({'Robot_Movil', 'Robot_V3', 'Robot_V4'}) do borrar_arbol(n) end   -- robots de etapas anteriores
    local robot = sim.createDummy(0.02, nil)
    sim.setObjectName(robot, 'Robot_V4')
    sim.setObjectPosition(robot, -1, {0, 0, 0})
    importar('base_chasis', {0.75, 0.74, 0.70}, robot)
    importar('base_electronica', {0.40, 0.70, 0.35}, robot)
    importar('brazo_base', {0.72, 0.72, 0.70}, robot)
    local centros = {
        rueda_del_izq = {0.0751, 0.0978, 0.0387}, rueda_del_der = {0.0751, -0.0978, 0.0387},
        rueda_tras_izq = {-0.0749, 0.0978, 0.0387}, rueda_tras_der = {-0.0750, -0.0978, 0.0387},
    }
    for nombre, c in pairs(centros) do
        local eje = sim.createDummy(0.01, nil)
        sim.setObjectName(eje, 'eje_' .. nombre)
        sim.setObjectPosition(eje, -1, c)
        sim.setObjectParent(eje, robot, true)
        importar(nombre, {0.22, 0.22, 0.22}, eje)
    end
    -- engranaje del potenciometro de q1 (gira con la tornamesa, en sentido contrario)
    local pe = dummy_en('piv_engranaje', matriz_marco({ENGR_POT[1], ENGR_POT[2], 0.1}, {0, 0, 1}), robot)
    importar('brazo_engranaje_pot', {0.85, 0.35, 0.19}, pe)
    -- cadena del brazo: q1 -> L1 -> q2 -> L2 -> q3 -> L3 -> q4 -> L4
    local padre = robot
    local colores = {{0.55, 0.55, 0.55}, {0.22, 0.54, 0.87}, {0.22, 0.54, 0.87}, {0.11, 0.62, 0.46}}
    for i = 1, 4 do
        local j = sim.createJoint(sim.joint_revolute_subtype, sim.jointmode_passive, 0, {0.03, 0.006}, nil, nil)
        sim.setObjectName(j, 'q' .. i)
        sim.setObjectMatrix(j, -1, matriz_marco(EJES[i].p, EJES[i].w))
        sim.setObjectParent(j, padre, true)
        local L = importar('L' .. i, colores[i], j)
        padre = L
    end
    -- garra: marco con z = eje de los pivotes; cada dedo gira alrededor de su pivote
    local marco = dummy_en('garra_marco', matriz_marco(PIV_A, EJES[4].w), padre)
    local da = dummy_en('piv_dedo_A', matriz_marco(PIV_A, EJES[4].w), marco)
    importar('dedo_A', {0.36, 0.79, 0.65}, da)
    local db = dummy_en('piv_dedo_B', matriz_marco(PIV_B, EJES[4].w), marco)
    importar('dedo_B', {0.36, 0.79, 0.65}, db)
    return robot
end

local function hoyo(e)                              -- eje del agujero de la gradilla (mapa)
    local n = math.rad(e.normal)
    return {e.cara[1] + math.cos(n) * HOYO_DIST, e.cara[2] + math.sin(n) * HOYO_DIST, TUBO_Z0}
end

local function construir_estaciones()
    for nombre, e in pairs(ESTACIONES) do
        e._esq = esquinas_estacion(e)
        local n = math.rad(e.normal)
        if sim.getObjectHandle('Estacion_' .. nombre .. '@silentError') == -1 then
            local cx, cy = e.cara[1] - math.cos(n) * e.fondo / 2, e.cara[2] - math.sin(n) * e.fondo / 2
            local h = sim.createPureShape(0, 16 + 2, {e.fondo, e.ancho, e.alto}, 0, nil)
            sim.setObjectName(h, 'Estacion_' .. nombre)
            sim.setObjectPosition(h, -1, {cx, cy, e.alto / 2})
            sim.setObjectOrientation(h, -1, {0, 0, n})
            sim.setShapeColor(h, nil, sim.colorcomponent_ambient_diffuse, {0.95, 0.75, 0.35})
            sim.setObjectInt32Parameter(h, sim.shapeintparam_respondable, 0)
        end
        borrar_arbol('Gradilla_' .. nombre)
        local gx, gy = e.cara[1] + math.cos(n) * GRAD_FONDO / 2, e.cara[2] + math.sin(n) * GRAD_FONDO / 2
        local g = sim.createPureShape(0, 16 + 2, {GRAD_FONDO, GRAD_ANCHO, GRAD_ALTO}, 0, nil)
        sim.setObjectName(g, 'Gradilla_' .. nombre)
        sim.setObjectPosition(g, -1, {gx, gy, GRAD_ALTO / 2})
        sim.setObjectOrientation(g, -1, {0, 0, n})
        sim.setShapeColor(g, nil, sim.colorcomponent_ambient_diffuse, {0.55, 0.75, 0.95})
        sim.setObjectInt32Parameter(g, sim.shapeintparam_respondable, 0)
        local p = hoyo(e)                                 -- marca del agujero (anillo oscuro)
        local m = sim.createPureShape(2, 16, {TUBO_D + 0.004, TUBO_D + 0.004, 0.002}, 0, nil)
        sim.setObjectPosition(m, -1, {p[1], p[2], GRAD_ALTO + 0.001})
        sim.setShapeColor(m, nil, sim.colorcomponent_ambient_diffuse, {0.1, 0.1, 0.1})
        sim.setObjectInt32Parameter(m, sim.shapeintparam_respondable, 0)
        sim.setObjectParent(m, g, true)
    end
end

local function esquinas_obstaculo(o)
    local g = math.rad(o.giro); local c, s = math.cos(g), math.sin(g)
    local a, b = o.lados[1] / 2, o.lados[2] / 2
    local q = {}
    for _, d in ipairs({{a, b}, {-a, b}, {-a, -b}, {a, -b}}) do
        q[#q + 1] = {o.centro[1] + c * d[1] - s * d[2], o.centro[2] + s * d[1] + c * d[2]}
    end
    return q
end

local function construir_obstaculos()
    for i = 1, 10 do borrar_arbol('Obstaculo_' .. i) end
    POLIGONOS = {}
    for _, e in pairs(ESTACIONES) do POLIGONOS[#POLIGONOS + 1] = e._esq end
    for i, o in ipairs(OBSTACULOS) do
        local h = sim.createPureShape(0, 16 + 2, {o.lados[1], o.lados[2], o.alto}, 0, nil)
        sim.setObjectName(h, 'Obstaculo_' .. i)
        sim.setObjectPosition(h, -1, {o.centro[1], o.centro[2], o.alto / 2})
        sim.setObjectOrientation(h, -1, {0, 0, math.rad(o.giro)})
        sim.setShapeColor(h, nil, sim.colorcomponent_ambient_diffuse, {0.45, 0.45, 0.50})
        sim.setObjectInt32Parameter(h, sim.shapeintparam_respondable, 0)
        POLIGONOS[#POLIGONOS + 1] = esquinas_obstaculo(o)
    end
end

-- zona conocida de cada estacion (tablero + gradilla + tubo), agrandada 6 cm por el error de la odometria:
-- lo que cae ahi es parte del mapa, no un obstaculo
local function en_estacion(q)
    for _, e in pairs(ESTACIONES) do
        local n = math.rad(e.normal); local nx, ny = math.cos(n), math.sin(n)
        local dx, dy = q[1] - e.cara[1], q[2] - e.cara[2]
        local sn, st = dx * nx + dy * ny, -dx * ny + dy * nx
        if sn > -e.fondo - 0.03 and sn < GRAD_FONDO + 0.06 and math.abs(st) < e.ancho / 2 + 0.06 then return true end
    end
    return false
end

-- puntos del barrido que caen en el pasillo de adelante, antes de la meta y fuera de las estaciones
local function hay_obstaculo(pts, d_meta)
    local n, dmin = 0, 1e9
    for _, p in ipairs(pts) do
        if p[1] > 0 and math.abs(p[2]) < PASILLO and p[1] < D_DETECCION and p[1] < d_meta + 0.12
           and not en_estacion(componer(odo, {p[1], p[2], 0})) then
            n = n + 1; dmin = math.min(dmin, p[1])
        end
    end
    return n >= 3, dmin
end

-- distancia de un punto (mapa) a la zona de una estacion (tablero + gradilla)
local function dist_estaciones(q)
    local dmin = 1e9
    for _, e in pairs(ESTACIONES) do
        local n = math.rad(e.normal); local nx, ny = math.cos(n), math.sin(n)
        local dx, dy = q[1] - e.cara[1], q[2] - e.cara[2]
        local sn, st = dx * nx + dy * ny, -dx * ny + dy * nx
        local en = math.max(0, -e.fondo - sn, sn - GRAD_FONDO)
        local et = math.max(0, math.abs(st) - e.ancho / 2)
        dmin = math.min(dmin, math.sqrt(en * en + et * et))
    end
    return dmin
end

local function dentro_area(p)
    return p[1] > AREA[1] + R_ROBOT and p[1] < AREA[3] - R_ROBOT and p[2] > AREA[2] + R_ROBOT and p[2] < AREA[4] - R_ROBOT
end

-- mide el obstaculo y arma el desvio (todo en el marco de la odometria, que es lo que el robot conoce)
-- devuelve la lista de poses intermedias y un texto con la decision
local function planificar_desvio(pts, meta, es_estacion)
    local o = odo
    local ux, uy = meta[1] - o[1], meta[2] - o[2]
    local L = math.sqrt(ux * ux + uy * uy); ux, uy = ux / L, uy / L      -- direccion de la ruta
    local nx, ny = -uy, ux                                               -- izquierda de la ruta
    -- 1) puntos candidatos (delante, a menos de 0,8 m y antes de la meta), en coordenadas de la ruta
    local cand = {}
    for _, p in ipairs(pts) do
        local q = componer(o, {p[1], p[2], 0})
        local a = (q[1] - o[1]) * ux + (q[2] - o[2]) * uy
        local l = (q[1] - o[1]) * nx + (q[2] - o[2]) * ny
        if a > 0 and a < 0.8 and a < L + 0.12 and math.abs(l) < 0.45 and not en_estacion(q) then cand[#cand + 1] = {a, l, q} end
    end
    if #cand == 0 then return nil end
    -- 2) agrupar: se parte del punto mas cercano y se agregan los vecinos a menos de 6 cm
    table.sort(cand, function(x, y) return x[1] < y[1] end)
    local grupo, usado = {cand[1]}, {[1] = true}
    local cambio = true
    while cambio do
        cambio = false
        for i, c in ipairs(cand) do
            if not usado[i] then
                for _, gq in ipairs(grupo) do
                    if (c[1] - gq[1]) ^ 2 + (c[2] - gq[2]) ^ 2 < 0.06 ^ 2 then
                        grupo[#grupo + 1] = c; usado[i] = true; cambio = true; break
                    end
                end
            end
        end
    end
    local a0, a1, l0, l1 = 1e9, -1e9, 1e9, -1e9
    for _, c in ipairs(grupo) do
        a0 = math.min(a0, c[1]); a1 = math.max(a1, c[1]); l0 = math.min(l0, c[2]); l1 = math.max(l1, c[2])
    end
    local a_fin = math.max(a1, a0 + PROF_SUPUESTA)                       -- cara de atras supuesta
    local det = {a0 = a0, a1 = a_fin, l0 = l0, l1 = l1, n = #grupo, ux = ux, uy = uy, nx = nx, ny = ny, o = {o[1], o[2]}}
    -- 3) dos opciones: rodear por la izquierda o por la derecha
    local libre = R_ROBOT + MARGEN
    local function ruta(off)
        local function P(a, l) return {o[1] + ux * a + nx * l, o[2] + uy * a + ny * l} end
        local w1 = P(0, off)                                             -- se aparta de lado
        local a2 = a_fin + libre                                         -- pasa el obstaculo
        -- en el punto 2 el carro gira en el sitio: se aleja si queda a menos de R_ROBOT + MARGEN de una estacion
        while dist_estaciones(P(a2, off)) < libre + 0.04 and a2 < L do a2 = a2 + 0.01 end   -- +4 cm por el error de odometria
        local w2 = P(a2, off)
        local pts_r = {w1, w2}
        local ok = dentro_area(w1) and dentro_area(w2)
        return pts_r, ok
    end
    local izq, ok_i = ruta(l1 + libre)
    local der, ok_d = ruta(l0 - libre)
    local lado, wps
    if ok_i and (not ok_d or math.abs(l1 + libre) <= math.abs(l0 - libre)) then lado, wps = 'izquierda', izq
    elseif ok_d then lado, wps = 'derecha', der
    else return nil, det end
    local motivo
    if ok_i and ok_d then motivo = 'es el desvio mas corto' else motivo = 'el otro lado se sale del area' end
    -- 4) poses: cada una mira hacia la siguiente
    -- (la pose de llegada ya esta 10 cm antes del docking, asi que girar en ella no toca la gradilla)
    local lista = {wps[1], wps[2]}
    local poses = {}
    for i, p in ipairs(lista) do
        local sig = lista[i + 1] or meta
        poses[#poses + 1] = {p[1], p[2], atan2(sig[2] - p[2], sig[1] - p[1])}
    end
    det.lado = lado; det.motivo = motivo; det.poses = poses
    return poses, det
end

local function dibujar_escenario()
    local negro = sim.addDrawingObject(sim.drawing_lines, 3, 0, -1, 100, {0, 0, 0})
    local esq = {{0, 0}, {1.4, 0}, {1.4, 0.9}, {0, 0.9}, {0, 0}}
    for i = 1, 4 do sim.addDrawingObjectItem(negro, {esq[i][1], esq[i][2], 0.001, esq[i + 1][1], esq[i + 1][2], 0.001}) end
    local refs = sim.addDrawingObject(sim.drawing_quadpoints, 0.08, 0, -1, 10, {0.1, 0.1, 0.1})
    for _, p in ipairs({{0.1, 0.1}, {1.3, 0.1}, {1.3, 0.8}, {0.1, 0.8}}) do sim.addDrawingObjectItem(refs, {p[1], p[2], 0.002, 0, 0, 1}) end
    local verde = sim.addDrawingObject(sim.drawing_lines, 4, 0, -1, 100, {0.1, 0.7, 0.2})
    local rojo = sim.addDrawingObject(sim.drawing_spherepoints, 0.02, 0, -1, 100, {0.9, 0.1, 0.1})
    local prev = INICIO
    for _, o in ipairs(MISION) do
        sim.addDrawingObjectItem(verde, {prev[1], prev[2], 0.003, o[1], o[2], 0.003})
        sim.addDrawingObjectItem(rojo, {o[1], o[2], 0.01})
        prev = o
    end
end

-- ------------------------------------------------------------ garra, tubo y acciones del brazo
local function poner_garra(ap)                      -- ap > 0 abre (grados por dedo)
    sim.setObjectOrientation(H.dedo_A, H.marco, {0, 0, -math.rad(ap)})
    sim.setObjectOrientation(H.dedo_B, H.marco, {0, 0, math.rad(ap)})
end

local function poner_brazo(q)
    for i = 1, 4 do sim.setJointPosition(H.q[i], q[i]) end
    sim.setObjectOrientation(H.engranaje, robot, {0, 0, -RELACION_POT * q[1]})
end

local function centro_caja(e)                      -- centro de la cara superior de la estacion (mapa)
    local n = math.rad(e.normal)
    return {e.cara[1] - math.cos(n) * e.fondo / 2, e.cara[2] - math.sin(n) * e.fondo / 2, e.alto}
end

local function mapa_a_robot(p, pose)                -- punto del mapa al marco del robot (segun la pose dada)
    local dx, dy = p[1] - pose[1], p[2] - pose[2]
    local c, s = math.cos(pose[3]), math.sin(pose[3])
    return {c * dx + s * dy, -s * dx + c * dy}
end

local function tcp_mundo()                          -- TCP real en el mapa: posicion y rotacion (pose real + cinematica)
    local T = fk(q_brazo)
    local c, s = math.cos(real[3]), math.sin(real[3])
    local p = {real[1] + c * T[1][4] - s * T[2][4], real[2] + s * T[1][4] + c * T[2][4], T[3][4]}
    local R = {}
    for i = 1, 3 do R[i] = {} end
    for j = 1, 3 do
        R[1][j] = c * T[1][j] - s * T[2][j]; R[2][j] = s * T[1][j] + c * T[2][j]; R[3][j] = T[3][j]
    end
    return p, R
end

local function mover_tubo()                         -- el tubo sujeto sigue a la garra
    local p, R = tcp_mundo()
    local o = tubo_offset
    local pt = {p[1] + R[1][1] * o[1] + R[1][2] * o[2] + R[1][3] * o[3],
                p[2] + R[2][1] * o[1] + R[2][2] * o[2] + R[2][3] * o[3],
                p[3] + R[3][1] * o[1] + R[3][2] * o[2] + R[3][3] * o[3]}
    sim.setObjectMatrix(H.tubo, -1, {R[1][1], R[1][2], R[1][3], pt[1], R[2][1], R[2][2], R[2][3], pt[2],
                                     R[3][1], R[3][2], R[3][3], pt[3]})
    tubo_pos = pt
end

-- Convierte el centro deseado del tubo a un objetivo del TCP usando el offset
-- medido al sujetar y la orientacion del TCP expresada en el marco del robot.
function objetivo_tcp_para_tubo(centro, rotacion, offset)
    local p = {}
    for i = 1, 3 do
        p[i] = centro[i] - (rotacion[i][1]*offset[1] + rotacion[i][2]*offset[2] + rotacion[i][3]*offset[3])
    end
    return p
end

function comprobar_colocacion(pt, destino, vertical)
    local dx, dy = pt[1] - destino[1], pt[2] - destino[2]
    local err = math.sqrt(dx*dx + dy*dy)
    local dz = pt[3] - (destino[3] + TUBO_H / 2)
    local ang = math.deg(math.acos(math.max(-1, math.min(1, vertical))))
    return err <= 0.002 and math.abs(dz) <= 0.003 and ang <= 3, err, dz, ang
end

local function iniciar_brazo(o, e)
    local ph = hoyo(e)
    local pr = mapa_a_robot(ph, odo)                -- el robot usa SU estimacion de pose (odometria reanclada)
    local p = {pr[1], pr[2], Z_AGARRE}
    if o[5] == 'dejar' and con_tubo then
        -- Al agarrar se conserva la posicion real relativa tubo/TCP. Corregir
        -- el objetivo con esa medida, no con la pose real global del tubo.
        local centro = {pr[1], pr[2], ph[3] + TUBO_H / 2}
        local semilla = q_brazo
        for _ = 1, 3 do
            local q = ik(p, semilla)
            if not q then msg('ERROR: IK al compensar el agarre'); return false end
            p = objetivo_tcp_para_tubo(centro, fk(q), tubo_offset)
            semilla = q
        end
    end
    local arriba = {p[1], p[2], p[3] + Z_ARRIBA - Z_AGARRE}
    local d = math.sqrt(p[1] ^ 2 + p[2] ^ 2)
    if d < 1e-9 then msg('ERROR: objetivo del brazo degenerado'); return false end
    local via = {p[1] - VIA_ATRAS * p[1] / d, p[2] - VIA_ATRAS * p[2] / d, Z_VIA + p[3] - Z_AGARRE}
    acciones = {}
    local function A(x) acciones[#acciones + 1] = x end
    -- comprobacion previa: si algun punto queda fuera del alcance, no se mueve el brazo (no se cae el script)
    local qv = ik(via, q_brazo); local qa = qv and ik(arriba, qv); local qg = qa and ik(p, qa)
    if not (qv and qa and qg) then
        msg(string.format('AVISO: el brazo no alcanza el tubo desde esta pose (agujero a %.3f, %.3f m del robot); se omite el brazo', pr[1], pr[2]))
        return false
    end
    if o[5] == 'coger' then
        A{tipo = 'garra', ap = AP_ABIERTA, T = T_GARRA}
        A{tipo = 'articular', q = qv, T = T_ARTICULAR}
        A{tipo = 'cartesiano', p = arriba, T = T_CARTESIANO}
        A{tipo = 'cartesiano', p = p, T = T_CARTESIANO}          -- baja vertical alrededor del tubo
        A{tipo = 'garra', ap = AP_TUBO, T = T_GARRA}
        A{tipo = 'sujetar', est = o[4]}
        A{tipo = 'cartesiano', p = arriba, T = T_CARTESIANO}     -- saca el tubo de la gradilla
        A{tipo = 'cartesiano', p = via, T = T_CARTESIANO}
        A{tipo = 'articular', q = q_transporte, T = T_ARTICULAR}
    else
        A{tipo = 'articular', q = qv, T = T_ARTICULAR}
        A{tipo = 'cartesiano', p = arriba, T = T_CARTESIANO}
        A{tipo = 'cartesiano', p = p, T = T_CARTESIANO}          -- mete el tubo en el agujero
        A{tipo = 'soltar', est = o[4], destino = ph} -- comprueba antes de abrir
        A{tipo = 'garra', ap = AP_ABIERTA, T = T_GARRA}
        A{tipo = 'cartesiano', p = arriba, T = T_CARTESIANO}
        A{tipo = 'cartesiano', p = via, T = T_CARTESIANO}
        A{tipo = 'garra', ap = AP_TUBO, T = T_GARRA}
        A{tipo = 'articular', q = q_transporte, T = T_ARTICULAR}
    end
    accion = nil
    return true
end

-- ejecuta la accion actual; devuelve true cuando ya no quedan acciones
local function paso_brazo(t)
    if not accion then
        if #acciones == 0 then return true end
        accion = table.remove(acciones, 1); accion.t0 = t
        accion.q0 = {q_brazo[1], q_brazo[2], q_brazo[3], q_brazo[4]}
        local T = fk(q_brazo); accion.p0 = {T[1][4], T[2][4], T[3][4]}; accion.ap0 = ap_garra
    end
    local a = accion
    if a.tipo == 'sujetar' then
        local tc, R = tcp_mundo()
        local pt = tubo_pos
        local d = {pt[1] - tc[1], pt[2] - tc[2], pt[3] - tc[3]}
        tubo_offset = {R[1][1] * d[1] + R[2][1] * d[2] + R[3][1] * d[3], R[1][2] * d[1] + R[2][2] * d[2] + R[3][2] * d[3],
                       R[1][3] * d[1] + R[2][3] * d[2] + R[3][3] * d[3]}
        local err = math.sqrt(d[1] ^ 2 + d[2] ^ 2)
        -- Umbral provisional geometrico, no verifica contacto fisico.
        local vertical_tubo = sim.getObjectMatrix(H.tubo, -1)[11]
        local altura_prevista = TUBO_Z0 + TUBO_H / 2
        local offset_altura = Z_AGARRE - altura_prevista
        if err > 0.002 or math.abs((tc[3] - pt[3]) - offset_altura) > 0.003
            or vertical_tubo < math.cos(math.rad(3)) then
            msg('ERROR: agarre fuera de tolerancia geometrica'); return nil
        end
        resumen_mision[#resumen_mision + 1] = {est = a.est, tipo = 'agarre', err = err}
        msg(string.format('Tubo sujeto en %s: error entre el eje del tubo y el centro de la garra = %.1f mm', a.est, err * 1000))
        con_tubo = true; accion = nil; return false
    elseif a.tipo == 'soltar' then
        local pt = tubo_pos
        local _, R = tcp_mundo()
        -- Sin reposicionar el tubo: umbrales provisionales, requieren validacion visual.
        local aceptable, err, dz, inclinacion = comprobar_colocacion(pt, a.destino, R[3][3])
        local detalle = string.format('colocacion: error_xy=%.3f mm, error_z=%+.3f mm, inclinacion=%.3f grados; limites=2 mm, 3 mm, 3 grados', err*1000, dz*1000, inclinacion)
        print(detalle)
        diagnostico_colocacion = string.format('colocacion_fuera_tolerancia_xy_%.3fmm_z_%+.3fmm_ang_%.3fgrados', err*1000, dz*1000, inclinacion)
        if not aceptable then
            msg('ERROR: '..detalle); return nil
        end
        con_tubo = false
        resumen_mision[#resumen_mision + 1] = {est = a.est, tipo = 'colocacion', err = err}
        msg(string.format('Tubo dejado en %s: error respecto al eje del agujero = %.1f mm', a.est, err * 1000))
        accion = nil; return false
    end
    local sfac = quintica((t - a.t0) / a.T)
    if a.tipo == 'articular' then
        for i = 1, 4 do q_brazo[i] = a.q0[i] + sfac * (a.q[i] - a.q0[i]) end
    elseif a.tipo == 'cartesiano' then
        local p = {a.p0[1] + sfac * (a.p[1] - a.p0[1]), a.p0[2] + sfac * (a.p[2] - a.p0[2]), a.p0[3] + sfac * (a.p[3] - a.p0[3])}
        local qn = ik(p, q_brazo)
        if qn then q_brazo = qn else
            msg('ERROR: IK cartesiana sin solucion; mision bloqueada'); return nil
        end
    elseif a.tipo == 'garra' then
        ap_garra = a.ap0 + sfac * (a.ap - a.ap0)
        poner_garra(ap_garra)
    end
    poner_brazo(q_brazo)
    if t - a.t0 >= a.T then accion = nil end
    return false
end

-- ------------------------------------------------------------ ciclo
-- Banco ROS incremental: solo base y cuatro juntas; no realiza toma ni entrega.
local ros, guardia, reloj, objetivos_ros, velocidades_ros, pubs_ros, subs_ros, ultima_publicacion_ros, apertura_objetivo
local take_phase, take_reason, tube_phase, tube_reason, object_state, grip_reason = "inactiva", "ninguna", "lista", "ninguna", "libre", "ninguna"
local secuencia_ros, secuencia_tipo, secuencia_elevacion, secuencia_retiro, pendiente_agarre, ultima_llegada
local nav_destino, nav_activa, nav_motivo, nav_v, nav_w, modo_ros, modo_recibido = "-", false, "esperando_orden", 0, 0, "DETENIDO", 0
local reloj_fallido = false
local function leer_reloj_seguro()
    if reloj_fallido then return nil end
    local ok, ahora = pcall(reloj.leer)
    if ok then return ahora end
    -- Enclavamiento local: el brazo conserva sus posiciones actuales; el tubo
    -- no se recoloca y la base deja de integrarse inmediatamente.
    reloj_fallido = true
    guardia:parar(); v, w = 0, 0; nav_v, nav_w = 0, 0
    nav_activa = false; fase = 'bloqueado'; nav_motivo = 'reloj_monotono_fallido'
    secuencia_ros = false; acciones = {}; accion = nil; pendiente_agarre = false
    take_phase, take_reason = 'error', 'reloj_monotono_fallido'
    tube_phase, tube_reason = 'error', 'reloj_monotono_fallido'
    apertura_objetivo = ap_garra
    if objetivos_ros and q_brazo then
        for i = 1, 4 do objetivos_ros[i] = q_brazo[i] end
    end
    if ros and pubs_ros then
        pcall(ros.publish, pubs_ros.auto, {linear={x=0,y=0,z=0},angular={x=0,y=0,z=0}})
        pcall(ros.publish, pubs_ros.nav, {data='error,reloj_monotono_fallido,'..nav_destino})
        pcall(ros.publish, pubs_ros.guardia, {data='desarmada,reloj_monotono_fallido'})
    end
    print('ERROR: reloj monotono no disponible; planta detenida y enclavada')
    return nil
end
local function revisar_guardia_navegacion(armado)
    if nav_activa and not armado then
        -- La perdida exige parada y nueva mision explicita: no rearmar para seguir.
        nav_activa = false; fase = 'bloqueado'; nav_motivo = 'guardia_sin_rearme'
        nav_v, nav_w = 0, 0
    end
end
local function finito_ros(x) return x and x == x and math.abs(x) < math.huge end
local function en_movimiento_ros()
    if secuencia_ros or math.abs(v) > 0.001 or math.abs(w) > 0.001 or math.abs(apertura_objetivo - ap_garra) > 0.01 then return true end
    for i = 1, 4 do if math.abs(objetivos_ros[i] - q_brazo[i]) > 0.001 then return true end end
    return false
end
function onVelocidadAutorizada(m)
    local x, z = m.linear.x, m.angular.z
    if con_tubo and (tube_phase ~= 'viaje' or secuencia_ros or sim.getObjectMatrix(H.tubo, -1)[11] < math.cos(math.rad(8))) then
        x, z = 0, 0
    end
    if en_movimiento_ros() then
        local brazo = secuencia_ros or math.abs(apertura_objetivo - ap_garra) > 0.01
        for i = 1, 4 do if math.abs(objetivos_ros[i] - q_brazo[i]) > 0.001 then brazo = true end end
        if brazo and (x ~= 0 or z ~= 0) then x, z = 0, 0 end
    end
    local ahora = leer_reloj_seguro()
    if not ahora then return end
    guardia:recibir(x, z, ahora)
end
function onParadaAutorizada(m)
    if m.data == 'PARAR' then
        if nav_activa then nav_activa = false; nav_motivo = 'parada_autorizada'; fase = 'bloqueado' end
        guardia:parar(); v, w = 0, 0; apertura_objetivo = ap_garra
        if secuencia_ros then secuencia_ros = false; acciones = {}; accion = nil; take_phase = 'error'; take_reason = 'parada'; tube_phase = 'error'; tube_reason = 'parada' end
        pendiente_agarre = false
        for i = 1, 4 do objetivos_ros[i] = q_brazo[i] end
    end
end
local function onJuntaAutorizada(m, i)
    local x = tonumber(m.data)
    local ahora = leer_reloj_seguro()
    if not ahora then return end
    local gv, gw, armado = guardia:salida(ahora)
    if not armado or gv ~= 0 or gw ~= 0 or not finito_ros(x) or secuencia_ros or con_tubo or math.abs(v)>0.001 or math.abs(w)>0.001 or math.abs(apertura_objetivo-ap_garra)>0.01 then return end
    if x < math.rad(LIMITES[i][1]) or x > math.rad(LIMITES[i][2]) then return end
    objetivos_ros[i] = x
end
function onQ1Autorizada(m) onJuntaAutorizada(m, 1) end
function onQ2Autorizada(m) onJuntaAutorizada(m, 2) end
function onQ3Autorizada(m) onJuntaAutorizada(m, 3) end
function onQ4Autorizada(m) onJuntaAutorizada(m, 4) end
function onGarraAutorizada(m)
    local ahora = leer_reloj_seguro()
    if not ahora then return end
    local gv, gw, armado = guardia:salida(ahora)
    if not armado or gv ~= 0 or gw ~= 0 or en_movimiento_ros() then return end
    if m.data == 'abrir' then
        if con_tubo then
            if tube_phase ~= 'toma' then grip_reason = 'tubo_no_en_destino'; return end
            accion = {tipo = 'soltar', est = 'B', destino = hoyo(ESTACIONES.B)}
            if paso_brazo(sim.getSimulationTime()) == nil then
                grip_reason = diagnostico_colocacion; object_state = 'fallo'; return
            end
            object_state = 'entregado'
        end
        grip_reason = 'ninguna'; apertura_objetivo = AP_ABIERTA
    elseif m.data == 'cerrar' then
        grip_reason = 'ninguna'; pendiente_agarre = take_phase == 'listo' and not con_tubo
        apertura_objetivo = AP_TUBO
    end
end
local function habilitado_manipulacion()
    local ahora = leer_reloj_seguro()
    if not ahora then return false end
    local gv, gw, armado = guardia:salida(ahora)
    return armado and gv == 0 and gw == 0 and not en_movimiento_ros() and not nav_activa
end
local function arrancar_secuencia(lista, tipo)
    acciones = lista; accion = nil; secuencia_ros = true; secuencia_tipo = tipo
end
function onTomaAutorizada(m)
    if m.data == 'cancelar' then
        if secuencia_ros then secuencia_ros = false; acciones = {}; accion = nil; take_phase = 'cancelada'; take_reason = 'operador' end
        return
    end
    if m.data ~= 'preparar' or not habilitado_manipulacion() or con_tubo or nav_destino ~= 'A' or fase ~= 'llegado' then
        take_phase = 'error'; take_reason = 'toma_no_permitida'; return
    end
    if not iniciar_brazo(MISION[1], ESTACIONES.A) then take_phase = 'error'; take_reason = 'ik_previa'; return end
    local todas = acciones
    secuencia_elevacion = {todas[7], todas[8], todas[9]}
    arrancar_secuencia({todas[2], todas[3], todas[4]}, 'toma')
    take_phase = 'aproximando'; take_reason = 'ninguna'
end
function onTuboAutorizado(m)
    if m.data == 'detener' then
        if secuencia_ros then secuencia_ros = false; acciones = {}; accion = nil; tube_phase = 'error'; tube_reason = 'operador' end
        return
    end
    if not habilitado_manipulacion() then tube_phase = 'error'; tube_reason = 'movimiento_no_permitido'; return end
    if m.data == 'elevar' and con_tubo and secuencia_elevacion then
        arrancar_secuencia(secuencia_elevacion, 'elevar'); tube_phase = 'elevando'; tube_reason = 'ninguna'
    elseif m.data == 'bajar' and con_tubo and nav_destino == 'B' and fase == 'llegado' then
        if not iniciar_brazo(MISION[2], ESTACIONES.B) then tube_phase = 'error'; tube_reason = 'ik_previa'; return end
        local todas = acciones
        secuencia_retiro = {todas[6], todas[7], todas[8], todas[9]}
        arrancar_secuencia({todas[1], todas[2], todas[3]}, 'bajar'); tube_phase = 'bajando'; tube_reason = 'ninguna'
    elseif m.data == 'retirar' and not con_tubo and object_state == 'entregado' and secuencia_retiro then
        arrancar_secuencia(secuencia_retiro, 'retirar'); tube_phase = 'elevando'; tube_reason = 'ninguna'
    else tube_phase = 'error'; tube_reason = 'orden_o_estado_invalido' end
end
function onModoRos(m)
    local modo = string.match(m.data, '^([^,]+)')
    if modo == 'AUTO' or modo == 'MANUAL' or modo == 'DETENIDO' then
        local ahora = leer_reloj_seguro()
        if not ahora then return end
        modo_ros = modo; modo_recibido = ahora
    end
end
function onNavegacionRos(m)
    local orden = string.upper(m.data)
    if orden == 'PARAR' then
        nav_activa = false; nav_motivo = 'detenido_por_operador'; fase = 'detenido'; nav_v, nav_w = 0, 0
    elseif orden == 'A' or orden == 'B' then
        local ahora = leer_reloj_seguro()
        if not ahora then return end
        local _, _, autorizado = guardia:salida(ahora)
        if modo_ros ~= 'AUTO' or ahora - modo_recibido > 0.6 or not autorizado or en_movimiento_ros() then
            nav_activa = false; nav_destino = orden; nav_motivo = 'modo_o_reposo'; fase = 'bloqueado'; nav_v, nav_w = 0, 0
            return
        end
        k = orden == 'A' and 1 or 2
        nav_destino = orden; nav_motivo = 'ninguna'; nav_activa = true
        fase = orden == 'B' and ultima_llegada == 'A' and 'retirada_previa' or 'nav'
        sub = nil; n_desvios = 0; iter = 0; resumen[k] = nil; dock_puntos_h03 = nil
    end
end
local function iniciar_ros()
    ros = require('simROS2')
    reloj = dofile(assert(os.getenv('RA_RELOJ_H03')))
    reloj.leer() -- comprobar disponibilidad antes de habilitar los canales ROS
    guardia = dofile(assert(os.getenv('RA_GUARDIA_H03'))).nueva(0.5)
    objetivos_ros = {q_brazo[1],q_brazo[2],q_brazo[3],q_brazo[4]}
    velocidades_ros = {0,0,0,0}
    apertura_objetivo = ap_garra
    pubs_ros = {}
    pubs_ros.odom = ros.createPublisher('/ra_sim/odom','nav_msgs/msg/Odometry')
    pubs_ros.nav = ros.createPublisher('/ra_sim/navegacion_estado','std_msgs/msg/String')
    pubs_ros.guardia = ros.createPublisher('/ra_sim/planta_guardia_estado','std_msgs/msg/String')
    pubs_ros.auto = ros.createPublisher('/ra_sim/auto/cmd_vel','geometry_msgs/msg/Twist')
    pubs_ros.scan = ros.createPublisher('/ra_sim/scan','sensor_msgs/msg/LaserScan')
    pubs_ros.ruedas = ros.createPublisher('/ra_sim/wheels_raw','std_msgs/msg/String')
    pubs_ros.pose_tubo = ros.createPublisher('/ra_sim/tubo_pose','std_msgs/msg/String')
    pubs_ros.tiempo = ros.createPublisher('/ra_sim/sim_time','std_msgs/msg/String')
    pubs_ros.toma = ros.createPublisher('/ra_sim/toma_estado','std_msgs/msg/String')
    pubs_ros.tubo = ros.createPublisher('/ra_sim/tubo_movimiento_estado','std_msgs/msg/String')
    pubs_ros.garra = ros.createPublisher('/ra_sim/garra_estado','std_msgs/msg/String')
    for i=1,4 do pubs_ros[i] = ros.createPublisher('/ra_sim/q'..i..'_estado','std_msgs/msg/String') end
    subs_ros = {}
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/cmd_vel','geometry_msgs/msg/Twist','onVelocidadAutorizada')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/parada','std_msgs/msg/String','onParadaAutorizada')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/garra_cmd','std_msgs/msg/String','onGarraAutorizada')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/toma_cmd','std_msgs/msg/String','onTomaAutorizada')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/tubo_movimiento_cmd','std_msgs/msg/String','onTuboAutorizado')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/modo_estado','std_msgs/msg/String','onModoRos')
    subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/navegacion_cmd','std_msgs/msg/String','onNavegacionRos')
    for i=1,4 do subs_ros[#subs_ros+1] = ros.createSubscription('/ra_sim/autorizado/q'..i..'_cmd','std_msgs/msg/String','onQ'..i..'Autorizada') end
    sim.setBoolParam(sim.boolparam_realtime_simulation, true)
    print('RA_ROBOT_SIM_ROS_NAV_EXPERIMENTAL')
end
function publicar_ros(t)
    local ahora = leer_reloj_seguro()
    if not ahora then return end
    if ultima_publicacion_ros and ahora - ultima_publicacion_ros < 0.05 then return end
    ultima_publicacion_ros = ahora
    local stamp = ros.getTime()
    ros.publish(pubs_ros.tiempo,{data=string.format('%.9f',t)})
    ros.publish(pubs_ros.auto,{linear={x=nav_v,y=0,z=0},angular={x=0,y=0,z=nav_w}})
    local estado = 'inactivo'
    if nav_activa then estado = 'avanzar'
    elseif fase == 'llegado' then estado = 'llegado'
    elseif fase == 'bloqueado' then estado = 'error'
    elseif fase == 'detenido' then estado = 'detenido' end
    ros.publish(pubs_ros.nav,{data=estado..','..nav_motivo..','..nav_destino})
    local _, _, armada = guardia:salida(ahora)
    ros.publish(pubs_ros.guardia,{data=(armada and 'armada' or 'desarmada')..','..nav_motivo})
    local rangos = {}
    for i=1,LIDAR_N do rangos[i] = math.huge end
    local inc = 2 * math.pi / LIDAR_N
    for _, punto in ipairs(lidar_escanear(real)) do
        local x, y = punto[1] - LIDAR_X, punto[2]
        local r, ang = math.sqrt(x*x+y*y), atan2(y,x)
        local idx = math.floor((ang + math.pi) / inc + 0.5) % LIDAR_N + 1
        rangos[idx] = math.max(0.02, math.min(LIDAR_RMAX, r))
    end
    ros.publish(pubs_ros.scan,{header={stamp=stamp,frame_id='ra_laser'},angle_min=-math.pi,
        angle_max=-math.pi+inc*(LIDAR_N-1),angle_increment=inc,time_increment=0,
        scan_time=0.1,range_min=0.02,range_max=LIDAR_RMAX,ranges=rangos,intensities={}})
    ros.publish(pubs_ros.odom,{header={stamp=stamp,frame_id='odom'},child_frame_id='base_link',
        pose={pose={position={x=odo[1],y=odo[2],z=0},orientation={x=0,y=0,z=math.sin(odo[3]/2),w=math.cos(odo[3]/2)}},covariance={}},
        twist={twist={linear={x=v,y=0,z=0},angular={x=0,y=0,z=w}},covariance={}}})
    for i=1,4 do ros.publish(pubs_ros[i],{data=string.format('%d,%d,%.9f,%.9f,%.9f',stamp.sec,stamp.nanosec,q_brazo[i],velocidades_ros[i],objetivos_ros[i])}) end
    local marca=string.format('%d,%d,',stamp.sec,stamp.nanosec)
    local estado_garra = 'moviendo'
    if math.abs(ap_garra - apertura_objetivo) <= 0.01 then
        estado_garra = math.abs(ap_garra - AP_ABIERTA) <= 0.01 and 'abierta' or 'cerrada'
    end
    ros.publish(pubs_ros.garra,{data=marca..'1,'..estado_garra..','..object_state..','..grip_reason})
    local vL, vR = (v-w*CHI_ODOM*B_VIA/2)/R_RUEDA, (v+w*CHI_ODOM*B_VIA/2)/R_RUEDA
    ros.publish(pubs_ros.ruedas,{data=marca..string.format('%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f',fiI,vL,fiI,vL,fiD,vR,fiD,vR,LIDAR_X,0,LIDAR_Z)})
    local matriz = sim.getObjectMatrix(H.tubo, -1)
    ros.publish(pubs_ros.pose_tubo,{data=marca..string.format('%.9f,%.9f,%.9f,%.9f',tubo_pos[1],tubo_pos[2],tubo_pos[3],matriz[11])})
    ros.publish(pubs_ros.toma,{data=marca..take_phase..','..take_reason})
    ros.publish(pubs_ros.tubo,{data=marca..tube_phase..','..tube_reason})
end
function sysCall_init()
    sim.setBoolParam(sim.boolparam_realtime_simulation, true)
    print('PASO4_TIEMPO_REAL='..tostring(sim.getBoolParam(sim.boolparam_realtime_simulation)))
    -- La sesion debe tener una carpeta de salida nueva: nunca sobrescribir ensayos.
    for _, nombre in ipairs({'resultado_mision.csv', 'resumen_docking.csv', 'resumen_mision.csv', 'resumen_obstaculos.csv'}) do
        local existente = io.open(SALIDA .. nombre, 'r')
        if existente then existente:close(); error('Salida ya existe: ' .. SALIDA .. nombre) end
    end
    math.randomseed(SEMILLA)
    robot = sim.getObjectHandle('Robot_V4@silentError')
    if robot == -1 then robot = construir_robot() end
    H = {q = {}, marco = sim.getObjectHandle('garra_marco'), dedo_A = sim.getObjectHandle('piv_dedo_A'),
         dedo_B = sim.getObjectHandle('piv_dedo_B'), engranaje = sim.getObjectHandle('piv_engranaje')}
    for i = 1, 4 do H.q[i] = sim.getObjectHandle('q' .. i) end
    ejes = {}
    for _, n in ipairs({'rueda_del_izq', 'rueda_tras_izq', 'rueda_del_der', 'rueda_tras_der'}) do
        ejes[n] = sim.getObjectHandle('eje_' .. n)
    end
    construir_estaciones()
    construir_obstaculos()

    paso4_piezas = {}
    for _, nombre in ipairs({'base_chasis','rueda_del_izq','rueda_del_der','rueda_tras_izq','rueda_tras_der'}) do
        local h = sim.getObjectHandle(nombre)
        assert(h ~= -1, 'pieza sin identificar: '..nombre)
        assert(sim.boolAnd32(sim.getObjectSpecialProperty(h), sim.objectspecialproperty_collidable) ~= 0, 'pieza no colisionable: '..nombre)
        paso4_piezas[#paso4_piezas+1] = {nombre, h}
    end
    paso4_gradillas = {{'A',sim.getObjectHandle('Gradilla_A')}, {'B',sim.getObjectHandle('Gradilla_B')}}
    for _, e in ipairs(paso4_gradillas) do
        assert(e[2] ~= -1 and sim.boolAnd32(sim.getObjectSpecialProperty(e[2]), sim.objectspecialproperty_collidable) ~= 0, 'gradilla no colisionable')
    end
    local copia = sim.copyPasteObjects({sim.getObjectHandle('rueda_del_der')}, 0)[1]
    sim.setObjectParent(copia, -1, true)
    sim.setObjectPosition(copia, -1, {3, 3, 0.025})
    local negativo = sim.checkCollision(copia, paso4_gradillas[1][2])
    local positivo = 0
    for _, xx in ipairs({1.235, 1.25, 1.275, 1.30}) do
        for _, yy in ipairs({0.25, 0.30, 0.35}) do
            for _, zz in ipairs({0.01, 0.025, 0.05}) do
                sim.setObjectPosition(copia, -1, {xx, yy, zz})
                positivo = sim.checkCollision(copia, paso4_gradillas[1][2])
                if positivo > 0 then break end
            end
            if positivo > 0 then break end
        end
        if positivo > 0 then break end
    end
    sim.removeObject(copia)
    assert(negativo == 0 and positivo > 0, 'control de colision invalido: '..negativo..','..positivo)
    paso4_log = assert(io.open(SALIDA..'colisiones_base_gradillas.csv', 'w'))
    paso4_log:write('t_s,paso,fase,gradilla,pieza,colision\n')
    paso4_log:flush()
    paso4_ultimo = -1
    print('PASO4_CONTROL_COLISION negativo='..negativo..' positivo='..positivo)

    obstaculos_vistos = {}
    for _, n in ipairs({'Tubo_A', 'Tubo_B'}) do borrar_arbol(n) end   -- tubos decorativos de la etapa 2
    H.tubo = sim.getObjectHandle('Tubo_muestra@silentError')
    if H.tubo == -1 then
        H.tubo = sim.createPureShape(2, 16, {TUBO_D, TUBO_D, TUBO_H}, 0, nil)
        sim.setObjectName(H.tubo, 'Tubo_muestra')
        sim.setShapeColor(H.tubo, nil, sim.colorcomponent_ambient_diffuse, {0.85, 0.15, 0.15})
        sim.setObjectInt32Parameter(H.tubo, sim.shapeintparam_respondable, 0)
    end
    sim.setObjectParent(H.tubo, -1, true)
    local ct = hoyo(ESTACIONES[MISION[1][4]])
    tubo_pos = {ct[1], ct[2], ct[3] + TUBO_H / 2}
    sim.setObjectPosition(H.tubo, -1, tubo_pos)
    sim.setObjectOrientation(H.tubo, -1, {0, 0, 0})
    q_transporte = assert(ik(P_TRANSPORTE, {0, 0, 0, 0}), 'IK de transporte sin solucion')
    q_brazo = {q_transporte[1], q_transporte[2], q_transporte[3], q_transporte[4]}
    ap_garra = AP_TUBO
    poner_brazo(q_brazo); poner_garra(ap_garra)
    resumen_mision = {}; acciones = {}; accion = nil; con_tubo = false
    dibujar_escenario()
    rastro = sim.addDrawingObject(sim.drawing_lines, 6, 0, -1, 50000, {0.1, 0.35, 0.9})
    rastro_odo = sim.addDrawingObject(sim.drawing_lines, 2, 0, -1, 50000, {1.0, 0.55, 0.0})
    dib_desvio = sim.addDrawingObject(sim.drawing_lines, 4, 0, -1, 200, {0.2, 0.75, 0.95})
    dib_obst = sim.addDrawingObject(sim.drawing_lines, 3, 0, -1, 200, {0.9, 0.1, 0.6})
    t_scan = 0
    puntos_lidar = sim.addDrawingObject(sim.drawing_points + sim.drawing_cyclic, 4, 0, -1, LIDAR_N * LIDAR_PROMEDIO, {1.0, 0.0, 1.0})

    odo = {INICIO[1], INICIO[2], math.rad(INICIO[3])}
    real = {INICIO[1] + ERROR_INICIO[1], INICIO[2] + ERROR_INICIO[2], math.rad(INICIO[3] + ERROR_INICIO[3])}
    v, w, fiI, fiD = 0, 0, 0, 0
    k = 1; fase = 'nav'; sub = nil; t_espera = 0; iter = 0
    resumen = {}
    csv = io.open(SALIDA .. 'resultado_mision.csv', 'w')
    if not csv then msg('AVISO: no se pudo crear el CSV; revisa CARPETA') end
    if csv then csv:write('t_s,x_real,y_real,th_real_deg,x_odom,y_odom,th_odom_deg,v,w,paso,fase,q1_deg,q2_deg,q3_deg,q4_deg,garra_deg,con_tubo\n') end
    sim.setObjectPosition(robot, -1, {real[1], real[2], 0})
    sim.setObjectOrientation(robot, -1, {0, 0, real[3]})
    iniciar_ros()
    msg('Banco ROS de mision experimental: validacion pendiente')
end

-- controlador hacia una pose (en el marco de odometria). reversa: permite ir hacia atras.
local function ir_a(p, obj, estado, vmax, wmax, reversa)
    local dx, dy = obj[1] - p[1], obj[2] - p[2]
    local dist = math.sqrt(dx * dx + dy * dy)
    local rumbo = atan2(dy, dx)
    local signo = 1
    if reversa and math.abs(envolver(rumbo - p[3])) > math.pi / 2 then rumbo = envolver(rumbo + math.pi); signo = -1 end
    local vd, wd = 0, 0
    if estado == 'girar' then
        if dist < TOL_POS then return 0, 0, 'orientar' end
        local e = envolver(rumbo - p[3]); wd = K_W * e
        if math.abs(e) < TOL_ANG then return 0, wd, 'avanzar' end
    elseif estado == 'avanzar' then
        local e = envolver(rumbo - p[3])
        vd = signo * math.min(vmax, K_V * dist) * math.max(0, math.cos(e)); wd = K_W * e
        if dist < TOL_POS then return 0, 0, 'orientar' end
    elseif estado == 'orientar' then
        local e = envolver(obj[3] - p[3]); wd = K_W * e
        if math.abs(e) < TOL_ANG then return 0, 0, 'listo' end
    end
    return limitar(vd, vmax), limitar(wd, wmax), estado
end

local function error_frente(e)
    local id = pose_ideal(e)
    local c, s = math.cos(id[3]), math.sin(id[3])
    local dx, dy = real[1] - id[1], real[2] - id[2]
    return c * dx + s * dy, -s * dx + c * dy, math.deg(envolver(real[3] - id[3]))   -- adelante, lateral, angulo
end

local function calcular_navegacion(t)
    local v_d, w_d = 0, 0
    if fase == 'retirada_previa' then
        sub = sub or {obj = componer(odo, {-RETROCESO, 0, 0}), est = 'girar', vmax = V_DOCK, wmax = W_DOCK, rev = true}
        v_d, w_d, sub.est = ir_a(odo, sub.obj, sub.est, sub.vmax, sub.wmax, sub.rev)
        if sub.est == 'listo' then fase = 'nav'; sub = nil end
        return v_d, w_d
    end
    if k <= #MISION then
        local o = MISION[k]
        local e = o[4] and ESTACIONES[o[4]] or nil
        if fase == 'nav' or fase == 'desvio' then
            -- vigilancia con el LiDAR mientras avanza (un barrido cada 0,1 s, 10 Hz)
            if sub and sub.est == 'avanzar' and t - t_scan >= 0.1 then
                t_scan = t
                local d_meta = math.sqrt((sub.obj[1] - odo[1]) ^ 2 + (sub.obj[2] - odo[2]) ^ 2)
                local pts = lidar_escanear(real)
                local hay, dmin = hay_obstaculo(pts, d_meta)
                if hay then
                    msg(string.format('Obstaculo en el camino a %.2f m del centro del robot: se detiene para medirlo', dmin))
                    fase = 'evadir_medir'; t_espera = t; sub = nil; cola_desvio = nil
                end
            end
        end
        if fase == 'nav' then
            sub = sub or {obj = {o[1], o[2], math.rad(o[3])}, est = 'girar', vmax = V_MAX, wmax = W_MAX, rev = false}
            v_d, w_d, sub.est = ir_a(odo, sub.obj, sub.est, sub.vmax, sub.wmax, sub.rev)
            if sub.est == 'listo' then
                v_d, w_d = 0, 0
                if math.abs(v) > 0.001 or math.abs(w) > 0.001 then return 0, 0 end
                local dx, dy = sub.obj[1] - odo[1], sub.obj[2] - odo[2]
                if math.sqrt(dx * dx + dy * dy) >= TOL_POS then
                    sub.est = 'girar'; return 0, 0
                end
                if math.abs(envolver(sub.obj[3] - odo[3])) >= TOL_ANG then
                    sub.est = 'orientar'; return 0, 0
                end
                sub = nil
                if e then
                    local a, l, g = error_frente(e)
                    resumen[k] = {est = o[4], antes = {a, l, g}}
                    msg(string.format('Llegada por odometria a %s: error adelante %.1f mm, lateral %.1f mm, angulo %.2f deg',
                        o[4], a * 1000, l * 1000, g))
                end
                if e and USAR_DOCKING then
                    fase = 'dock_medir'; t_espera = t; iter = 0
                else
                    if e then resumen[k].despues = resumen[k].antes; resumen[k].iter = 0 end
                    fase = 'llegado'
                end
            end
        elseif fase == 'evadir_medir' then
            if t - t_espera > 0.1 * LIDAR_PROMEDIO + 0.5 then     -- frena y junta 5 barridos quieto
                local pts = {}
                for _ = 1, LIDAR_PROMEDIO do
                    for _, p in ipairs(lidar_escanear(real)) do pts[#pts + 1] = p end
                end
                for _, p in ipairs(pts) do
                    local q = componer(real, {p[1], p[2], 0})
                    sim.addDrawingObjectItem(puntos_lidar, {q[1], q[2], 0.093})
                end
                local poses, det = planificar_desvio(pts, {o[1], o[2], math.rad(o[3])}, e ~= nil)
                n_desvios = (n_desvios or 0) + 1
                if poses and n_desvios > MAX_DESVIOS then
                    msg('AVISO: demasiados desvios seguidos (obstaculos muy juntos); el robot se detiene'); poses = nil; det = nil
                end
                if not poses then
                    if det ~= nil or n_desvios <= MAX_DESVIOS then msg('AVISO: no hay por donde rodear el obstaculo; el robot se queda quieto') end
                    fase = 'bloqueado'
                else
                    obstaculos_vistos[#obstaculos_vistos + 1] = det
                    -- dibujo: rectangulo estimado del obstaculo y ruta del desvio (pasados a coordenadas reales
                    -- solo para dibujar; el robot planifica en su odometria)
                    local function P(a, l) return {det.o[1] + det.ux * a + det.nx * l, det.o[2] + det.uy * a + det.ny * l} end
                    local c = {P(det.a0, det.l0), P(det.a0, det.l1), P(det.a1, det.l1), P(det.a1, det.l0)}
                    for i = 1, 4 do local p1, p2 = c[i], c[i % 4 + 1]; sim.addDrawingObjectItem(dib_obst, {p1[1], p1[2], 0.16, p2[1], p2[2], 0.16}) end
                    local prev = {odo[1], odo[2]}
                    for _, p in ipairs(poses) do
                        sim.addDrawingObjectItem(dib_desvio, {prev[1], prev[2], 0.006, p[1], p[2], 0.006}); prev = p
                    end
                    sim.addDrawingObjectItem(dib_desvio, {prev[1], prev[2], 0.006, o[1], o[2], 0.006})
                    msg(string.format('Obstaculo medido (%d puntos): cara a %.2f m, ancho visto %.2f m. Se rodea por la %s (%s), %d puntos de paso',
                        det.n, det.a0, det.l1 - det.l0, det.lado, det.motivo, #poses))
                    cola_desvio = {}
                    for i, p in ipairs(poses) do cola_desvio[i] = p end   -- copia (det.poses queda para el resumen)
                    fase = 'desvio'; sub = nil
                end
            end
        elseif fase == 'desvio' then
            if not sub then
                if #cola_desvio == 0 then
                    fase = 'nav'                                   -- retoma la meta original
                else
                    sub = {obj = table.remove(cola_desvio, 1), est = 'girar', vmax = V_MAX, wmax = W_MAX, rev = false}
                end
            end
            if sub then
                v_d, w_d, sub.est = ir_a(odo, sub.obj, sub.est, sub.vmax, sub.wmax, sub.rev)
                if sub.est == 'listo' then sub = nil end
            end
        elseif fase == 'bloqueado' then
            v_d, w_d = 0, 0
        elseif fase == 'dock_medir' then
            -- Las muestras se recogen en callbacks sucesivos. Evita bloquear
            -- la publicacion ROS durante 40 barridos y mezcla de poses si la
            -- base aun esta frenando. El timeout externo permanece vigente.
            if math.abs(v) > 0.001 or math.abs(w) > 0.001 then
                dock_puntos_h03 = nil; t_espera = t
                return 0,0
            end
            if not dock_puntos_h03 then
                if t - t_espera <= 0.1 * LIDAR_PROMEDIO + 0.1 then return 0,0 end
                dock_puntos_h03 = {}; dock_cantidad_h03 = 0; dock_ultimo_h03 = t-0.1
            end
            if t - dock_ultimo_h03 >= 0.1-1e-9 then
                for _,p in ipairs(lidar_escanear(real)) do dock_puntos_h03[#dock_puntos_h03+1]=p end
                dock_cantidad_h03 = dock_cantidad_h03 + 1; dock_ultimo_h03 = t
            end
            if dock_cantidad_h03 >= DOCK_BARRIDOS then
                local pts = dock_puntos_h03; dock_puntos_h03 = nil
                for _, p in ipairs(pts) do
                    local q = componer(real, {p[1], p[2], 0})
                    sim.addDrawingObjectItem(puntos_lidar, {q[1], q[2], 0.093})
                end
                local cara = ajustar_cara(pts)
                if not cara then
                    msg('ERROR: docking sin estacion visible ' .. o[4]); nav_motivo = 'docking_sin_referencia'; fase = 'bloqueado'
                elseif not referencia_lateral_valida(cara, e) then
                    msg(string.format('ERROR: referencia lateral insuficiente: ancho %.1f mm; esperado %.1f..%.1f mm',
                        cara.ancho*1000, (e.ancho-DOCK_ANCHO_DEFICIT_MAX)*1000, (e.ancho+DOCK_ANCHO_EXCESO_MAX)*1000))
                    nav_motivo = 'docking_referencia_lateral_insuficiente'; fase = 'bloqueado'
                else
                    local g, pos_map = evaluar_docking(cara, e)
                    local dpos = math.sqrt(g[1] ^ 2 + g[2] ^ 2)
                    if dpos < DOCK_TOL_POS and math.abs(g[3]) < DOCK_TOL_ANG then
                        if REANCLAR_ODOMETRIA then odo = {pos_map[1], pos_map[2], pos_map[3]} end
                        local a, l, gg = error_frente(e)
                        resumen[k].despues = {a, l, gg}; resumen[k].iter = iter
                        msg(string.format('Docking %s listo en %d correcciones: error adelante %.1f mm, lateral %.1f mm, angulo %.2f deg',
                            o[4], iter, a * 1000, l * 1000, gg))
                        fase = 'llegado'
                    elseif iter >= DOCK_MAX_ITER then
                        msg('ERROR: docking sin convergencia'); nav_motivo = 'docking_sin_convergencia'; fase = 'bloqueado'
                    else
                        -- maniobra: punto previo (8 cm mas atras sobre la normal) y luego avance recto
                        iter = iter + 1
                        local gpre = {g[1] - 0.08 * math.cos(g[3]), g[2] - 0.08 * math.sin(g[3]), g[3]}
                        local lateral = math.abs(-math.sin(g[3]) * g[1] + math.cos(g[3]) * g[2])
                        cola = {}
                        if lateral > DOCK_TOL_POS then
                            cola[#cola + 1] = componer(odo, gpre)
                            cola[#cola + 1] = componer(odo, g)
                        else
                            -- correccion chica: solo avanza/retrocede en linea recta (sin girar hacia un punto
                            -- a pocos mm, que haria girar el carro en el sitio junto a la gradilla)
                            cola[#cola + 1] = componer(odo, {g[1], 0, g[3]})
                        end
                        fase = 'dock_mover'; sub = nil
                    end
                end
            end
        elseif fase == 'dock_mover' then
            sub = sub or {obj = table.remove(cola, 1), est = 'girar', vmax = V_DOCK, wmax = W_DOCK, rev = true}
            v_d, w_d, sub.est = ir_a(odo, sub.obj, sub.est, sub.vmax, sub.wmax, sub.rev)
            if sub.est == 'listo' then
                sub = nil
                if #cola == 0 then fase = 'dock_medir'; t_espera = t end
            end
        end
    end
    return v_d, w_d
end

function sysCall_actuation()
    local dt, t = sim.getSimulationTimeStep(), sim.getSimulationTime()
    local v_d, w_d = 0, 0
    -- El navegador calcula una propuesta; solo el mux autoriza la velocidad aplicada.
    local ahora = leer_reloj_seguro()
    if not ahora then return end
    nav_v, nav_w = 0, 0
    if nav_activa then
        if modo_ros ~= 'AUTO' or ahora - modo_recibido > 0.6 then
            nav_activa = false; nav_motivo = 'modo_ausente'; fase = 'bloqueado'
        else
            nav_v, nav_w = calcular_navegacion(t)
            if fase == 'bloqueado' then
                nav_activa = false
                if nav_motivo == 'ninguna' then nav_motivo = 'navegacion_o_docking_fallido' end
                nav_v, nav_w = 0, 0
            elseif fase == 'llegado' then nav_activa = false; ultima_llegada = nav_destino; nav_motivo = 'odometria_llegada'; nav_v, nav_w = 0, 0 end
        end
    end
    local armado
    v_d, w_d, armado = guardia:salida(ahora)
    revisar_guardia_navegacion(armado)
    if not armado then
        v, w = 0, 0; apertura_objetivo = ap_garra
        for i = 1, 4 do objetivos_ros[i] = q_brazo[i] end
    end
    local ocupada = secuencia_ros or math.abs(apertura_objetivo - ap_garra) > 0.01
    for i = 1, 4 do if math.abs(objetivos_ros[i] - q_brazo[i]) > 0.001 then ocupada = true end end
    if ocupada then v_d, w_d = 0, 0 end
    local anteriores = {q_brazo[1],q_brazo[2],q_brazo[3],q_brazo[4]}
    if secuencia_ros then
        if not armado then
            secuencia_ros = false; acciones = {}; accion = nil
            take_phase, take_reason, tube_phase, tube_reason = 'error','perdida_autorizacion','error','perdida_autorizacion'
        else
            local resultado = paso_brazo(t)
            if resultado == nil then
                secuencia_ros = false; acciones = {}; accion = nil
                take_phase, take_reason, tube_phase, tube_reason = 'error','ik_cartesiana','error','ik_cartesiana'
            elseif resultado then
                secuencia_ros = false
                if secuencia_tipo == 'toma' then take_phase = 'listo'
                elseif secuencia_tipo == 'elevar' or secuencia_tipo == 'retirar' then tube_phase = 'viaje'
                elseif secuencia_tipo == 'bajar' then tube_phase = 'toma' end
            end
        end
        for i = 1, 4 do objetivos_ros[i] = q_brazo[i] end
    else
        for i = 1, 4 do q_brazo[i] = rampa(q_brazo[i], objetivos_ros[i], 0.35 * dt) end
    end
    velocidades_ros = {}
    for i = 1, 4 do velocidades_ros[i] = (q_brazo[i] - anteriores[i]) / dt end
    poner_brazo(q_brazo)
    ap_garra = rampa(ap_garra, apertura_objetivo, 30 * dt)
    poner_garra(ap_garra)
    if pendiente_agarre and math.abs(ap_garra - AP_TUBO) <= 0.01 then
        pendiente_agarre = false; accion = {tipo = 'sujetar', est = 'A'}
        if paso_brazo(t) == nil then
            object_state = 'fallo'; grip_reason = 'agarre_fuera_tolerancia'
        else object_state = 'sujeto'; grip_reason = 'ninguna' end
    end
    publicar_ros(t)

    v = rampa(v, v_d, ACEL_V * dt); w = rampa(w, w_d, ACEL_W * dt)
    local vL, vR = v - w * CHI_ODOM * B_VIA / 2, v + w * CHI_ODOM * B_VIA / 2
    local v_r, w_r = (vR + vL) / 2, (vR - vL) / (CHI_REAL * B_VIA)
    local w_o = (vR - vL) / (CHI_ODOM * B_VIA)
    local xa, ya, xo, yo = real[1], real[2], odo[1], odo[2]
    real[1] = real[1] + v_r * math.cos(real[3] + w_r * dt / 2) * dt
    real[2] = real[2] + v_r * math.sin(real[3] + w_r * dt / 2) * dt
    real[3] = real[3] + w_r * dt
    odo[1] = odo[1] + v_r * math.cos(odo[3] + w_o * dt / 2) * dt
    odo[2] = odo[2] + v_r * math.sin(odo[3] + w_o * dt / 2) * dt
    odo[3] = odo[3] + w_o * dt

    sim.setObjectPosition(robot, -1, {real[1], real[2], 0})
    sim.setObjectOrientation(robot, -1, {0, 0, real[3]})
    fiI = fiI + vL / R_RUEDA * dt; fiD = fiD + vR / R_RUEDA * dt
    sim.setObjectOrientation(ejes['rueda_del_izq'], robot, {0, fiI, 0})
    sim.setObjectOrientation(ejes['rueda_tras_izq'], robot, {0, fiI, 0})
    sim.setObjectOrientation(ejes['rueda_del_der'], robot, {0, fiD, 0})
    sim.setObjectOrientation(ejes['rueda_tras_der'], robot, {0, fiD, 0})

    if t - paso4_ultimo >= 0.099 then
        paso4_ultimo = t
        for _, estacion in ipairs(paso4_gradillas) do
            for _, pieza in ipairs(paso4_piezas) do
                local hit = sim.checkCollision(pieza[2], estacion[2])
                paso4_log:write(string.format('%.3f,%d,%s,%s,%s,%d\n', t,k,fase,estacion[1],pieza[1],hit))
            end
        end
        paso4_log:flush()
    end

    if con_tubo then mover_tubo() end
    if math.abs(v_r) > 1e-5 or math.abs(w_r) > 1e-5 then
        sim.addDrawingObjectItem(rastro, {xa, ya, 0.004, real[1], real[2], 0.004})
        sim.addDrawingObjectItem(rastro_odo, {xo, yo, 0.005, odo[1], odo[2], 0.005})
    end
    if csv then csv:write(string.format('%.3f,%.5f,%.5f,%.3f,%.5f,%.5f,%.3f,%.4f,%.4f,%d,%s',
        t, real[1], real[2], math.deg(real[3]), odo[1], odo[2], math.deg(odo[3]), v_r, w_r, k, fase)
        .. string.format(',%.3f,%.3f,%.3f,%.3f,%.2f,%d\n', math.deg(q_brazo[1]), math.deg(q_brazo[2]), math.deg(q_brazo[3]),
            math.deg(q_brazo[4]), ap_garra, con_tubo and 1 or 0)) end
end

function sysCall_cleanup()
    if ros then
        for _, sub in ipairs(subs_ros or {}) do ros.shutdownSubscription(sub) end
        for _, pub in pairs(pubs_ros or {}) do ros.shutdownPublisher(pub) end
    end
    if csv then csv:close() end
end
