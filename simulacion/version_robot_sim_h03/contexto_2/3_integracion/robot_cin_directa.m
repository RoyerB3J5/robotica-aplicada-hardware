function [p_mundo, p_carro] = robot_cin_directa(qb, qa, P)
% CINEMATICA DIRECTA del conjunto: pose de la base qb=[x;y;th] y articulaciones qa
% -> posicion de la punta de la pinza en el marco del MUNDO.
p_arm = brazo_cin_directa(qa, P.A);
p_carro = p_arm + [P.M.x; P.M.y; P.M.z];
c = cos(qb(3)); s = sin(qb(3));
p_mundo = [qb(1); qb(2); 0] + [c -s 0; s c 0; 0 0 1]*p_carro;
end
