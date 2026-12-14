%% PLANTA DEL BRAZO 4GDL DESDE EL URDF
% Robotica Aplicada - UNT. Brazo 4GDL de acople directo (repo CeJu7/ROBOTICA_APLICADA).
% brazo_4gdl.urdf y la carpeta meshes\ se generaron desde Brazo_4GDL_acople_directo.step
% con todas las articulaciones en cero (HOME: brazo vertical).
%
% Requiere: Robotics System Toolbox (importrobot) y Simscape Multibody (smimport).
% Ejecutar con esta carpeta como carpeta actual.
clc; clear; close all;

carpeta = fileparts(mfilename('fullpath'));
if isempty(carpeta), carpeta = pwd; end
urdf = fullfile(carpeta, 'brazo_4gdl.urdf');

%% 1) Modelo rigidBodyTree (cinematica + dinamica)
robot = importrobot(urdf, 'DataFormat', 'column', 'MeshPath', {fullfile(carpeta, 'meshes')});
robot.Gravity = [0 0 -9.81];
showdetails(robot)
% Articulaciones: q(1:4) = cintura, hombro, codo, muneca; q(5) = dedo A (MG90S), q(6) = dedo B.
% MATLAB no aplica el <mimic> del URDF: el dedo B se pone a mano con q(6) = -q(5).
nq = numel(homeConfiguration(robot));
garra = @(q4, ang) [q4(:); ang; -ang(nq > 5)];   % si MATLAB ya aplico el mimic, nq = 5. ang <= 0 abre (0 = cerrada; -0.26 rad = 15 grados = 19 mm)

figure('Name', 'Brazo 4GDL - HOME');
show(robot, zeros(nq,1), 'Visuals', 'on', 'Frames', 'off'); axis equal; view(135, 20);
title('HOME (q = 0)');

q_demo = garra(deg2rad([30; 40; 45; 30]), deg2rad(-15));
figure('Name', 'Brazo 4GDL - pose de ejemplo');
show(robot, q_demo, 'Visuals', 'on', 'Frames', 'off'); axis equal; view(135, 20);
title('q = [30 40 45 30] grados, garra abierta 15 grados');

%% 2) Cinematica directa: posicion del extremo (TCP)
T_home = getTransform(robot, zeros(nq,1), 'tcp');
fprintf('TCP en HOME: [%.1f %.1f %.1f] mm (esperado [0 0 437.6])\n', 1000*T_home(1:3,4));

%% 3) Dinamica: D(q) qpp + C(q,qp) qp + G(q) = tau
q   = garra(deg2rad([0; 90; 0; 0]), 0);  % brazo horizontal (peor caso para J2)
qp  = zeros(nq,1);
D   = massMatrix(robot, q);           % matriz de inercia D(q)
Cqp = velocityProduct(robot, q, qp);  % C(q,qp)*qp
G   = gravityTorque(robot, q);        % vector de gravedad G(q)
disp('D(q) ='); disp(D);
disp('G(q) [N.m] (q1..q4, dedo A, dedo B) ='); disp(G.');
fprintf('Par estatico de J2 con el brazo horizontal y sin carga: %.3f N.m\n', G(2));
fprintf('(servo 20 kg.cm = 1.96 N.m  ->  FS = %.2f)\n', 1.96/abs(G(2)));

% Dinamica inversa para cualquier movimiento: tau = inverseDynamics(robot, q, qp, qpp)
% Dinamica directa (para simular):          qpp = forwardDynamics(robot, q, qp, tau)

%% 4) Planta en Simscape Multibody (modelo .slx con los 4 joints)
crear_simscape = true;
if crear_simscape
    [mdl_sm, ~] = smimport(urdf, 'ModelName', 'brazo_4gdl_planta');
    fprintf('Modelo Simscape creado: %s (abre Mechanics Explorer al simular)\n', mdl_sm);
    % Cada Revolute Joint se puede configurar en: Actuation > Torque = Provided by Input
    % y Sensing > Position/Velocity, para conectar despues el modelo de los motores y el control.
end
