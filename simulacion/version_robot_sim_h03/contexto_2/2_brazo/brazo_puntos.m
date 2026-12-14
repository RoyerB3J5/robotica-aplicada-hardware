function Pts = brazo_puntos(q, A)
% Puntos clave del brazo (3x5): base, hombro, codo, muneca, punta (marco base).
[~, ~, T] = brazo_cin_directa(q, A);
Pts = zeros(3,5);
Pts(:,1) = [0;0;0];
for k = 2:5, Pts(:,k) = T(1:3,4,k); end
end
