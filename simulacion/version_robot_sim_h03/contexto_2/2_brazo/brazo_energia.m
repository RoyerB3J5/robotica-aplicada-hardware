function [Ek, Ep] = brazo_energia(q, qd, A, con_carga)
% Energia cinetica y potencial del brazo (para verificar el modelo).
[M, ~, ~] = brazo_terminos_dinamicos(q, qd, A, con_carga);
Ek = 0.5*qd(:)'*M*qd(:);
[~, ~, m_i, p_ci] = brazo_com(q, A, con_carga);
Ep = A.g*sum(m_i(:)'.*p_ci(3,:));
end
