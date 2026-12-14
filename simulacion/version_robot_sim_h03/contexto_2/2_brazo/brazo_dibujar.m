function brazo_dibujar(q, A, Tw, color)
% Dibuja el brazo en 3D. Tw (4x4) transforma del marco de la base del brazo al
% marco donde se dibuja (por defecto, identidad).
if nargin < 3 || isempty(Tw), Tw = eye(4); end
if nargin < 4, color = [0.8 0.2 0.1]; end
Pts = brazo_puntos(q, A);
W = Tw(1:3,1:3)*Pts + Tw(1:3,4);
plot3(W(1,:), W(2,:), W(3,:), '-o', 'Color', color, 'LineWidth', 2.5, 'MarkerSize', 5, 'MarkerFaceColor', color);
hold on; plot3(W(1,end), W(2,end), W(3,end), 's', 'Color', 'k', 'MarkerSize', 7, 'MarkerFaceColor', 'y');
end
