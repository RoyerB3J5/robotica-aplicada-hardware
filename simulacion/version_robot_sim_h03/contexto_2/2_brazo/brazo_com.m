function [m_tot, p_com, m_i, p_ci] = brazo_com(q, A, con_carga)
% Masa total y centro de masa del brazo (en el marco de la base del brazo).
[m, rc, ~] = brazo_dinamica_param(A, con_carga);
[~, ~, T] = brazo_cin_directa(q, A);
p_ci = zeros(3,4);
for i = 1:4
    Ti = T(:,:,i+1); p_ci(:,i) = Ti(1:3,4) + Ti(1:3,1:3)*rc(:,i);
end
m_i = m; m_tot = sum(m);
p_com = (p_ci*m)/m_tot;
end
