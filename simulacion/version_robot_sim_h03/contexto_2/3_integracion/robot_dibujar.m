function robot_dibujar(qb, qa, P)
% Dibuja en 3D el conjunto carro + brazo en el marco del mundo.
C = P.C; M = P.M;
c = cos(qb(3)); s = sin(qb(3));
Rz = [c -s 0; s c 0; 0 0 1]; t0 = [qb(1); qb(2); 0];
tf = @(X) Rz*X + t0;
% chasis (caja)
z0 = 0.015; z1 = C.H;
V = [ C.L/2  C.W/2 z0; -C.L/2  C.W/2 z0; -C.L/2 -C.W/2 z0;  C.L/2 -C.W/2 z0;
      C.L/2  C.W/2 z1; -C.L/2  C.W/2 z1; -C.L/2 -C.W/2 z1;  C.L/2 -C.W/2 z1]';
W = tf(V);
ed = [1 2;2 3;3 4;4 1;5 6;6 7;7 8;8 5;1 5;2 6;3 7;4 8];
for k = 1:size(ed,1)
    plot3(W(1,ed(k,:)), W(2,ed(k,:)), W(3,ed(k,:)), '-', 'Color', [0 0.3 0.8], 'LineWidth', 1.2); hold on;
end
% ruedas (anillos con eje paralelo a y)
a = linspace(0, 2*pi, 24);
for sx = [-1 1]
    for sy = [-1 1]
        ring = [sx*C.Lb/2 + C.r*cos(a); sy*C.B/2*ones(size(a)); C.r + C.r*sin(a)];
        Wr = tf(ring); plot3(Wr(1,:), Wr(2,:), Wr(3,:), 'k-');
    end
end
% rumbo
f = tf([0 C.L/2*1.1; 0 0; C.H*1.02 C.H*1.02]);
plot3(f(1,:), f(2,:), f(3,:), 'g-', 'LineWidth', 2);
% brazo
Tw = [Rz, tf([M.x; M.y; M.z]); 0 0 0 1];
brazo_dibujar(qa, P.A, Tw);
axis equal; grid on; xlabel('x [m]'); ylabel('y [m]'); zlabel('z [m]');
end
