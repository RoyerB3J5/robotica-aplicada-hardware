function [M, Cqd, G] = brazo_terminos_dinamicos(q, qd, A, con_carga)
% MODELO DINAMICO (Lagrange-Euler):  M(q) qdd + C(q,qd) qd + G(q) = tau
%   M   : matriz de inercia (4x4)
%   Cqd : vector de Coriolis y centrifugas, C(q,qd)*qd (4x1)
%   G   : vector de gravedad (4x1)
%   M y G salen de los Jacobianos geometricos en el centro de masa de cada
%   eslabon; C se obtiene con los simbolos de Christoffel (dM/dq por
%   diferencias centrales).
[m, rc, I] = brazo_dinamica_param(A, con_carga);
[M, G] = masa_gravedad(q, A, m, rc, I);
h = 1e-6; dM = zeros(4,4,4);
for k = 1:4
    e = zeros(4,1); e(k) = h;
    dM(:,:,k) = (masa_gravedad(q+e, A, m, rc, I) - masa_gravedad(q-e, A, m, rc, I))/(2*h);
end
Cqd = zeros(4,1);
for i = 1:4
    for j = 1:4
        for k = 1:4
            c = 0.5*(dM(i,j,k) + dM(i,k,j) - dM(j,k,i));
            Cqd(i) = Cqd(i) + c*qd(j)*qd(k);
        end
    end
end
end

function [M, G] = masa_gravedad(q, A, m, rc, I)
[~, ~, T] = brazo_cin_directa(q, A);
M = zeros(4); G = zeros(4,1); gv = [0; 0; -A.g];
for i = 1:4
    Ti = T(:,:,i+1); Ri = Ti(1:3,1:3); pci = Ti(1:3,4) + Ri*rc(:,i);
    Jv = zeros(3,4); Jw = zeros(3,4);
    for j = 1:i
        zj = T(1:3,3,j); oj = T(1:3,4,j);
        Jv(:,j) = cross(zj, pci - oj);
        Jw(:,j) = zj;
    end
    M = M + m(i)*(Jv'*Jv) + Jw'*(Ri*I(:,:,i)*Ri')*Jw;
    G = G - Jv'*(m(i)*gv);
end
M = (M + M')/2;
end
