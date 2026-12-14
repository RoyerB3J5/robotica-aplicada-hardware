function S = brazo_secuencia(A, p_obj, phi, modo, dt, h_pre, Tseg)
% PLANIFICACION DE MOVIMIENTO DEL BRAZO: secuencia de toma o entrega.
%   p_obj : punto de agarre/entrega en el marco de la base del brazo [m]
%   phi   : cabeceo de la pinza (rad), p. ej. -pi/2 = pinza hacia abajo
%   modo  : 'tomar'  (carga = 0 -> 1)   o   'soltar' (carga = 1 -> 0)
%   Etapas: 1) pose recogida -> punto de aproximacion (espacio articular, quintico)
%           2) descenso en LINEA RECTA cartesiana al punto de agarre
%           3) pausa (cierre/apertura de la pinza)
%           4) ascenso en linea recta     5) regreso a la pose recogida
%   Salida: S.t, S.q, S.qd, S.qdd (4xN), S.p (3xN), S.carga (1xN), S.etapa (1xN)
if nargin < 6 || isempty(h_pre), h_pre = 0.04; end
if nargin < 7 || isempty(Tseg), Tseg = [2.0 1.0 0.5 1.0 2.0]; end
p_pre = p_obj(:) + [0; 0; h_pre];
[q_pre, ok1] = brazo_cin_inversa(p_pre,   phi, A, +1);
[q_obj, ok2] = brazo_cin_inversa(p_obj(:), phi, A, +1);
if ~(ok1 && ok2)
    error('brazo_secuencia: el objetivo esta fuera del espacio de trabajo con ese cabeceo.');
end
q_home = A.q_home(:);
Q1 = tramo_articular(q_home, q_pre, Tseg(1), dt);
Q2 = tramo_lineal(p_pre, p_obj(:), phi, Tseg(2), dt, A);
Q3 = repmat(q_obj, 1, round(Tseg(3)/dt));
Q4 = tramo_lineal(p_obj(:), p_pre, phi, Tseg(4), dt, A);
Q5 = tramo_articular(q_pre, q_home, Tseg(5), dt);
n = [size(Q1,2) size(Q2,2) size(Q3,2) size(Q4,2) size(Q5,2)];
Q = [q_home, Q1, Q2, Q3, Q4, Q5];
N = size(Q,2);
S.t = (0:N-1)*dt;
S.q = Q;
S.qd = zeros(4,N); S.qdd = zeros(4,N);
for i = 1:4
    S.qd(i,:)  = gradient(Q(i,:), dt);
    S.qdd(i,:) = gradient(S.qd(i,:), dt);
end
S.etapa = [1, repelem(1:5, n)];
if strcmp(modo, 'tomar'), c = [0 0 0 1 1]; else, c = [1 1 1 0 0]; end
S.carga = [c(1), repelem(c, n)];
S.p = zeros(3,N); S.phi = zeros(1,N);
for k = 1:N, [S.p(:,k), S.phi(k)] = brazo_cin_directa(Q(:,k), A); end
S.nombres = {'recogida -> aproximacion','descenso lineal','pausa (pinza)','ascenso lineal','aproximacion -> recogida'};
S.modo = modo; S.dt = dt;
end

function Q = tramo_articular(qa, qb, T, dt)
n = round(T/dt); tau = (1:n)'*dt;
s = perfil_quintico(tau, T);
Q = qa + (qb - qa)*s';
end

function Q = tramo_lineal(pa, pb, phi, T, dt, A)
n = round(T/dt); tau = (1:n)'*dt;
s = perfil_quintico(tau, T);
Q = zeros(4, n);
for k = 1:n
    pk = pa + (pb - pa)*s(k);
    [qk, ok] = brazo_cin_inversa(pk, phi, A, +1);
    if ~ok, error('brazo_secuencia: IK fallo en la trayectoria lineal (muestra %d).', k); end
    Q(:,k) = qk;
end
end
