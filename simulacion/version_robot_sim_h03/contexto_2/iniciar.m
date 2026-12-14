% INICIAR  Agrega todas las carpetas del proyecto al path de MATLAB.
%   Ejecutar UNA vez desde la carpeta raiz (robot_movil_4gdl).
raiz = fileparts(mfilename('fullpath'));
addpath(genpath(raiz));
fprintf('Rutas agregadas desde: %s\n', raiz);
