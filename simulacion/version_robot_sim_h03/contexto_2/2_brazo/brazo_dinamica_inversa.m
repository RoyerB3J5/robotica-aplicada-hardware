function tau = brazo_dinamica_inversa(q, qd, qdd, A, con_carga)
% DINAMICA INVERSA: (q, qd, qdd) -> pares articulares [N m].
%   tau = M qdd + C qd + G + b .* qd   (b = friccion viscosa)
[M, Cqd, G] = brazo_terminos_dinamicos(q, qd, A, con_carga);
tau = M*qdd + Cqd + G + A.b(:).*qd;
end
