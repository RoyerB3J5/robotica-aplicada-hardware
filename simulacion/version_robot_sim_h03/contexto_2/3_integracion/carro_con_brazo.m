function C2 = carro_con_brazo(C, A, M, qa, con_carga)
% Parametros del carro CON el brazo montado (masa total e inercia en z).
% El brazo se trata como masa concentrada en su centro de masa.
[m_a, com_a] = brazo_com(qa, A, con_carga);
r = com_a + [M.x; M.y; M.z];
C2 = C;
C2.m  = C.m + m_a;
C2.Iz = C.Iz + m_a*(r(1)^2 + r(2)^2);
end
