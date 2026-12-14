function S = robot_estabilidad(qa, P, con_carga)
% ESTABILIDAD ESTATICA AL VUELCO del conjunto carro + brazo.
%   El poligono de apoyo es el rectangulo formado por los 4 contactos rueda-piso.
%   Margen = distancia del centro de masa (proyectado) al borde mas cercano.
%   a_vuelco = aceleracion horizontal que haria volcar el robot (cuasi-estatica).
C = P.C; A = P.A; M = P.M;
[m_a, com_a] = brazo_com(qa, A, con_carga);
r = com_a + [M.x; M.y; M.z];
S.m_total = C.m + m_a;
S.com = (C.m*[0; 0; C.zcm] + m_a*r)/S.m_total;
S.margen_long = C.Lb/2 - abs(S.com(1));
S.margen_lat  = C.B/2  - abs(S.com(2));
S.a_vuelco_long = P.g*S.margen_long/S.com(3);
S.a_vuelco_lat  = P.g*S.margen_lat/S.com(3);
S.estable = S.margen_long > 0 && S.margen_lat > 0;
end
