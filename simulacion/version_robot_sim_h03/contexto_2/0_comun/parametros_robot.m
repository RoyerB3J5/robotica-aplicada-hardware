function P = parametros_robot()
% PARAMETROS_ROBOT  Parametros ASUMIDOS del PROTOTIPO PEQUENO (unidades SI).
%   Todo valor marcado "ASUMIDO" se ajustara luego con el analisis/diseno.
%   Restricciones dadas: altura del carro <= 0.15 m ; brazo estirado hacia
%   arriba = 0.25 m (medido desde la base del brazo sobre el carro).
%
%   Sistemas de referencia:
%     Carro : origen en el centro del chasis proyectado al piso; x adelante,
%             y izquierda, z arriba.
%     Brazo : origen en la base del brazo (sobre el techo del carro), ejes
%             alineados con los del carro.

P.g = 9.81;

%% ======================= CARRO 4WD (skid-steering) =======================
C.L      = 0.20;    % largo del chasis [m]                       ASUMIDO
C.W      = 0.14;    % ancho del chasis [m]                       ASUMIDO
C.H      = 0.12;    % altura del carro (techo) [m]               ASUMIDO
C.H_max  = 0.15;    % altura maxima permitida [m]                (REQUISITO)
C.r      = 0.03;    % radio de rueda [m]                         ASUMIDO
C.ww     = 0.025;   % ancho de rueda [m]                         ASUMIDO
C.B      = 0.165;   % separacion lateral entre ruedas [m]        ASUMIDO
C.Lb     = 0.14;    % distancia entre ejes (wheelbase) [m]       ASUMIDO
C.m      = 1.00;    % masa del carro SIN brazo [kg]              ASUMIDO
C.Iz     = C.m*(C.L^2 + C.W^2)/12;   % inercia en z (placa rectangular)
C.zcm    = 0.05;    % altura del centro de masa del carro [m]    ASUMIDO
C.chi    = 1.3;     % coef. ICR (>=1; 1 = diferencial ideal)     ASUMIDO (medir)
C.mu_rod = 0.02;    % coef. resistencia a rodadura               ASUMIDO
C.mu_lat = 0.50;    % coef. friccion lateral rueda-piso          ASUMIDO
C.m_rueda= 0.04;    % masa de cada rueda [kg]                    ASUMIDO
C.N      = 30;      % reduccion del motorreductor                ASUMIDO
C.Jm     = 5e-8;    % inercia del rotor [kg m^2]                 ASUMIDO
% inercia equivalente (rueda + rotor reflejado) por rueda
C.Jw     = 0.5*C.m_rueda*C.r^2 + C.N^2*C.Jm;
% limites operativos
C.w_max     = 12;    % velocidad max. de rueda [rad/s]           ASUMIDO
C.tau_max   = 0.10;  % par max. disponible por rueda [N m]       ASUMIDO
C.v_max     = 0.30;  % velocidad lineal max. [m/s]               ASUMIDO
C.a_max     = 0.50;  % aceleracion lineal max. [m/s^2]           ASUMIDO
C.om_max    = 2.00;  % velocidad angular max. [rad/s]            ASUMIDO
C.alpha_max = 4.00;  % aceleracion angular max. [rad/s^2]        ASUMIDO

%% ======================= BRAZO 4 GDL (RRRR) ==============================
% Configuracion: giro de cintura (q1) + 3 articulaciones de cabeceo (q2,q3,q4)
% Geometria y masas tomadas del CAD "Brazo_4GDL_acople_directo" (acople directo
% servo->eslabon estilo E14, servos de 1.8 N m, potenciometro coaxial en J2..J4
% leido por el "brazo del potenciometro", garra con MG90S). Ver
% Propuesta_brazo/CAD FIles/Brazo_4GDL/00_parametros/parametros.csv
A.g    = P.g;
A.d1   = 0.1026;    % eje del hombro sobre la cara inferior de la placa base [m]  (CAD)
A.L2   = 0.110;     % eslabon 2 (eje hombro - eje codo) [m]                        (CAD)
A.L3   = 0.100;     % eslabon 3 (eje codo - eje muneca) [m]                        (CAD)
A.L4   = 0.125;     % eslabon 4 (eje muneca - centro de las almohadillas de la garra)
                    %   = 60 mm a la cara de montaje + 65 mm de garra            (CAD)
% Alcance vertical con todo estirado hacia arriba = d1+L2+L3+L4 = 0.4356 m.
% El requisito inicial era 0.25 m; con servos de 20x40 mm y el acople directo
% no se cumple (ver brazo_1_geometria_cinematica: se informa, no se detiene).
A.alcance_vertical_req = 0.25;                              % (REQUISITO original)
% Limites MECANICOS verificados en el CAD (interferencias). Ademas hay que respetar
% la carrera del servo: con servo de 180 deg y cero al centro quedan +-90 deg.
A.qmin = deg2rad([-135;   0; -135; -135]);                  % CAD (q1: carrera servo)
A.qmax = deg2rad([ 135; 180;  135;  135]);                  % CAD
% Convencion: q2 = angulo del eslabon 2 sobre la horizontal;
%             q3, q4 = angulos relativos. phi = q2+q3+q4 = cabeceo de la pinza
A.q_home = deg2rad([0; 110; -135; 25]);   % pose RECOGIDA para viajar
% masas (CAD: PLA al 55 % efectivo + servo 60 g + potenciometro 9.4 g (Potencimetro_1.f3d) y tapa 10 g en J2..J4 + MG90S 13.4 g)
A.m      = [0.140; 0.134; 0.131; 0.066];  % torreta, e2, e3, e4+garra [kg]     (CAD)
% posicion del centro de masa a lo largo de cada eslabon, como fraccion de su
% longitud medida desde la articulacion proximal (0.5 = varilla uniforme).
% Los servos van en el extremo distal de e2 y e3, por eso f ~ 0.77.
A.f_cm   = [0.5; 0.792; 0.790; 0.491];    % (CAD; el 1ro no se usa)
A.r_link = [0.050; 0.020; 0.020; 0.020];  % radios equivalentes [m]         ASUMIDO
A.m_carga= 0.02;                          % tubo de prueba [kg]             ASUMIDO
A.b      = [0.002; 0.002; 0.002; 0.002];  % friccion viscosa [N m s/rad]    ASUMIDO
A.tau_max= [1.8; 1.8; 1.8; 1.8];          % servo 1.8 N m en cada junta     (servo)
A.qd_max = [3; 3; 3; 3];                  % vel. max. articular [rad/s]     ASUMIDO

%% ======================= MONTAJE DEL BRAZO EN EL CARRO ===================
M.x = 0.03;  M.y = 0;  M.z = C.H;   % base del brazo respecto al carro [m]

%% ======================= ENTORNO DE PRUEBA (tubo de ensayo) ==============
E.tubo_d      = 0.016;   % diametro [m]
E.tubo_h      = 0.075;   % altura [m]
E.z_agarre    = 0.04;    % altura de agarre sobre la superficie [m]
E.mesaA_top   = 0.10;    % superficie de la estacion A (toma) [m]
E.mesaB_top   = 0.13;    % superficie de la estacion B (entrega) [m]
E.d_stand     = 0.12;    % distancia base-brazo -> objeto al parar [m]
E.phi_agarre  = deg2rad(-90);  % pinza apuntando hacia abajo
E.h_pre       = 0.04;    % altura de aproximacion sobre el objeto [m]

P.C = C;  P.A = A;  P.M = M;  P.E = E;
end
