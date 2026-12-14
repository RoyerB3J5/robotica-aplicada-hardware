function p_arm = robot_obj_en_brazo(qb, p_mundo, P)
% Punto del mundo -> marco de la base del brazo (ejes alineados con el carro).
c = cos(qb(3)); s = sin(qb(3));
xy = [c s; -s c]*(p_mundo(1:2) - qb(1:2)) - [P.M.x; P.M.y];
p_arm = [xy; p_mundo(3) - P.M.z];
end
