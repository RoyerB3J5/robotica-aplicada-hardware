%% CARRO_3_TRAYECTORIA
%  Etapa 1.3 - Planificacion de trayectoria del carro, pares requeridos y
%  efecto del desajuste modelo-realidad (motivo de la validacion externa).
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end;
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); C = P.C;
dt = 0.005;

%% 1. PLANIFICACION -----------------------------------------------------
% Rectangulo de 0.40 x 0.30 m con regreso al punto inicial
wp = [0 0 0;  0.40 0 NaN;  0.40 0.30 NaN;  0 0.30 NaN;  0 0 0];
tr = carro_planificar(wp, C, dt);
fprintf('=== PLANIFICACION ===\n');
for i = 2:numel(tr.nombres)
    idx = tr.seg == i;
    fprintf('Etapa %2d: %-18s  duracion %.2f s\n', i, tr.nombres{i}, sum(idx)*dt);
end
fprintf('Tiempo total = %.2f s ; longitud recorrida = %.2f m\n', tr.t(end), 2*(0.4+0.3));

%% 2. CINEMATICA INVERSA -> velocidades de rueda --------------------------
[wL, wR] = carro_cin_inversa(tr.v, tr.om, C);
fprintf('\nVelocidad de rueda maxima = %.2f rad/s (limite %.1f)\n', max(abs([wL; wR])), C.w_max);
assert(max(abs([wL; wR])) <= C.w_max + 1e-9, 'Se supera la velocidad de rueda');

%% 3. DINAMICA INVERSA -> pares ----------------------------------------
[tauL, tauR] = carro_dinamica_inversa(tr.v, tr.om, tr.dv, tr.dom, C);
if max(abs([tauL; tauR])) <= C.tau_max, estado = 'CUMPLE'; else, estado = 'NO CUMPLE'; end
fprintf('Par maximo = %.4f N m (disponible %.3f) -> %s\n', max(abs([tauL; tauR])), C.tau_max, estado);

%% 4. DESAJUSTE MODELO-REALIDAD ------------------------------------------
% (i) Comandos de VELOCIDAD de rueda con chi real distinto del modelo
C_real = C; C_real.chi = 1.6;
Xmod  = carro_odometria(wp(1,:)', wL, wR, tr.t, C);        % lo que "cree" el robot
Xreal = carro_odometria(wp(1,:)', wL, wR, tr.t, C_real);   % lo que ocurre en la realidad
e_pos = hypot(Xmod(1,end)-Xreal(1,end), Xmod(2,end)-Xreal(2,end));
e_th  = rad2deg(ang_wrap(Xmod(3,end)-Xreal(3,end)));
fprintf('\n=== DESAJUSTE chi (modelo %.1f vs real %.1f), mismos comandos de rueda ===\n', C.chi, C_real.chi);
fprintf('Error final de posicion = %.1f mm ; de rumbo = %.1f grados\n', 1e3*e_pos, e_th);
fprintf('(la odometria interna NO lo detecta: hace falta medicion externa)\n');

% (ii) Comandos de PAR en lazo abierto con masa y friccion distintas
C_p = C; C_p.m = 1.15*C.m; C_p.mu_lat = 1.10*C.mu_lat; C_p.Iz = 1.15*C.Iz;
tauFun = @(tt, x) [interp1(tr.t, tauL, tt, 'linear', 'extrap'); interp1(tr.t, tauR, tt, 'linear', 'extrap')];
fp = @(tt,x) carro_dinamica_directa(tt, x, tauFun, C_p);
Xp = integrar_rk4(fp, [wp(1,1:2)'; wp(1,3); 0; 0], tr.t);
e_pos2 = hypot(Xp(1,end) - tr.x(end), Xp(2,end) - tr.y(end));
fprintf('\n=== DESAJUSTE de masa(+15%%) y friccion lateral(+10%%), pares en lazo abierto ===\n');
fprintf('Error final de posicion = %.1f mm ; de rumbo = %.1f grados\n', 1e3*e_pos2, rad2deg(ang_wrap(Xp(3,end)-tr.th(end))));
fprintf('(en giro en sitio la friccion lateral domina el par: 90%% del par es vencer friccion)\n');

%% 5. GRAFICAS ----------------------------------------------------------
figure('Name','Carro: trayectoria','Position',[50 50 1100 800]);
subplot(2,2,1); plot(tr.x, tr.y, 'b', 'LineWidth', 1.5); hold on;
plot(Xreal(1,:), Xreal(2,:), 'r--'); plot(Xp(1,:), Xp(2,:), 'm:');
carro_dibujar([tr.x(1) tr.y(1) tr.th(1)], C); plot(wp(:,1), wp(:,2), 'ks');
legend('planeada','\chi real=1.6 (velocidad)','masa/friccion (par)','Location','best');
title('Trayectoria del carro'); xlabel('x [m]'); ylabel('y [m]'); axis equal; grid on;
subplot(2,2,2); plot(tr.t, tr.v, tr.t, tr.om); grid on; legend('v [m/s]','\omega [rad/s]');
title('Velocidades'); xlabel('t [s]');
subplot(2,2,3); plot(tr.t, wL, tr.t, wR, '--'); grid on; legend('\omega_L','\omega_R');
title('Velocidad de ruedas [rad/s]'); xlabel('t [s]');
hold on; plot([0 tr.t(end)], [C.w_max C.w_max], 'r:'); plot([0 tr.t(end)], -[C.w_max C.w_max], 'r:');
subplot(2,2,4); plot(tr.t, tauL, tr.t, tauR, '--'); grid on; legend('\tau_L','\tau_R');
title('Pares por rueda [N m]'); xlabel('t [s]');
hold on; plot([0 tr.t(end)], [C.tau_max C.tau_max], 'r:'); plot([0 tr.t(end)], -[C.tau_max C.tau_max], 'r:');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'carro_3.png'), '-dpng', '-r70'); end
fprintf('\n[OK] carro_3_trayectoria terminado.\n');
