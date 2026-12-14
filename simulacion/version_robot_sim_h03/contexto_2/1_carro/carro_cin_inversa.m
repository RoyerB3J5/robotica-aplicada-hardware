function [wL, wR] = carro_cin_inversa(v, om, C)
% CINEMATICA INVERSA: (v, om) deseados -> velocidades de rueda [rad/s].
vL = v - C.chi*C.B*om/2;
vR = v + C.chi*C.B*om/2;
wL = vL/C.r;  wR = vR/C.r;
end
