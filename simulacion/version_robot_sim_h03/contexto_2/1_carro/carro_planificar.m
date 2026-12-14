function tr = carro_planificar(wp, C, dt)
% PLANIFICACION DE TRAYECTORIA del carro (skid-steering).
%   wp = [x y th; ...] puntos de paso. Primera fila = pose inicial (th definido).
%   Para cada tramo: giro en sitio hacia el siguiente punto -> avance recto ->
%   (opcional) giro al rumbo final indicado en th (NaN = sin giro final).
%   Los giros en sitio y los avances usan perfil trapezoidal de velocidad.
%   Salida: struct con t, x, y, th, v, om, dv, dom, seg (id de etapa), nombres.
pose = wp(1,:)';
S.t = 0; S.x = pose(1); S.y = pose(2); S.th = pose(3);
S.v = 0; S.om = 0; S.dv = 0; S.dom = 0; S.seg = 1; S.nombres = {'inicio'};
for k = 2:size(wp,1)
    dx = wp(k,1) - pose(1); dy = wp(k,2) - pose(2); d = hypot(dx,dy);
    if d > 1e-6
        hd = atan2(dy, dx);
        [pose, A] = giro(pose, ang_wrap(hd - pose(3)), C, dt);
        S = agregar(S, A, dt, sprintf('giro hacia P%d', k));
        [pose, A] = avance(pose, d, C, dt);
        S = agregar(S, A, dt, sprintf('avance a P%d', k));
    end
    if ~isnan(wp(k,3))
        [pose, A] = giro(pose, ang_wrap(wp(k,3) - pose(3)), C, dt);
        S = agregar(S, A, dt, sprintf('giro final P%d', k));
    end
end
tr = S; tr.dt = dt;
end

function [pose, A] = avance(pose, d, C, dt)
[s, ds, dds, n] = perfil_trapezoidal(d, C.v_max, C.a_max, dt);
A.n = n;
A.x = pose(1) + s*cos(pose(3)); A.y = pose(2) + s*sin(pose(3));
A.th = pose(3)*ones(n,1);
A.v = ds; A.dv = dds; A.om = zeros(n,1); A.dom = zeros(n,1);
if n > 0, pose = [A.x(end); A.y(end); pose(3)]; end
end

function [pose, A] = giro(pose, dth, C, dt)
sg = sign(dth);
[s, ds, dds, n] = perfil_trapezoidal(abs(dth), C.om_max, C.alpha_max, dt);
A.n = n;
A.x = pose(1)*ones(n,1); A.y = pose(2)*ones(n,1);
A.th = pose(3) + sg*s;
A.v = zeros(n,1); A.dv = zeros(n,1); A.om = sg*ds; A.dom = sg*dds;
if n > 0, pose = [pose(1); pose(2); A.th(end)]; end
end

function S = agregar(S, A, dt, nombre)
if A.n == 0, return; end
id = numel(S.nombres) + 1;  S.nombres{id} = nombre;
tn = S.t(end) + (1:A.n)'*dt;
S.t = [S.t; tn];
S.x = [S.x; A.x];   S.y = [S.y; A.y];   S.th = [S.th; A.th];
S.v = [S.v; A.v];   S.om = [S.om; A.om];
S.dv = [S.dv; A.dv]; S.dom = [S.dom; A.dom];
S.seg = [S.seg; id*ones(A.n,1)];
end
