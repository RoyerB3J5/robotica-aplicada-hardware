function [tauL, tauR] = carro_dinamica_inversa(v, om, dv, dom, C)
% DINAMICA INVERSA del carro: (v, om, dv, dom) -> pares por rueda [N m].
%   Modelo reducido (Newton-Euler) con inercias equivalentes:
%     meq*dv  = (2/r)(tauL+tauR) - Fres
%     Ieq*dom = (B/r)(tauR-tauL) - Mres
%   Fres: resistencia a rodadura;  Mres: momento resistente por deslizamiento
%   lateral (modelo de friccion de Coulomb suavizado con tanh).
g    = 9.81;
meq  = C.m  + 4*C.Jw/C.r^2;
Ieq  = C.Iz + C.Jw*C.chi^2*C.B^2/C.r^2;
Fres = C.mu_rod*C.m*g*tanh(v/0.02);
Mres = C.mu_lat*C.m*g*(C.Lb/2)*tanh(om/0.10);
S  = (meq*dv  + Fres)*C.r/2;      % tauL + tauR
Df = (Ieq*dom + Mres)*C.r/C.B;    % tauR - tauL
tauR = (S + Df)/2;
tauL = (S - Df)/2;
end
