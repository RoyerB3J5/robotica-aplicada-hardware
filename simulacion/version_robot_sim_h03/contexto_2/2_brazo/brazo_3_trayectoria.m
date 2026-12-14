%% BRAZO_3_TRAYECTORIA
%  Etapa 2.3 - Planificacion de movimiento del brazo (Pick and Place),
%  verificacion de limites y pares requeridos (dinamica inversa).
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end;
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); A = P.A; E = P.E; dt = 0.02;

p_tomar  = [0.12;  0.00; 0.02];     % tubo en la estacion A (marco de la base del brazo)
p_soltar = [0.10;  0.07; 0.05];     % posicion de entrega (otra direccion y altura)
S1 = brazo_secuencia(A, p_tomar,  E.phi_agarre, 'tomar',  dt, E.h_pre);
S2 = brazo_secuencia(A, p_soltar, E.phi_agarre, 'soltar', dt, E.h_pre);
secs = {S1, S2}; nombres = {'TOMAR', 'SOLTAR'};

for s = 1:2
    S = secs{s}; N = size(S.q,2);
    tau = zeros(4,N);
    for k = 1:N
        tau(:,k) = brazo_dinamica_inversa(S.q(:,k), S.qd(:,k), S.qdd(:,k), A, S.carga(k) == 1);
    end
    secs{s}.tau = tau;
    zmin = inf;
    for k = 1:N
        Pt = brazo_puntos(S.q(:,k), A); zmin = min(zmin, min(Pt(3,2:end)));
    end
    fprintf('=== SECUENCIA %s (duracion %.1f s) ===\n', nombres{s}, S.t(end));
    for i = 1:numel(S.nombres)
        idx = S.etapa == i;
        fprintf('  Etapa %d %-26s %.2f s\n', i, S.nombres{i}, (sum(idx) - (i==1))*dt);
    end
    fprintf('  Altura minima de articulaciones/punta sobre el techo del carro: %.1f mm\n', 1e3*zmin);
    fprintf('  Velocidad articular maxima [rad/s]: %.2f %.2f %.2f %.2f (limite %.1f)\n', max(abs(S.qd), [], 2), A.qd_max(1));
    fprintf('  Par maximo [N m]: %.4f %.4f %.4f %.4f\n', max(abs(tau), [], 2));
    fprintf('  Capacidad asumida: %.2f %.2f %.2f %.2f -> %s\n', A.tau_max, ...
        ifelse_txt(all(max(abs(tau), [], 2) <= A.tau_max) && all(max(abs(S.qd), [], 2) <= A.qd_max)));
    p_des = [p_tomar, p_soltar]; p_des = p_des(:, s);
    fprintf('  Error de posicion en el punto de agarre/entrega vs el solicitado: %.2e m\n', ...
        norm(S.p(:, find(S.etapa == 3, 1)) - p_des));
    fprintf('  Error de cabeceo de la pinza en el agarre/entrega: %.2e deg\n', ...
        abs(rad2deg(S.phi(find(S.etapa == 3, 1)) - E.phi_agarre)));
end

%% GRAFICAS --------------------------------------------------------------
figure('Name','Brazo: trayectorias Pick and Place','Position',[50 50 1200 800]);
for s = 1:2
    S = secs{s};
    subplot(3,3,3*s-2); plot(S.t, rad2deg(S.q)); grid on; ylabel('q [deg]'); xlabel('t [s]');
    title(['Posicion articular - ' nombres{s}]); legend('q1','q2','q3','q4');
    subplot(3,3,3*s-1); plot(S.t, S.qd); grid on; ylabel('dq [rad/s]'); xlabel('t [s]'); title('Velocidad articular');
    subplot(3,3,3*s);   plot(S.t, S.tau); grid on; ylabel('\tau [N m]'); xlabel('t [s]'); title('Pares (dinamica inversa)');
end
subplot(3,3,7); hold on;
cl = {'b','r'};
for s = 1:2
    plot3(secs{s}.p(1,:), secs{s}.p(2,:), secs{s}.p(3,:), cl{s}, 'LineWidth', 1.5);
end
plot3(p_tomar(1), p_tomar(2), p_tomar(3), 'bs', 'MarkerFaceColor', 'b');
plot3(p_soltar(1), p_soltar(2), p_soltar(3), 'rs', 'MarkerFaceColor', 'r');
brazo_dibujar(A.q_home(:), A, [], [0.1 0.5 0.1]);
axis equal; grid on; view(35, 25); xlabel('x'); ylabel('y'); zlabel('z'); title('Trayectoria de la punta (azul: tomar, rojo: soltar)');
subplot(3,3,8); plot(secs{1}.p(1,:), secs{1}.p(3,:), 'b', secs{2}.p(1,:), secs{2}.p(3,:), 'r'); grid on; axis equal;
xlabel('x [m]'); ylabel('z [m]'); title('Plano x-z de la punta');
subplot(3,3,9); plot(secs{1}.t, secs{1}.carga, 'b', secs{2}.t, secs{2}.carga + 0.05, 'r'); grid on;
ylim([-0.1 1.2]); xlabel('t [s]'); title('Tubo sostenido (1) o no (0)');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'brazo_3.png'), '-dpng', '-r70'); end
fprintf('\n[OK] brazo_3_trayectoria terminado.\n');
