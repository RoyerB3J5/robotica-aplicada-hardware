% EJECUTAR_TODO  Corre las 3 etapas en orden: carro -> brazo -> integracion.
%   Cada script imprime sus verificaciones (assert) y genera sus figuras.
%   Si algun assert falla, el script se detiene indicando que no se cumple.
iniciar;
MANTENER_FIGS = true;   % no cerrar figuras ni limpiar consola entre etapas
etapas = {'carro_1_geometria_cinematica', 'carro_2_dinamica', 'carro_3_trayectoria', ...
          'brazo_1_geometria_cinematica', 'brazo_2_dinamica', 'brazo_3_trayectoria', ...
          'robot_1_integracion', 'robot_2_mision'};
for i = 1:numel(etapas)
    fprintf('\n\n############  %s  ############\n', etapas{i});
    run(etapas{i});
end
fprintf('\n\n===== TODAS LAS ETAPAS TERMINARON SIN ERRORES =====\n');
