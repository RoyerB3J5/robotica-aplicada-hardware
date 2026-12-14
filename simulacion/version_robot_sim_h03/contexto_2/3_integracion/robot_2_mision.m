%% ROBOT_2_MISION
%  Etapa 3.2 - Mision completa Pick and Place con carro + brazo:
%  1) carro viaja a la estacion A   2) brazo toma el tubo
%  3) carro viaja a la estacion B   4) brazo entrega el tubo
%  Se verifican cinematica global, limites y pares (ruedas y articulaciones).
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end;
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
if ~exist('ANIMAR','var'), ANIMAR = false; end
P = parametros_robot(); C = P.C; A = P.A; M = P.M; E = P.E; dt = 0.02;

%% 1. ESCENARIO (marco del mundo) --------------------------------------
P_A = [0.60; 0.00; E.mesaA_top + E.z_agarre];   % tubo a recoger
P_B = [0.30; 0.60; E.mesaB_top + E.z_agarre];   % punto de entrega
qb0 = [0; 0; 0];
qbA = robot_pose_base(P_A, 0,    P);            % la base mira hacia +x
qbB = robot_pose_base(P_B, pi/2, P);            % la base mira hacia +y
pA_arm = robot_obj_en_brazo(qbA, P_A, P);
pB_arm = robot_obj_en_brazo(qbB, P_B, P);
fprintf('=== ESCENARIO ===\n');
fprintf('Estacion A: tubo en [%.2f %.2f %.2f] -> base en x=%.3f y=%.3f th=%.0f deg\n', P_A, qbA(1), qbA(2), rad2deg(qbA(3)));
fprintf('Estacion B: entrega en [%.2f %.2f %.2f] -> base en x=%.3f y=%.3f th=%.0f deg\n', P_B, qbB(1), qbB(2), rad2deg(qbB(3)));

%% 2. PLANIFICACION DE CADA FASE ---------------------------------------
tr1 = carro_planificar([qb0'; qbA'], C, dt);               % fase 1
S1  = brazo_secuencia(A, pA_arm, E.phi_agarre, 'tomar',  dt, E.h_pre);   % fase 2
tr2 = carro_planificar([qbA'; qbB'], C, dt);               % fase 3
S2  = brazo_secuencia(A, pB_arm, E.phi_agarre, 'soltar', dt, E.h_pre);   % fase 4

%% 3. ENSAMBLE DE LA LINEA DE TIEMPO ------------------------------------
n1 = numel(tr1.t); m1 = size(S1.q,2); n2 = numel(tr2.t); m2 = size(S2.q,2);
N = n1 + m1 + n2 + m2;
t = (0:N-1)'*dt;
QB = zeros(3,N); VEL = zeros(4,N); QA = zeros(4,N); QD = zeros(4,N); QDD = zeros(4,N);
CARGA = zeros(1,N); FASE = zeros(1,N);
q_home = A.q_home(:);
i = 0;
% fase 1: carro viaja, brazo recogido, sin tubo
r = i+(1:n1); QB(:,r) = [tr1.x tr1.y tr1.th]'; VEL(:,r) = [tr1.v tr1.om tr1.dv tr1.dom]';
QA(:,r) = repmat(q_home,1,n1); CARGA(r) = 0; FASE(r) = 1; i = i + n1;
% fase 2: carro quieto en A, brazo toma
r = i+(1:m1); QB(:,r) = repmat(qbA,1,m1); QA(:,r) = S1.q; QD(:,r) = S1.qd; QDD(:,r) = S1.qdd;
CARGA(r) = S1.carga; FASE(r) = 2; i = i + m1;
% fase 3: carro viaja con el tubo
r = i+(1:n2); QB(:,r) = [tr2.x tr2.y tr2.th]'; VEL(:,r) = [tr2.v tr2.om tr2.dv tr2.dom]';
QA(:,r) = repmat(q_home,1,n2); CARGA(r) = 1; FASE(r) = 3; i = i + n2;
% fase 4: carro quieto en B, brazo entrega
r = i+(1:m2); QB(:,r) = repmat(qbB,1,m2); QA(:,r) = S2.q; QD(:,r) = S2.qd; QDD(:,r) = S2.qdd;
CARGA(r) = S2.carga; FASE(r) = 4;
nombres = {'1 carro -> A','2 brazo TOMA','3 carro -> B (con tubo)','4 brazo ENTREGA'};
fprintf('\n=== LINEA DE TIEMPO ===\n');
for f = 1:4, fprintf('Fase %-26s %.2f s\n', nombres{f}, sum(FASE == f)*dt); end
fprintf('Tiempo total de la mision = %.2f s\n', t(end));

%% 4. VERIFICACION DE LA CINEMATICA GLOBAL ------------------------------
idx2 = find(FASE == 2); k_tomar  = idx2(find(S1.etapa == 3, 1));
idx4 = find(FASE == 4); k_soltar = idx4(find(S2.etapa == 3, 1));
pw1 = robot_cin_directa(QB(:,k_tomar),  QA(:,k_tomar),  P);
pw2 = robot_cin_directa(QB(:,k_soltar), QA(:,k_soltar), P);
fprintf('\n=== VERIFICACION CINEMATICA GLOBAL ===\n');
fprintf('Punta en el instante de TOMA   : error respecto al tubo = %.2e m\n', norm(pw1 - P_A));
fprintf('Punta en el instante de ENTREGA: error respecto al destino = %.2e m\n', norm(pw2 - P_B));
assert(norm(pw1 - P_A) < 1e-9 && norm(pw2 - P_B) < 1e-9);

%% 5. CARGAS DINAMICAS --------------------------------------------------
tauW = zeros(2,N); tauA = zeros(4,N);
for k = 1:N
    if FASE(k) == 1 || FASE(k) == 3
        Ck = carro_con_brazo(C, A, M, QA(:,k), CARGA(k) == 1);
        [tl, trr] = carro_dinamica_inversa(VEL(1,k), VEL(2,k), VEL(3,k), VEL(4,k), Ck);
        tauW(:,k) = [tl; trr];
    else
        tauA(:,k) = brazo_dinamica_inversa(QA(:,k), QD(:,k), QDD(:,k), A, CARGA(k) == 1);
    end
end
fprintf('\n=== LIMITES Y PARES DE LA MISION ===\n');
fprintf('Par maximo en ruedas   : %.4f N m (disponible %.2f) -> %s\n', max(abs(tauW(:))), C.tau_max, ifelse_txt(max(abs(tauW(:))) <= C.tau_max));
fprintf('Par maximo articular   : %.4f %.4f %.4f %.4f N m -> %s\n', max(abs(tauA), [], 2), ...
    ifelse_txt(all(max(abs(tauA), [], 2) <= A.tau_max)));
fprintf('Velocidad art. maxima  : %.2f %.2f %.2f %.2f rad/s -> %s\n', max(abs(QD), [], 2), ...
    ifelse_txt(all(max(abs(QD), [], 2) <= A.qd_max)));
[wL, wR] = carro_cin_inversa(VEL(1,:), VEL(2,:), C);
fprintf('Velocidad de rueda max.: %.2f rad/s (limite %.1f) -> %s\n', max(abs([wL wR])), C.w_max, ifelse_txt(max(abs([wL wR])) <= C.w_max));
est_min = inf;
for k = 1:20:N
    Sk = robot_estabilidad(QA(:,k), P, CARGA(k) == 1); est_min = min(est_min, min(Sk.margen_long, Sk.margen_lat));
end
fprintf('Margen minimo al vuelco a lo largo de la mision: %.0f mm\n', 1e3*est_min);

%% 6. GRAFICAS ----------------------------------------------------------
figure('Name','Mision Pick and Place','Position',[50 50 1250 850]);
subplot(2,3,1); plot(QB(1,:), QB(2,:), 'b', 'LineWidth', 1.3); hold on;
carro_dibujar(qb0, C, [0.4 0.4 0.4]); carro_dibujar(qbA, C, [0 0.6 0]); carro_dibujar(qbB, C, [0.8 0 0]);
plot(P_A(1), P_A(2), 'gs', 'MarkerFaceColor', 'g'); plot(P_B(1), P_B(2), 'rs', 'MarkerFaceColor', 'r');
title('Vista superior: inicio (gris), A (verde), B (rojo)'); xlabel('x [m]'); ylabel('y [m]'); axis equal; grid on;
subplot(2,3,2); plot(t, rad2deg(QA)); grid on; legend('q1','q2','q3','q4'); xlabel('t [s]'); ylabel('[deg]'); title('Articulaciones del brazo');
yl = ylim; hold on; for f = 1:4, tf0 = t(find(FASE == f, 1)); plot([tf0 tf0], yl, 'k:'); end
subplot(2,3,3); plot(t, tauW(1,:), t, tauW(2,:), '--'); grid on; hold on;
plot([0 t(end)], [C.tau_max C.tau_max], 'r:'); plot([0 t(end)], -[C.tau_max C.tau_max], 'r:');
legend('\tau_L','\tau_R'); xlabel('t [s]'); ylabel('N m'); title('Pares de las ruedas');
subplot(2,3,4); plot(t, tauA); grid on; legend('\tau_1','\tau_2','\tau_3','\tau_4'); xlabel('t [s]'); ylabel('N m'); title('Pares articulares');
subplot(2,3,5); plot(t, VEL(1,:), t, VEL(2,:)); grid on; legend('v [m/s]','\omega [rad/s]'); xlabel('t [s]'); title('Velocidades del carro');
subplot(2,3,6); hold on; ks = [1, k_tomar, idx2(end) + round(1.5/dt), k_soltar];
cols = {[0.5 0.5 0.5],[0 0.6 0],[0.2 0.2 0.8],[0.8 0 0]};
for j = 1:numel(ks)
    k = min(ks(j), N);
    robot_dibujar(QB(:,k), QA(:,k), P);
end
plot3(P_A(1), P_A(2), P_A(3), 'gs', 'MarkerFaceColor', 'g'); plot3(P_B(1), P_B(2), P_B(3), 'rs', 'MarkerFaceColor', 'r');
view(40, 30); title('Instantes clave: inicio, toma, traslado, entrega');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'robot_2.png'), '-dpng', '-r70'); end

%% 7. ANIMACION OPCIONAL (poner ANIMAR = true antes de ejecutar) ---------
if ANIMAR
    figure('Name','Animacion'); 
    for k = 1:5:N
        clf; robot_dibujar(QB(:,k), QA(:,k), P); hold on;
        plot3(P_A(1), P_A(2), P_A(3), 'gs', 'MarkerFaceColor', 'g'); plot3(P_B(1), P_B(2), P_B(3), 'rs', 'MarkerFaceColor', 'r');
        axis([-0.1 0.8 -0.2 0.8 0 0.6]); view(40, 30); title(sprintf('t = %.1f s - fase %d', t(k), FASE(k))); drawnow;
    end
end
fprintf('\n[OK] robot_2_mision terminado.\n');
