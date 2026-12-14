%% CARRO_2_DINAMICA
%  Etapa 1.2 - Modelo dinamico del carro (directo e inverso) y verificaciones.
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end;
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); C = P.C; g = P.g;

meq = C.m  + 4*C.Jw/C.r^2;
Ieq = C.Iz + C.Jw*C.chi^2*C.B^2/C.r^2;
fprintf('=== PARAMETROS DINAMICOS EQUIVALENTES ===\n');
fprintf('m = %.3f kg -> m_eq = %.3f kg (incluye inercia reflejada de las 4 ruedas)\n', C.m, meq);
fprintf('Iz = %.5f -> I_eq = %.5f kg m^2\n', C.Iz, Ieq);

%% 1. PARES REQUERIDOS EN LOS CASOS LIMITE (dinamica inversa) -------------
% (a) aceleracion recta a_max a velocidad media
[tLa, tRa] = carro_dinamica_inversa(0.15, 0, C.a_max, 0, C);
% (b) crucero a v_max
[tLc, tRc] = carro_dinamica_inversa(C.v_max, 0, 0, 0, C);
% (c) giro en sitio con alpha_max (con deslizamiento ya establecido)
[tLg, tRg] = carro_dinamica_inversa(0, 0.5, 0, C.alpha_max, C);
fprintf('\n=== PARES POR RUEDA EN CASOS LIMITE (disponible %.3f N m) ===\n', C.tau_max);
fprintf('Aceleracion recta a_max : tauL=%.4f tauR=%.4f N m\n', tLa, tRa);
fprintf('Crucero v_max           : tauL=%.4f tauR=%.4f N m\n', tLc, tRc);
fprintf('Giro en sitio alpha_max : tauL=%.4f tauR=%.4f N m\n', tLg, tRg);
tau_peor = max(abs([tLa tRa tLc tRc tLg tRg]));
fprintf('Par maximo requerido    : %.4f N m  ->  margen = %.1f %%\n', tau_peor, 100*(1 - tau_peor/C.tau_max));

%% 2. VERIFICACION A: caso analitico con par constante --------------------
tau0 = 0.005;                                  % [N m] en cada rueda
t = (0:1e-3:1)';
f = @(tt,x) carro_dinamica_directa(tt, x, @(a,b) [tau0; tau0], C);
X = integrar_rk4(f, [0;0;0;0;0], t);
a_an = (4*tau0/C.r - C.mu_rod*C.m*g)/meq;      % aceleracion analitica
v_an = a_an*t(end);
err_rel = abs(X(4,end) - v_an)/v_an;
fprintf('\n=== VERIFICACION A (analitica) ===\n');
fprintf('v(1 s) simulada = %.4f m/s ; analitica = %.4f m/s ; error = %.2f %%\n', X(4,end), v_an, 100*err_rel);
assert(err_rel < 0.05, 'La simulacion directa no coincide con el caso analitico');

%% 3. VERIFICACION B: inversa -> directa debe reproducir la trayectoria ---
dt = 1e-3;
wp = [0 0 0; 0.4 0 pi/2];
tr = carro_planificar(wp, C, dt);
[tauL, tauR] = carro_dinamica_inversa(tr.v, tr.om, tr.dv, tr.dom, C);
tauFun = @(tt, x) [interp1(tr.t, tauL, tt, 'linear', 'extrap'); interp1(tr.t, tauR, tt, 'linear', 'extrap')];
f2 = @(tt,x) carro_dinamica_directa(tt, x, tauFun, C);
X2 = integrar_rk4(f2, [tr.x(1); tr.y(1); tr.th(1); 0; 0], tr.t);
e_pos = max(hypot(X2(1,:)' - tr.x, X2(2,:)' - tr.y));
e_th  = max(abs(X2(3,:)' - tr.th));
fprintf('\n=== VERIFICACION B (inversa -> directa) ===\n');
fprintf('Error maximo de posicion = %.2e m ; de rumbo = %.2e rad\n', e_pos, e_th);
assert(e_pos < 5e-3 && e_th < 5e-2, 'Inconsistencia entre dinamica inversa y directa');
fprintf('Par max. en la trayectoria: %.4f N m (disponible %.3f)\n', max(abs([tauL; tauR])), C.tau_max);

%% 4. GRAFICAS ----------------------------------------------------------
figure('Name','Carro: dinamica','Position',[50 50 1100 600]);
subplot(2,2,1); plot(tr.t, tr.v, tr.t, tr.om); grid on; legend('v [m/s]','\omega [rad/s]');
title('Perfil de velocidades'); xlabel('t [s]');
subplot(2,2,2); plot(tr.t, tauL, tr.t, tauR, '--'); grid on; legend('\tau_L','\tau_R');
title('Pares por rueda (dinamica inversa)'); xlabel('t [s]'); ylabel('N m');
hold on; plot([0 tr.t(end)], [C.tau_max C.tau_max], 'r:'); plot([0 tr.t(end)], -[C.tau_max C.tau_max], 'r:');
subplot(2,2,3); plot(tr.x, tr.y, 'b', X2(1,:), X2(2,:), 'r--'); axis equal; grid on;
legend('planeada','dinamica directa'); title('Trayectoria: inversa -> directa'); xlabel('x [m]'); ylabel('y [m]');
subplot(2,2,4); plot(tr.t, X2(4,:) - tr.v', tr.t, X2(5,:) - tr.om'); grid on;
legend('error v','error \omega'); title('Error de velocidad'); xlabel('t [s]');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'carro_2.png'), '-dpng', '-r70'); end
fprintf('\n[OK] carro_2_dinamica terminado.\n');
