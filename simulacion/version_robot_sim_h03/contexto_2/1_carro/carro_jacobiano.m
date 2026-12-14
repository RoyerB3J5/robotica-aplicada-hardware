function [Jpose, Jvel] = carro_jacobiano(th, C)
% CINEMATICA DIFERENCIAL del carro.
%   Jvel  (2x2): [v; om]        = Jvel  * [wL; wR]
%   Jpose (3x2): [xp; yp; thp]  = Jpose * [wL; wR]
Jvel = [ C.r/2,           C.r/2;
        -C.r/(C.chi*C.B), C.r/(C.chi*C.B)];
Jpose = [cos(th)*Jvel(1,:);
         sin(th)*Jvel(1,:);
         Jvel(2,:)];
end
