%% CARRO_1_GEOMETRIA_CINEMATICA
%  Etapa 1.1 - Geometria del carro 4WD y modelo cinematico
%  (directo, inverso y diferencial) + espacio de trabajo.
raiz = fileparts(fileparts(mfilename('fullpath'))); addpath(genpath(raiz));
if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, if ~exist('MANTENER_FIGS','var') || ~MANTENER_FIGS, close all; clc; end; end;
if ~exist('GUARDAR_FIGS','var'), GUARDAR_FIGS = false; end
P = parametros_robot(); C = P.C;
ok_txt = @(c) ifelse_txt(c);

%% 1. GEOMETRIA Y REQUISITOS GEOMETRICOS --------------------------------
ancho_total = C.B + C.ww;
largo_total = max(C.L, C.Lb + 2*C.r);
R_huella    = sqrt((largo_total/2)^2 + (ancho_total/2)^2);
fprintf('=== GEOMETRIA DEL CARRO (valores asumidos) ===\n');
fprintf('Largo x ancho total      : %.0f x %.0f mm\n', 1e3*largo_total, 1e3*ancho_total);
fprintf('Altura del carro         : %.0f mm  (maximo permitido %.0f mm)\n', 1e3*C.H, 1e3*C.H_max);
fprintf('Radio de huella          : %.0f mm\n', 1e3*R_huella);
fprintf('Ancho libre minimo para girar en sitio: %.0f mm\n', 2e3*R_huella);
assert(C.H <= C.H_max, 'El carro supera la altura maxima permitida');

%% 2. CINEMATICA DIRECTA ------------------------------------------------
wL = 5; wR = 8;                                  % [rad/s]
[v, om] = carro_cin_directa(wL, wR, C);
fprintf('\n=== CINEMATICA DIRECTA ===\n');
fprintf('wL=%.1f, wR=%.1f rad/s  ->  v=%.4f m/s, om=%.4f rad/s, radio de giro=%.3f m\n', wL, wR, v, om, v/om);

%% 3. CINEMATICA INVERSA ------------------------------------------------
v_d = 0.20; om_d = 1.0;
[wL2, wR2] = carro_cin_inversa(v_d, om_d, C);
[v_chk, om_chk] = carro_cin_directa(wL2, wR2, C);
fprintf('\n=== CINEMATICA INVERSA ===\n');
fprintf('v=%.2f m/s, om=%.2f rad/s -> wL=%.3f, wR=%.3f rad/s\n', v_d, om_d, wL2, wR2);
fprintf('Verificacion directa(inversa): error v=%.2e, error om=%.2e\n', abs(v_chk-v_d), abs(om_chk-om_d));
assert(abs(v_chk-v_d) < 1e-12 && abs(om_chk-om_d) < 1e-12);

%% 4. CINEMATICA DIFERENCIAL (Jacobiano) --------------------------------
th0 = deg2rad(30); [Jpose, Jvel] = carro_jacobiano(th0, C);
h = 1e-6; x0 = [0.1; 0.2; th0];
X = carro_odometria(x0, wL, wR, [0 h], C);
dX_num = (X(:,2) - X(:,1))/h;
dX_jac = Jpose*[wL; wR];
fprintf('\n=== CINEMATICA DIFERENCIAL ===\n');
fprintf('Jvel  = [%.5f %.5f; %.5f %.5f]\n', Jvel');
fprintf('Error Jacobiano vs diferencias finitas: %.2e\n', norm(dX_num - dX_jac));
assert(norm(dX_num - dX_jac) < 1e-5);
fprintf('det(Jvel) = %.4e (no singular: se puede invertir)\n', det(Jvel));

%% 5. ESPACIO DE TRABAJO ------------------------------------------------
% (a) Region de velocidades factibles (limite de rueda w_max)
vs = C.r*C.w_max;
vert_vL = [ vs  -vs  -vs   vs]; vert_vR = [ vs   vs  -vs  -vs];
Vv = (vert_vL + vert_vR)/2; Oo = (vert_vR - vert_vL)/(C.chi*C.B);
fprintf('\n=== ESPACIO DE TRABAJO ===\n');
fprintf('Plano XY completo alcanzable (puede girar en sitio, radio de giro minimo = 0).\n');
fprintf('Velocidades maximas por limite de rueda: |v|<=%.2f m/s ; |om|<=%.2f rad/s (solo giro)\n', vs, 2*vs/(C.chi*C.B));
fprintf('Limites operativos elegidos: v_max=%.2f m/s, om_max=%.2f rad/s\n', C.v_max, C.om_max);
% Comprobacion de los limites operativos contra el limite de rueda
v_rueda_giro   = C.chi*C.B*C.om_max/2;     % rueda mas exigida al girar en sitio
v_rueda_recta  = C.v_max;                  % rueda mas exigida al avanzar recto
fprintf('Giro en sitio a om_max: rueda a %.3f m/s (limite %.3f) -> %s\n', v_rueda_giro, vs, ok_txt(v_rueda_giro <= vs));
fprintf('Avance recto a v_max  : rueda a %.3f m/s (limite %.3f) -> %s\n', v_rueda_recta, vs, ok_txt(v_rueda_recta <= vs));
fprintf('Nota: el planificador usa giro en sitio y avance recto por separado; una\n');
fprintf('combinacion (v, om) debe quedar DENTRO del rombo azul de la grafica.\n');

%% 6. GRAFICAS ----------------------------------------------------------
figure('Name','Carro: geometria y cinematica','Position',[50 50 1100 800]);
subplot(2,2,1); carro_dibujar([0 0 0], C); hold on;
th = linspace(0, 2*pi, 100); plot(R_huella*cos(th), R_huella*sin(th), 'r--');
title('Vista superior y circulo de giro en sitio'); xlabel('x [m]'); ylabel('y [m]');

subplot(2,2,2); hold on;
for sx = [-1 1]
    c = [sx*C.Lb/2, C.r];
    plot(c(1)+C.r*cos(th), c(2)+C.r*sin(th), 'k-');
end
plot([-C.L/2 C.L/2 C.L/2 -C.L/2 -C.L/2], [0.015 0.015 C.H C.H 0.015], 'b-', 'LineWidth', 1.5);
plot([-C.L/2 C.L/2], [C.H_max C.H_max], 'r--');
text(-C.L/2, C.H_max+0.005, 'altura maxima 15 cm', 'Color', 'r');
axis equal; grid on; title('Vista lateral'); xlabel('x [m]'); ylabel('z [m]'); ylim([0 0.19]);

subplot(2,2,3); fill(Vv, Oo, [0.8 0.9 1]); hold on;
plot([-C.v_max C.v_max C.v_max -C.v_max -C.v_max], [-C.om_max -C.om_max C.om_max C.om_max -C.om_max], 'r--');
grid on; xlabel('v [m/s]'); ylabel('\omega [rad/s]');
title('Region factible de velocidades (azul) y limites operativos (rojo)');

subplot(2,2,4); hold on;
chis = [1.0 1.3 2.0]; cols = {'b','k','r'};
tt = linspace(0, 6, 600);
for i = 1:numel(chis)
    Ci = C; Ci.chi = chis(i);
    Xi = carro_odometria([0;0;0], 4*ones(1,numel(tt)), 6*ones(1,numel(tt)), tt, Ci);
    plot(Xi(1,:), Xi(2,:), cols{i}, 'LineWidth', 1.5);
end
axis equal; grid on; xlabel('x [m]'); ylabel('y [m]');
legend('\chi=1.0 (diferencial ideal)','\chi=1.3 (modelo)','\chi=2.0','Location','best');
title('Mismos comandos de rueda, distinto');
if GUARDAR_FIGS, print(gcf, fullfile(tempdir,'carro_1.png'), '-dpng', '-r70'); end
fprintf('\n[OK] carro_1_geometria_cinematica terminado.\n');
