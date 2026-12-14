function [v, om] = carro_cin_directa(wL, wR, C)
% CINEMATICA DIRECTA del carro 4WD skid-steering (modelo de centros
% instantaneos de rotacion, ICR).
%   Entradas: wL, wR = velocidad angular de las ruedas izquierdas / derechas [rad/s]
%   Salidas : v = velocidad lineal [m/s], om = velocidad angular [rad/s]
%   Con chi = 1 se reduce al modelo diferencial ideal.
vL = C.r*wL;  vR = C.r*wR;
v  = (vL + vR)/2;
om = (vR - vL)/(C.chi*C.B);
end
