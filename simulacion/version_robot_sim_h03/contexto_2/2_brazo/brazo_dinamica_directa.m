function qdd = brazo_dinamica_directa(q, qd, tau, A, con_carga)
% DINAMICA DIRECTA: (q, qd, tau) -> aceleraciones articulares [rad/s^2].
[M, Cqd, G] = brazo_terminos_dinamicos(q, qd, A, con_carga);
qdd = M \ (tau - Cqd - G - A.b(:).*qd);
end
