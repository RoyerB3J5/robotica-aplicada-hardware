%% BRAZO_1_GEOMETRIA_CINEMATICA
%  Etapa 2.1 - Geometria del brazo 4 GDL, cinematica directa / inversa /
%  diferencial y espacio de trabajo.
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end; rng(1);
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); A = P.A;

%% 1. GEOMETRIA ---------------------------------------------------------
fprintf('=== GEOMETRIA DEL BRAZO (valores del CAD Brazo_4GDL_acople_directo) ===\n');
fprintf('Tabla DH (clasica):\n   i   theta   d[m]    a[m]    alpha\n');
fprintf('   1   q1      %.3f   0       +90 deg\n', A.d1);
fprintf('   2   q2      0       %.3f   0\n', A.L2);
fprintf('   3   q3      0       %.3f   0\n', A.L3);
fprintf('   4   q4      0       %.3f   0\n', A.L4);
alc_vert = A.d1 + A.L2 + A.L3 + A.L4;
fprintf('Alcance vertical con todo estirado hacia arriba = %.0f mm (requisito %.0f mm)\n', 1e3*alc_vert, 1e3*A.alcance_vertical_req);
if alc_vert <= A.alcance_vertical_req + 1e-12
    fprintf('  -> CUMPLE el requisito de alcance vertical\n');
else
    fprintf('  -> NO CUMPLE el requisito original (%.0f mm mas alto): limitado por el tamano de los servos\n', 1e3*(alc_vert - A.alcance_vertical_req));
end
fprintf('Alcance horizontal maximo desde el eje de la base = %.0f mm\n', 1e3*(A.L2+A.L3+A.L4));
fprintf('Limites articulares [deg]: q1 [%d,%d]  q2 [%d,%d]  q3 [%d,%d]  q4 [%d,%d]\n', ...
    round(rad2deg([A.qmin(1) A.qmax(1) A.qmin(2) A.qmax(2) A.qmin(3) A.qmax(3) A.qmin(4) A.qmax(4)])));

%% 2. CINEMATICA DIRECTA ------------------------------------------------
q_up = [0; pi/2; 0; 0];
[p_up, phi_up] = brazo_cin_directa(q_up, A);
fprintf('\n=== CINEMATICA DIRECTA ===\n');
fprintf('Estirado hacia arriba q=[0 90 0 0] deg -> p=[%.3f %.3f %.3f] m, phi=%.0f deg\n', p_up, rad2deg(phi_up));
assert(abs(p_up(3) - alc_vert) < 1e-12 && norm(p_up(1:2)) < 1e-12);
% verificacion contra la formula cerrada (r, z)
err_fk = 0;
for k = 1:500
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1);
    p = brazo_cin_directa(q, A);
    r = A.L2*cos(q(2)) + A.L3*cos(q(2)+q(3)) + A.L4*cos(q(2)+q(3)+q(4));
    z = A.d1 + A.L2*sin(q(2)) + A.L3*sin(q(2)+q(3)) + A.L4*sin(q(2)+q(3)+q(4));
    err_fk = max(err_fk, norm(p - [r*cos(q(1)); r*sin(q(1)); z]));
end
fprintf('Error DH vs formula cerrada (500 configuraciones): %.2e m\n', err_fk);
assert(err_fk < 1e-12);

%% 3. CINEMATICA INVERSA ------------------------------------------------
N = 2000; err_ik = 0; n_ok = 0;
for k = 1:N
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1);
    [p, phi] = brazo_cin_directa(q, A);
    codo = 1; if q(3) > 0, codo = -1; end
    [qi, ok] = brazo_cin_inversa(p, phi, A, codo);
    if ok
        n_ok = n_ok + 1;
        [pi_, phi_i] = brazo_cin_directa(qi, A);
        err_ik = max(err_ik, norm(pi_ - p) + abs(ang_wrap(phi_i - phi)));
    end
end
fprintf('\n=== CINEMATICA INVERSA ===\n');
fprintf('Prueba aleatoria (%d configuraciones): IK con solucion en limites = %.1f %% ; error max. de reconstruccion FK(IK) = %.2e\n', N, 100*n_ok/N, err_ik);
assert(n_ok/N > 0.99 && err_ik < 1e-9);
p_t = [0.12; 0; 0.02];
[q_t, ok_t] = brazo_cin_inversa(p_t, P.E.phi_agarre, A, +1);
fprintf('Ejemplo agarre vertical en p=[%.2f %.2f %.2f] m: q=[%.1f %.1f %.1f %.1f] deg (ok=%d)\n', p_t, rad2deg(q_t), ok_t);

%% 4. CINEMATICA DIFERENCIAL -------------------------------------------
err_J = 0; h = 1e-6;
for k = 1:200
    q = A.qmin + (A.qmax - A.qmin).*rand(4,1);
    Jn = zeros(4,4);
    for j = 1:4
        e = zeros(4,1); e(j) = h;
        [pp, fp] = brazo_cin_directa(q+e, A); [pm, fm] = brazo_cin_directa(q-e, A);
        Jn(:,j) = [(pp-pm); (fp-fm)]/(2*h);
    end
    err_J = max(err_J, norm(Jn - brazo_jacobiano(q, A)));
end
fprintf('\n=== CINEMATICA DIFERENCIAL ===\n');
fprintf('Error Jacobiano analitico vs diferencias finitas: %.2e\n', err_J);
assert(err_J < 1e-6);
fprintf('det(J) estirado arriba (singular)  : %.3e\n', det(brazo_jacobiano(q_up, A)));
fprintf('det(J) pose de agarre (regular)    : %.3e\n', det(brazo_jacobiano(q_t, A)));
fprintf('det(J) pose recogida               : %.3e\n', det(brazo_jacobiano(A.q_home(:), A)));
dq = [0.2; -0.1; 0.3; 0.0];
v = brazo_jacobiano(q_t, A)*dq;
fprintf('Ejemplo: dq=[%.1f %.1f %.1f %.1f] rad/s -> v=[%.3f %.3f %.3f] m/s, dphi=%.2f rad/s\n', dq, v(1:3), v(4));

%% 5. ESPACIO DE TRABAJO -----------------------------------------------
Nmc = 200000;
Q = A.qmin + (A.qmax - A.qmin).*rand(4, Nmc);
R = A.L2*cos(Q(2,:)) + A.L3*cos(Q(2,:)+Q(3,:)) + A.L4*cos(Q(2,:)+Q(3,:)+Q(4,:));
Z = A.d1 + A.L2*sin(Q(2,:)) + A.L3*sin(Q(2,:)+Q(3,:)) + A.L4*sin(Q(2,:)+Q(3,:)+Q(4,:));
X = R.*cos(Q(1,:)); Y = R.*sin(Q(1,:));
sobre = Z >= 0;                              % por encima del techo del carro
fprintf('\n=== ESPACIO DE TRABAJO (Monte Carlo, %d muestras) ===\n', Nmc);
fprintf('Alcance radial maximo (sobre el techo): %.0f mm ; altura maxima: %.0f mm\n', 1e3*max(abs(R(sobre))), 1e3*max(Z));
% mapa de agarre vertical (phi = -90 deg) en el plano (r,z)
Rmax = A.L2 + A.L3 + A.L4 + 0.01;
rg = -Rmax:0.003:Rmax; zg = -0.05:0.003:alc_vert + 0.01; MV = false(numel(zg), numel(rg));
for i = 1:numel(zg)
    for j = 1:numel(rg)
        [~, okv] = brazo_cin_inversa([rg(j); 0; zg(i)], P.E.phi_agarre, A, +1);
        MV(i,j) = okv;
    end
end
fprintf('Agarre VERTICAL (pinza hacia abajo): radio factible por altura de la punta:\n');
for zz = [0.00 0.02 0.04 0.06 0.08]
    [~, i] = min(abs(zg - zz)); rr = rg(MV(i,:)); rr = rr(rr > 0);
    if isempty(rr), fprintf('  z=%.0f mm: sin solucion\n', 1e3*zz);
    else, fprintf('  z=%.0f mm: r entre %.0f y %.0f mm\n', 1e3*zz, 1e3*min(rr), 1e3*max(rr)); end
end

%% 6. GRAFICAS ----------------------------------------------------------
figure('Name','Brazo: espacio de trabajo','Position',[50 50 1200 700]);
subplot(2,3,1); idx = find(sobre); idx = idx(1:20:end);
scatter3(X(idx), Y(idx), Z(idx), 2, Z(idx), 'filled'); hold on;
brazo_dibujar(q_up, A); brazo_dibujar(A.q_home(:), A, [], [0.1 0.5 0.1]); brazo_dibujar(q_t, A, [], [0.1 0.1 0.8]);
axis equal; grid on; xlabel('x [m]'); ylabel('y [m]'); zlabel('z [m]'); title('Espacio de trabajo 3D (sobre el techo)');
view(40, 25);
subplot(2,3,2); plot(R(sobre), Z(sobre), '.', 'MarkerSize', 1, 'Color', [0.6 0.7 0.9]); hold on;
brazo_dibujar_plano(q_up, A, 'r'); brazo_dibujar_plano(A.q_home(:), A, 'g'); brazo_dibujar_plano(q_t, A, 'b');
grid on; axis equal; xlabel('r [m]'); ylabel('z [m]'); title('Seccion (r,z): rojo=estirado, verde=recogido, azul=agarre');
subplot(2,3,3); imagesc(rg, zg, MV); set(gca,'YDir','normal'); axis equal tight; hold on;
plot(p_t(1), p_t(3), 'r*'); xlabel('r [m]'); ylabel('z [m]'); title('Alcanzable con agarre vertical (amarillo)');
subplot(2,3,4); plot(X(sobre), Y(sobre), '.', 'MarkerSize', 1, 'Color', [0.6 0.7 0.9]); axis equal; grid on;
xlabel('x [m]'); ylabel('y [m]'); title('Vista superior');
subplot(2,3,5); th = linspace(0, 2*pi, 200); hold on;
for zz = [0.02 0.06 0.10]
    [~, i] = min(abs(zg - zz)); rr = rg(MV(i,:)); rr = rr(rr > 0);
    if ~isempty(rr), plot(max(rr)*cos(th), max(rr)*sin(th)); end
end
axis equal; grid on; legend('z=20 mm','z=60 mm','z=100 mm'); title('Radio max. agarre vertical'); xlabel('x [m]'); ylabel('y [m]');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'brazo_1.png'), '-dpng', '-r70'); end
fprintf('\n[OK] brazo_1_geometria_cinematica terminado.\n');
