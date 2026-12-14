function [m, rc, I] = brazo_dinamica_param(A, con_carga)
% Parametros inerciales de los 4 eslabones (en el marco DH de cada uno).
%   m (4x1) masas; rc (3x4) centro de masa; I (3x3x4) tensores de inercia en el
%   centro de masa. Eslabones 2-4: varillas uniformes a lo largo de x_i.
%   Eslabon 1: torreta cilindrica vertical (eje vertical = y_1).
%   con_carga = true agrega el tubo (masa puntual en la punta) al eslabon 4.
m = A.m(:); r = A.r_link(:);
rc = zeros(3,4); I = zeros(3,3,4);
h = A.d1;
I(:,:,1) = diag([m(1)*(3*r(1)^2+h^2)/12, 0.5*m(1)*r(1)^2, m(1)*(3*r(1)^2+h^2)/12]);
rc(:,1)  = [0; -h/2; 0];
Ls = [0 A.L2 A.L3 A.L4];
if isfield(A, 'f_cm'), f = A.f_cm(:); else, f = 0.5*ones(4,1); end
for i = 2:4
    L = Ls(i);
    % el marco DH i esta en el extremo DISTAL del eslabon; el CM esta a f*L
    % de la articulacion proximal (f = 0.5: varilla uniforme)
    rc(:,i) = [-(1 - f(i))*L; 0; 0];
    I(:,:,i) = diag([0.5*m(i)*r(i)^2, m(i)*(3*r(i)^2+L^2)/12, m(i)*(3*r(i)^2+L^2)/12]);
end
if nargin > 1 && con_carga
    mc = A.m_carga; m4 = m(4); rc4 = rc(:,4); I4 = I(:,:,4); tip = [0;0;0];
    mt = m4 + mc; rcn = (m4*rc4 + mc*tip)/mt;
    s1 = rc4 - rcn; s2 = tip - rcn;
    I(:,:,4) = I4 + m4*(dot(s1,s1)*eye(3) - s1*s1') + mc*(dot(s2,s2)*eye(3) - s2*s2');
    m(4) = mt; rc(:,4) = rcn;
end
end
