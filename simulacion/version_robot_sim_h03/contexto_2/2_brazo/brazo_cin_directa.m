function [p, phi, T] = brazo_cin_directa(q, A)
% CINEMATICA DIRECTA del brazo 4 GDL (Denavit-Hartenberg clasico).
%   Tabla DH:      theta   d    a    alpha
%     Eslabon 1:    q1     d1   0    +90 deg
%     Eslabon 2:    q2     0    L2   0
%     Eslabon 3:    q3     0    L3   0
%     Eslabon 4:    q4     0    L4   0
%   Entradas : q (4x1) [rad], A (struct del brazo)
%   Salidas  : p (3x1) posicion de la punta de la pinza en la base [m]
%              phi = q2+q3+q4 (cabeceo de la pinza respecto a la horizontal)
%              T (4x4x5) transformaciones acumuladas T(:,:,k) = ^0T_(k-1)
DH = [q(1) A.d1 0    pi/2;
      q(2) 0    A.L2 0;
      q(3) 0    A.L3 0;
      q(4) 0    A.L4 0];
T = zeros(4,4,5); T(:,:,1) = eye(4);
for i = 1:4
    T(:,:,i+1) = T(:,:,i)*dh_clasico(DH(i,1), DH(i,2), DH(i,3), DH(i,4));
end
p   = T(1:3,4,5);
phi = q(2) + q(3) + q(4);
end

function Ai = dh_clasico(th, d, a, al)
ct = cos(th); st = sin(th); ca = cos(al); sa = sin(al);
Ai = [ct, -st*ca,  st*sa, a*ct;
      st,  ct*ca, -ct*sa, a*st;
      0,   sa,     ca,    d;
      0,   0,      0,     1];
end
