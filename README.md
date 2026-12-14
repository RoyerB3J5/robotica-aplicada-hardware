# Entrega de trabajo: Raspberry Pi y ESP32

**Para comenzar:** [guía de conexión, Wi-Fi e instalación de hardware](documentacion/GUIA_RASPBERRY_HARDWARE.md). Incluye preparación de Ubuntu, ROS 2, LiDAR y diagnóstico ESP32 después de reinstalar la Raspberry.

Esta copia para GitHub conserva el código, documentos, referencias y registros disponibles en la entrega; omite directorios locales de compilación `build`, `install` y `log` de ROS, cachés de Python, archivos de entorno y tuberías temporales. Es necesario reconstruir los componentes ROS cuando corresponda. No incluye credenciales de redes.

Instantánea de los archivos del proyecto. Es una base para completar el robot y preparar ensayos; **no es un sistema completo listo para mover actuadores**. Las copias son independientes de los originales: las modificaciones posteriores no se sincronizan.

## Estructura

```text
esp32/
  firmware/esp32_diagnostico/   Sketch 0.2.0 de diagnóstico y cabeceras
  firmware_preparacion/        Variante con cabeceras de control incluidas, sin actuación
  control_preparatorio/         Cálculos PI y servo aislados, sin GPIO ni PWM
raspberry/
  puente_diagnostico.py         Puente ROS 2 del diagnóstico 0.2.0
  modo_hardware/                Panel de diagnóstico PyQt5 y lanzamiento RA1
  calculos_preparatorios/       Trayectoria quíntica y cinemática ideal
documentacion/                  Planes, contratos y hoja de datos pendientes
referencias/
  codigos_esp32_raspberry/      Código previo del equipo; NO copiar sus pines
  contexto_3/                   Documentación y esquemático de referencia
  esp32_banco/                  Banco RA1 anterior y su registro
simulacion/version_robot_sim_h03/  Copia de la versión de misión con bordes
```

Los documentos históricos conservan sus enlaces y rutas originales, que pueden no funcionar dentro de esta carpeta reorganizada. Consultar también los originales en `~/proyecto_ra/documentacion/` y las guías incluidas junto a cada componente. El lanzamiento `raspberry/modo_hardware/banco.launch.py` y sus instrucciones corresponden al banco RA1 y a las rutas originales de `~/pruebas_hardware`; no arranca automáticamente el diagnóstico 0.2.0 de esta entrega.

## Estado de cada parte

1. **ESP32 diagnóstico:** probado por el usuario con la Raspberry. Lee canales seleccionados y mantiene la actuación deshabilitada; la conexión y calibración de cada sensor están pendientes. No habilitar potencia de actuadores durante el diagnóstico. El puente asociado está en `raspberry/puente_diagnostico.py`. Para cargar y probar usar las instrucciones originales de `~/proyecto_ra/pruebas_hardware/esp32_diagnostico/README.md`; no flashear el código de referencia anterior.
2. **Cálculos de PI y servo:** pruebas matemáticas locales; todavía no integrados en el sketch. No controlan motores ni el PCA9685. Sin ganancias, configuración, seguridad y validación física no habilitan el robot.
3. **Raspberry:** el panel de diagnóstico puede observar el D500 y el enlace RA1; en modo DIAG muestra los mensajes de estado, encoders e IMU crudos y potenciómetros si se seleccionaron. En ese modo se probó presentación, pérdida y caducidad sin hardware; falta validarlo en la Raspberry. Los controles de misión y manual aparecen deshabilitados. El driver LiDAR y la instalación ROS de la Raspberry no están incluidos aquí.
4. **Simulación:** el punto de entrada previsto es `simulacion/version_robot_sim_h03/robot_sim/iniciar_mision_visual_bordes.sh`. Requiere ROS 2 Humble, CoppeliaSim y pantalla, entre otros componentes descritos en `documentacion/ENTREGA_SIMULACION_ROS2.md`. La copia incluye los registros. La misión terminada con bordes y la revisión visual del panel con pestañas se hicieron en sesiones diferentes; no se afirma una misión completa registrada con la composición final del panel.

## Panel del robot

El panel PyQt5 completo de misión y control manual de la simulación es una referencia para el panel final. El panel físico actual es otro programa más simple, de diagnóstico y sin movimiento. Conectar el panel completo a los temas, estados, límites, permisos y controladores reales sigue pendiente. Ninguna prueba de simulación confirma el funcionamiento físico.

La guía [TRASPASO](TRASPASO.md) describe las pruebas, comandos y pendientes de esta copia.

## Para completar la integración

Consultar `documentacion/ARQUITECTURA_HARDWARE_Y_CONTRATOS.md`, `CONTRATO_RASPBERRY_ESP32.md`, `PLAN_INTEGRACION_HARDWARE.md` y `configuracion_robot/README.md`. Faltan contrato de actuación y rearme, parada física, fuentes y capacidad de retención del brazo, calibraciones y límites, control de servos, integración PI, EKF/LQR y percepción real. Probar cada sensor y actuador por separado antes de integrar la misión. Referencias de brazo sin realimentación externa no son mediciones de posición.
