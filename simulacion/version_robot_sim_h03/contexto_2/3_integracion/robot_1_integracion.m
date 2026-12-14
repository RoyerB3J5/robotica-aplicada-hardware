%% ROBOT_1_INTEGRACION
%  Etapa 3.1 - Carro + brazo juntos: geometria global, cinematica del conjunto,
%  tolerancia al error de posicionamiento de la base, estabilidad y carga
%  dinamica sobre las ruedas.
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end; rng(3);
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); C = P.C; A = P.A; M = P.M; E = P.E;

%% 1. GEOMETRIA GLOBAL --------------------------------------------------
fprintf('=== GEOMETRIA GLOBAL ===\n');
fprintf('Carro: %.0f mm ; brazo estirado hacia arriba: %.0f mm -> altura total maxima = %.0f mm\n', ...
    1e3*C.H, 1e3*(A.d1+A.L2+A.L3+A.L4), 1e3*(C.H + A.d1+A.L2+A.L3+A.L4));
assert(C.H <= C.H_max);
Pt = brazo_puntos(A.q_home(:), A);
fprintf('Pose recogida (transporte): punto mas alto del brazo = %.0f mm sobre el techo (altura total %.0f mm)\n', 1e3*max(Pt(3,:)), 1e3*(C.H + max(Pt(3,:))));
fprintf('Radio horizontal maximo del brazo recogido: %.0f mm (el carro mide %.0f mm de largo)\n', 1e3*max(hypot(Pt(1,:),Pt(2,:))), 1e3*C.L);

%% 2. CINEMATICA DEL CONJUNTO -------------------------------------------
P_A = [0.60; 0; E.mesaA_top + E.z_agarre];            % tubo en estacion A (mundo)
qbA = robot_pose_base(P_A, 0, P);
pA_arm = robot_obj_en_brazo(qbA, P_A, P);
[qA, okA] = brazo_cin_inversa(pA_arm, E.phi_agarre, A, +1);
[p_chk, ~] = robot_cin_directa(qbA, qA, P);
fprintf('\n=== CINEMATICA DEL CONJUNTO (estacion A) ===\n');
fprintf('Objeto (mundo)        : [%.3f %.3f %.3f] m\n', P_A);
fprintf('Pose de la base       : x=%.3f m, y=%.3f m, th=%.0f deg\n', qbA(1), qbA(2), rad2deg(qbA(3)));
fprintf('Objeto en marco brazo : [%.3f %.3f %.3f] m  -> q = [%.1f %.1f %.1f %.1f] deg (ok=%d)\n', pA_arm, rad2deg(qA), okA);
fprintf('Verificacion FK global (debe dar el objeto): error = %.2e m\n', norm(p_chk - P_A));
assert(okA && norm(p_chk - P_A) < 1e-12);

%% 3. TOLERANCIA AL ERROR DE POSICIONAMIENTO DE LA BASE -------------------
%  Se desplaza la base respecto de la pose nominal (ex, ey, eth) y se verifica
%  si el brazo sigue alcanzando el punto de agarre Y el de aproximacion.
%  Caso 1: pinza vertical (phi fija).  Caso 2: cabeceo libre (se prueba un barrido).
ex = -0.08:0.004:0.08; ey = ex; eths = deg2rad([0 10 -10]);
phis_libres = deg2rad(-90:10:-30);
Mfac = cell(2, numel(eths)); Rtol = zeros(2, numel(eths));
for c = 1:numel(eths)
    for modo = 1:2
        Mk = false(numel(ey), numel(ex));
        for i = 1:numel(ey)
            for j = 1:numel(ex)
                qb = qbA + [ex(j); ey(i); eths(c)];
                po = robot_obj_en_brazo(qb, P_A, P);
                pp = po + [0; 0; E.h_pre];
                if modo == 1, lista = E.phi_agarre; else, lista = phis_libres; end
                for ph = lista
                    [~, o1] = brazo_cin_inversa(po, ph, A, +1);
                    [~, o2] = brazo_cin_inversa(pp, ph, A, +1);
                    if o1 && o2, Mk(i,j) = true; break; end
                end
            end
        end
        Mfac{modo,c} = Mk;
        [EX, EY] = meshgrid(ex, ey);
        d = hypot(EX(~Mk), EY(~Mk));
        if isempty(d), Rtol(modo,c) = inf; else, Rtol(modo,c) = min(d); end
    end
end
fprintf('\n=== TOLERANCIA AL ERROR DE LA BASE (radio de error tolerable en x-y) ===\n');
fprintf('%-28s %14s %14s %14s\n', 'Caso', 'eth = 0', 'eth = +10 deg', 'eth = -10 deg');
fprintf('%-28s %11.0f mm %11.0f mm %11.0f mm\n', 'Pinza vertical (phi=-90)', 1e3*Rtol(1,:));
fprintf('%-28s %11.0f mm %11.0f mm %11.0f mm\n', 'Cabeceo libre (-90..-30)', 1e3*Rtol(2,:));
fprintf('(radio = distancia minima de la pose nominal a un error NO tolerable)\n');
fprintf('=> la base debe llegar con error de posicion MENOR que ~%.0f mm (caso vertical,\n   peor rumbo) para que el brazo siempre alcance el tubo.\n', 1e3*min(Rtol(1,:)));

%% 4. ESTABILIDAD AL VUELCO ---------------------------------------------
fprintf('\n=== ESTABILIDAD AL VUELCO (con tubo) ===\n');
S0 = robot_estabilidad(A.q_home(:), P, true);
fprintf('Pose recogida      : CM=[%.3f %.3f %.3f] m, margen long=%.0f mm, lat=%.0f mm, a_vuelco=%.1f / %.1f m/s^2\n', ...
    S0.com, 1e3*S0.margen_long, 1e3*S0.margen_lat, S0.a_vuelco_long, S0.a_vuelco_lat);
Sh = robot_estabilidad(zeros(4,1), P, true);
fprintf('Brazo horizontal   : CM=[%.3f %.3f %.3f] m, margen long=%.0f mm, lat=%.0f mm, a_vuelco=%.1f / %.1f m/s^2\n', ...
    Sh.com, 1e3*Sh.margen_long, 1e3*Sh.margen_lat, Sh.a_vuelco_long, Sh.a_vuelco_lat);
Sl = robot_estabilidad([pi/2; 0; 0; 0], P, true);
fprintf('Horizontal lateral : CM=[%.3f %.3f %.3f] m, margen long=%.0f mm, lat=%.0f mm, a_vuelco=%.1f / %.1f m/s^2\n', ...
    Sl.com, 1e3*Sl.margen_long, 1e3*Sl.margen_lat, Sl.a_vuelco_long, Sl.a_vuelco_lat);
peor = inf; for k = 1:3000
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1);
    Sk = robot_estabilidad(q, P, true); peor = min(peor, min(Sk.margen_long, Sk.margen_lat));
end
fprintf('Peor margen en 3000 configuraciones aleatorias: %.0f mm (%s)\n', 1e3*peor, ifelse_txt(peor > 0));
fprintf('Aceleracion maxima de la base (a_max)=%.2f m/s^2 << a_vuelco minima de las poses\n', C.a_max);

%% 5. CARGA DINAMICA SOBRE LAS RUEDAS CON EL BRAZO ----------------------
fprintf('\n=== PARES DE RUEDA CON EL BRAZO MONTADO (disponible %.2f N m) ===\n', C.tau_max);
casos = {'solo carro', C, 'recogido, sin tubo', carro_con_brazo(C, A, M, A.q_home(:), false), ...
         'recogido, con tubo', carro_con_brazo(C, A, M, A.q_home(:), true), ...
         'horizontal, con tubo', carro_con_brazo(C, A, M, zeros(4,1), true)};
fprintf('%-24s %8s %10s %12s %12s\n', 'Caso', 'm [kg]', 'Iz [kgm2]', 'tau acel.', 'tau giro');
for i = 1:2:numel(casos)
    Ci = casos{i+1};
    [t1, t2] = carro_dinamica_inversa(0.15, 0, Ci.a_max, 0, Ci);
    [t3, t4] = carro_dinamica_inversa(0, 0.5, 0, Ci.alpha_max, Ci);
    fprintf('%-24s %8.3f %10.5f %9.4f Nm %9.4f Nm\n', casos{i}, Ci.m, Ci.Iz, max(abs([t1 t2])), max(abs([t3 t4])));
end

%% 6. GRAFICAS ----------------------------------------------------------
figure('Name','Integracion carro + brazo','Position',[50 50 1200 800]);
subplot(2,2,1); robot_dibujar([0;0;0], A.q_home(:), P); hold on;
robot_dibujar([0.45;-0.30;0], zeros(4,1), P);
view(35, 25); title('Pose recogida (origen) y brazo estirado horizontal');
subplot(2,2,2); robot_dibujar(qbA, qA, P); hold on;
plot3(P_A(1), P_A(2), P_A(3), 'rs', 'MarkerFaceColor', 'r'); view(35, 25);
title('Posicion de agarre en la estacion A');
subplot(2,2,3); imagesc(ex*1e3, ey*1e3, double(Mfac{1,1}) + double(Mfac{2,1})); set(gca,'YDir','normal'); axis equal tight; hold on;
plot(0, 0, 'r*'); xlabel('error x de la base [mm]'); ylabel('error y de la base [mm]');
title('Alcanzable: 2=cabeceo libre y vertical, 1=solo libre, 0=no');
subplot(2,2,4); qq = linspace(0, pi, 61); mg1 = zeros(size(qq)); mg2 = mg1;
for k = 1:numel(qq)
    s1 = robot_estabilidad([0; qq(k); 0; 0], P, true); s2 = robot_estabilidad([pi/2; qq(k); 0; 0], P, true);
    mg1(k) = s1.margen_long; mg2(k) = s2.margen_lat;
end
plot(rad2deg(qq), 1e3*mg1, rad2deg(qq), 1e3*mg2, '--'); grid on; hold on; plot([0 180], [0 0], 'r:');
xlabel('q2 [deg] (brazo estirado)'); ylabel('margen al vuelco [mm]'); legend('adelante','lateral');
title('Margen de estabilidad con el brazo estirado');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'robot_1.png'), '-dpng', '-r70'); end
fprintf('\n[OK] robot_1_integracion terminado.\n');
