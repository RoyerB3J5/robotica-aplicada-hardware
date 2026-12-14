%% BRAZO_2_DINAMICA
%  Etapa 2.2 - Modelo dinamico del brazo (directo e inverso) con verificaciones.
%  Metodo: Lagrange-Euler con Jacobianos en el centro de masa de cada eslabon.
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end; rng(2);
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
if ~exist('SIMULAR_PD','var'),   SIMULAR_PD = true;  end
P = parametros_robot(); A = P.A;

%% 1. PROPIEDADES DE M(q) ----------------------------------------------
lam_min = inf; err_sim = 0;
for k = 1:200
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1);
    [M, ~, ~] = brazo_terminos_dinamicos(q, zeros(4,1), A, true);
    lam_min = min(lam_min, min(eig(M))); err_sim = max(err_sim, norm(M - M'));
end
fprintf('=== PROPIEDADES DE M(q) (200 configuraciones) ===\n');
fprintf('Simetria: %.1e ; autovalor minimo: %.3e (>0 => definida positiva)\n', err_sim, lam_min);
assert(lam_min > 0);

%% 2. VERIFICACION A: gravedad contra formula analitica -----------------
[~, ~, G0] = brazo_terminos_dinamicos(zeros(4,1), zeros(4,1), A, true);
mm = A.m; mc = A.m_carga;
if isfield(A, 'f_cm'), f = A.f_cm; else, f = 0.5*ones(4,1); end
a2 = f(2)*A.L2; a3 = f(3)*A.L3; a4 = f(4)*A.L4;     % CM desde la junta proximal
tau2 = A.g*(mm(2)*a2 + mm(3)*(A.L2+a3) + mm(4)*(A.L2+A.L3+a4) + mc*(A.L2+A.L3+A.L4));
tau3 = A.g*(mm(3)*a3 + mm(4)*(A.L3+a4) + mc*(A.L3+A.L4));
tau4 = A.g*(mm(4)*a4 + mc*A.L4);
fprintf('\n=== VERIFICACION A: gravedad, brazo estirado horizontal con tubo ===\n');
fprintf('Modelo   : tau2=%.5f tau3=%.5f tau4=%.5f N m\n', G0(2), G0(3), G0(4));
fprintf('Analitico: tau2=%.5f tau3=%.5f tau4=%.5f N m\n', tau2, tau3, tau4);
assert(abs(G0(2)-tau2) < 1e-9 && abs(G0(3)-tau3) < 1e-9 && abs(G0(4)-tau4) < 1e-9);

%% 3. VERIFICACION B: inversa -> directa --------------------------------
e = 0;
for k = 1:20
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1); qd = randn(4,1); qdd = randn(4,1);
    tau = brazo_dinamica_inversa(q, qd, qdd, A, true);
    qdd2 = brazo_dinamica_directa(q, qd, tau, A, true);
    e = max(e, norm(qdd2 - qdd));
end
fprintf('\n=== VERIFICACION B: inversa -> directa (20 casos aleatorios) ===\n');
fprintf('Error maximo en aceleraciones: %.2e rad/s^2\n', e);
assert(e < 1e-8);

%% 4. VERIFICACION C: conservacion de energia (sin friccion ni pares) ----
At = A; At.b = zeros(4,1);
x0 = [0.3; 0.6; -0.5; 0.2; 0.8; -0.5; 0.4; 0.3];
f = @(t, x) [x(5:8); brazo_dinamica_directa(x(1:4), x(5:8), zeros(4,1), At, true)];
t = 0:2e-3:0.5; X = integrar_rk4(f, x0, t);
E = zeros(1, numel(t));
for k = 1:numel(t)
    [Ek, Ep] = brazo_energia(X(1:4,k), X(5:8,k), At, true); E(k) = Ek + Ep;
end
[Ek0, ~] = brazo_energia(x0(1:4), x0(5:8), At, true);
fprintf('\n=== VERIFICACION C: energia mecanica en caida libre (0.5 s) ===\n');
fprintf('Deriva maxima = %.2e J (%.4f %% de la energia cinetica inicial %.4f J)\n', ...
    max(abs(E - E(1))), 100*max(abs(E - E(1)))/Ek0, Ek0);
assert(max(abs(E - E(1)))/Ek0 < 1e-3);

%% 5. PARES ESTATICOS EN POSES CLAVE ------------------------------------
poses = {'recogida (sin carga)', A.q_home(:), false;
         'agarre vertical (sin carga)', brazo_cin_inversa([0.12;0;0.02], P.E.phi_agarre, A, 1), false;
         'agarre vertical (con tubo)',  brazo_cin_inversa([0.12;0;0.02], P.E.phi_agarre, A, 1), true;
         'estirado horizontal (con tubo)', zeros(4,1), true;
         'estirado vertical', [0; pi/2; 0; 0], true};
fprintf('\n=== PARES ESTATICOS (gravedad) vs capacidad asumida ===\n');
fprintf('%-34s %8s %8s %8s %8s\n', 'Pose', 'tau1', 'tau2', 'tau3', 'tau4');
for i = 1:size(poses,1)
    [~, ~, G] = brazo_terminos_dinamicos(poses{i,2}, zeros(4,1), A, poses{i,3});
    fprintf('%-34s %8.4f %8.4f %8.4f %8.4f\n', poses{i,1}, G);
end
fprintf('%-34s %8.4f %8.4f %8.4f %8.4f   (capacidad asumida)\n', 'tau_max', A.tau_max);

%% 6. DINAMICA DIRECTA CON CONTROL PD + COMPENSACION DE GRAVEDAD ---------
if SIMULAR_PD
    S = brazo_secuencia(A, [0.12;0;0.02], P.E.phi_agarre, 'tomar', 0.02);
    n1 = find(S.etapa == 1, 1, 'last');            % primer tramo (articular, 1.5 s)
    tr = S.t(1:n1); qr = S.q(:,1:n1); qdr = S.qd(:,1:n1);
    % Ganancias coherentes con la inercia: la muneca tiene ~3e-5 kg m^2, por lo que
    % Kd debe ser pequeno (polo rapido ~ Kd/J) para que la simulacion sea estable.
    Kp = [1.0; 1.5; 0.6; 0.2]; Kd = [0.02; 0.03; 0.005; 0.002];
    fpd = @(t, x) dinamica_pd(t, x, tr, qr, qdr, Kp, Kd, A);
    ts = 0:4e-3:tr(end); Xs = integrar_rk4(fpd, [qr(:,1); zeros(4,1)], ts);
    qref = interp1(tr, qr', ts)';
    err = Xs(1:4,:) - qref;
    fprintf('\n=== DINAMICA DIRECTA: seguimiento con PD + gravedad (tramo recogida -> aproximacion) ===\n');
    fprintf('Error RMS por articulacion [deg]: %.2f %.2f %.2f %.2f\n', rad2deg(sqrt(mean(err.^2, 2))));
    fprintf('Error maximo [deg]               : %.2f %.2f %.2f %.2f\n', rad2deg(max(abs(err), [], 2)));
    figure('Name','Brazo: dinamica','Position',[50 50 1000 500]);
    subplot(1,2,1); plot(t, E - E(1)); grid on; xlabel('t [s]'); ylabel('E - E_0 [J]');
    title('Deriva de energia (verificacion C)');
    subplot(1,2,2); plot(ts, rad2deg(err)); grid on; xlabel('t [s]'); ylabel('error [deg]');
    legend('q1','q2','q3','q4'); title('Error de seguimiento PD + gravedad');
    if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'brazo_2.png'), '-dpng', '-r70'); end
end
fprintf('\n[OK] brazo_2_dinamica terminado.\n');
