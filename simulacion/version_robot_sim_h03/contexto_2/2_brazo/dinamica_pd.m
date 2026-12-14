function dx = dinamica_pd(t, x, tr, qr, qdr, Kp, Kd, A)
% Dinamica directa del brazo con control PD + compensacion de gravedad.
q = x(1:4); qd = x(5:8);
qref  = interp1(tr, qr',  min(t, tr(end)))';
qdref = interp1(tr, qdr', min(t, tr(end)))';
[M, Cqd, ~] = brazo_terminos_dinamicos(q, qd, A, false);
% tau = G + Kp e + Kd ed  ->  la gravedad se cancela en la ecuacion
qdd = M \ (Kp.*(qref - q) + Kd.*(qdref - qd) - Cqd - A.b(:).*qd);
dx = [qd; qdd];
end
