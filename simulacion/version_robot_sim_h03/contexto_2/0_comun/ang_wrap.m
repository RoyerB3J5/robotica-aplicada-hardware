function a = ang_wrap(a)
% Lleva angulos a (-pi, pi]
a = atan2(sin(a), cos(a));
end
