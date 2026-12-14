function qb = robot_pose_base(p_obj, th, P)
% Pose de la base [x;y;th] para que el objeto (punto del mundo) quede a la
% distancia de parada E.d_stand delante de la base del brazo, con el rumbo th.
c = cos(th); s = sin(th);
base_brazo = p_obj(1:2) - P.E.d_stand*[c; s];
qb = [base_brazo - [c -s; s c]*[P.M.x; P.M.y]; th];
end
