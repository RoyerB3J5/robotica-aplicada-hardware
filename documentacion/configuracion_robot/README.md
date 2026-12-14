# Hoja de datos del robot para puesta en marcha

`levantamiento.json` reúne lo comunicado y deja `null` donde aún falta medir o verificar. Es documentación editable: no la leen el puente, el firmware ni el PI y no habilita el robot. No es una lista exhaustiva de condiciones de seguridad ni una validación del montaje.

- **Encoders:** identificar A/B y signo al mover a mano cada rueda hacia delante; medir los cambios de conteo del diagnóstico x4 durante una vuelta completa de rueda. Repetir para cada rueda. Si sus cuentas difieren, registrar cada valor por separado antes de usarlo.
- **Radio:** medir desde el eje al suelo con la rueda instalada y con la carga prevista. El rango de diámetro 60–80 mm no es una calibración.
- **Servos:** anotar modelo exacto y canal PCA9685; medir y acordar ceros, sentidos, límites mecánicos y pulsos por canal con potencia controlada y brazo sin carga. No suponer que 20 kg·cm identifica el modelo ni el rango de pulsos. La posición inicial real no se conoce sin sensor: definir un procedimiento mecánico de referencia supervisado.
- Royer confirma que los cuatro servos articulares son DSSERVO DS3218 de 180°. Confirmar si han sido modificados. La ficha declara 500–2500 µs y centro 1500 µs; los límites del mecanismo deben determinarse por separado. [Ficha del fabricante](https://www.dsservo.com/d_file/DS3218%20datasheet.pdf).
- **Parada:** la lista pide cortar potencia de motores y servos, pero eso puede dejar caer el brazo. Acordar retención mecánica o solución de freno adecuada y verificar las ramas afectadas. Ningún algoritmo puede garantizar que un servo mantenga posición si se le corta alimentación o pierde capacidad de sostener carga.
- **Conflictos:** la lista menciona DevKitC y ESP32-S3-CAM, y opciones de drivers diferentes; confirmar el montaje físico. El esquema muestra potenciómetros, mientras la decisión comunicada es trayectoria sin realimentación externa: no asumir que estén instalados ni usar sus lecturas como requisito. Si se instalan, decidir si se emplean para supervisión.

El protocolo y las calibraciones de actuación se completarán después de recoger estos datos. Mantener potencia de actuadores desconectada para diagnóstico. Para la lista detallada de sensores y prueba por separado ver `../esp32_diagnostico/README.md`.
