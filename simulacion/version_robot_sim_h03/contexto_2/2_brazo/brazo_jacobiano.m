function [J, Jv] = brazo_jacobiano(q, A)
% CINEMATICA DIFERENCIAL: Jacobiano analitico del brazo.
%   J  (4x4): [vx; vy; vz; dphi] = J * dq   (velocidad de la punta + cabeceo)
%   Jv (3x4): parte de velocidad lineal.
c1 = cos(q(1)); s1 = sin(q(1));
q2 = q(2); q23 = q(2)+q(3); q234 = q(2)+q(3)+q(4);
r  = A.L2*cos(q2) + A.L3*cos(q23) + A.L4*cos(q234);
dr2 = -(A.L2*sin(q2) + A.L3*sin(q23) + A.L4*sin(q234));
dr3 = -(A.L3*sin(q23) + A.L4*sin(q234));
dr4 = -(A.L4*sin(q234));
dz2 = r;
dz3 = A.L3*cos(q23) + A.L4*cos(q234);
dz4 = A.L4*cos(q234);
Jv = [-r*s1, dr2*c1, dr3*c1, dr4*c1;
       r*c1, dr2*s1, dr3*s1, dr4*s1;
       0,    dz2,    dz3,    dz4];
J = [Jv; 0 1 1 1];
end
