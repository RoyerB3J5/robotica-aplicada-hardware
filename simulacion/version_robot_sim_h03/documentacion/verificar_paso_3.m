function verificar_paso_3()
% Comparacion reproducible del modelo DH original con el URDF original.
% Ejecutar verificar_paso_3 desde MATLAB con Robotics System Toolbox.
root = fileparts(fileparts(mfilename('fullpath')));
oldPath = path;
pathCleanup = onCleanup(@() path(oldPath)); %#ok<NASGU>
addpath(fullfile(root, 'contexto_2', '0_comun'));
addpath(fullfile(root, 'contexto_2', '2_brazo'));
P = parametros_robot();
originalPath = fullfile(root, 'dibujo_brazo', 'brazo_4gdl.urdf');
rosPath = fullfile(root, 'ros2_ws', 'src', 'brazo_4gdl_description', ...
    'urdf', 'brazo_4gdl.urdf');
originalText = strrep(fileread(originalPath), sprintf('\r\n'), sprintf('\n'));
rosText = strrep(fileread(rosPath), sprintf('\r\n'), sprintf('\n'));
rosText = strrep(rosText, 'package://brazo_4gdl_description/meshes/', 'meshes/');
assert(strcmp(originalText,rosText), ...
    'El URDF ROS difiere del original mas alla de las URI de mallas.');
fprintf('URDF ROS equivalente al original tras normalizar URI de mallas.\n');
robot = importrobot(originalPath);
robot.DataFormat = 'column';
names = {'HOME','horizontal','q1+','q1-','q2+','q2-', ...
    'q3+','q3-','q4+','q4-','cintura_hombro','mixta1','mixta2', ...
    'extremos1','extremos2'};
% Angulos de articulacion del URDF, en grados.
poses = [0 0 0 0; 0 90 0 0; 45 0 0 0; -45 0 0 0; ...
    0 45 0 0; 0 -45 0 0; 0 0 45 0; 0 0 -45 0; ...
    0 0 0 45; 0 0 0 -45; 60 35 0 0; ...
    30 25 -40 15; -55 -30 50 -20; 89 -89 89 -89; -89 89 -89 89];
tol = 1e-8;
errors = zeros(size(poses,1),2);
fprintf('Caso | qU (grados) | error posicion (m) | error eje\n');
for k = 1:size(poses,1)
    qU = deg2rad(poses(k,:)).';
    qM = [qU(1); pi/2-qU(2); -qU(3); -qU(4)];
    [~,~,TM] = brazo_cin_directa(qM,P.A);
    TU = getTransform(robot,qU,'tcp');
    errors(k,1) = norm(TM(1:3,4,5)-TU(1:3,4));
    errors(k,2) = norm(TM(1:3,1,5)-TU(1:3,3));
    fprintf('%-16s [%6.1f %6.1f %6.1f %6.1f] %.12g %.12g\n', ...
        names{k}, poses(k,:), errors(k,1), errors(k,2));
end
fprintf('Maximos: posicion %.12g m; eje %.12g; tolerancia %.1g\n', ...
    max(errors(:,1)), max(errors(:,2)), tol);
assert(all(errors(:) < tol), 'La comparacion supera la tolerancia.');
fprintf('RESULTADO: APROBADO (%d poses)\n',size(poses,1));
end
