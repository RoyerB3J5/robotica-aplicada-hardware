function dx = carro_dinamica_directa(t, x, tauFun, C)
% DINAMICA DIRECTA: estado x = [X; Y; th; v; om]; pares tau = tauFun(t,x)
% con tau = [tauL; tauR] por rueda. Devuelve dx/dt.
tau = tauFun(t, x);  tauL = tau(1);  tauR = tau(2);
g    = 9.81;
meq  = C.m  + 4*C.Jw/C.r^2;
Ieq  = C.Iz + C.Jw*C.chi^2*C.B^2/C.r^2;
v = x(4);  om = x(5);  th = x(3);
Fres = C.mu_rod*C.m*g*tanh(v/0.02);
Mres = C.mu_lat*C.m*g*(C.Lb/2)*tanh(om/0.10);
dv  = ((2/C.r)*(tauL + tauR) - Fres)/meq;
dom = ((C.B/C.r)*(tauR - tauL) - Mres)/Ieq;
dx  = [v*cos(th); v*sin(th); om; dv; dom];
end
