function brazo_dibujar_plano(q, A, color)
% Dibuja el brazo proyectado en el plano (r,z) del giro de cintura.
% r se mide con signo a lo largo de la direccion definida por q1.
Pts = brazo_puntos(q, A);
dir = [cos(q(1)); sin(q(1))];
rr = dir'*Pts(1:2,:);
plot(rr, Pts(3,:), '-o', 'Color', color, 'LineWidth', 2, 'MarkerSize', 4); hold on;
end
