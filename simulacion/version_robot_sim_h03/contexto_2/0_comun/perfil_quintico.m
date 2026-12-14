function [s, ds, dds] = perfil_quintico(tau, T)
% Escalado temporal quintico: s(0)=0, s(T)=1 con velocidad y aceleracion nulas
% en los extremos. tau puede ser vector (0..T).
x   = tau(:)/T;
s   = 10*x.^3 - 15*x.^4 + 6*x.^5;
ds  = (30*x.^2 - 60*x.^3 + 30*x.^4)/T;
dds = (60*x - 180*x.^2 + 120*x.^3)/T^2;
end
