function carro_dibujar(pose, C, color)
% Dibuja el carro en vista superior (chasis + 4 ruedas + flecha de rumbo).
if nargin < 3, color = [0 0.3 0.8]; end
x = pose(1); y = pose(2); th = pose(3);
R = [cos(th) -sin(th); sin(th) cos(th)];
chasis = [ C.L/2  C.W/2; -C.L/2  C.W/2; -C.L/2 -C.W/2;  C.L/2 -C.W/2;  C.L/2  C.W/2]';
p = R*chasis + [x; y];
plot(p(1,:), p(2,:), '-', 'Color', color, 'LineWidth', 1.5); hold on;
for sx = [-1 1]
    for sy = [-1 1]
        cx = sx*C.Lb/2; cy = sy*C.B/2;
        rueda = [cx-C.r cy-C.ww/2; cx+C.r cy-C.ww/2; cx+C.r cy+C.ww/2; cx-C.r cy+C.ww/2; cx-C.r cy-C.ww/2]';
        q = R*rueda + [x; y];
        plot(q(1,:), q(2,:), 'k-', 'LineWidth', 1);
    end
end
f = R*[0 C.L/2*0.9; 0 0] + [x; y];
plot(f(1,:), f(2,:), '-', 'Color', color, 'LineWidth', 2);
plot(x, y, '.', 'Color', color, 'MarkerSize', 12);
axis equal; grid on;
end
