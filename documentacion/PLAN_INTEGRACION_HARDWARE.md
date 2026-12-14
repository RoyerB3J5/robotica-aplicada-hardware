# Plan de integración de hardware | Robótica Aplicada

**Objetivo de la presentación:** demostrar el LiDAR real y el enlace Raspberry Pi ↔ ESP32 con evidencia de banco. No declarar validado el robot completo si no hay chasis, actuadores o realimentación disponibles.

**Equipo actual:** Raspberry Pi con ROS 2, LiDAR D500 y ESP32 sin firmware cargado. Sin motores, servos, encoders ni IMU disponibles para estas pruebas. Royer: ROS 2, percepción, panel y puente. Mauri: firmware definitivo y lazos locales del ESP32. Mantener intactos el paper y el lanzador de simulación.

[Arquitectura, pines, contratos y estado vigente](ARQUITECTURA_HARDWARE_Y_CONTRATOS.md)

## 1. LiDAR real | adquisición comprobada
- [x] El D500 publicó `/scan` real en la Raspberry y se guardaron tres casos de estación: `esquina_inicial`, `esquina_desplazada` y `esquina_vista_parcial`.
- [x] La comprobación en banco estimó 4,83 cm de cambio lateral frente a 5 cm medidos. La grabación parcial conservó el frente cuando se perdió el lateral.
- [x] Ejecutar el detector de atraque actual con los tres bags. Bloqueó las 449 ventanas de vista parcial y también las dos vistas completas. [Registro del ensayo](../pruebas_hardware/estacion/RESULTADO_DETECTOR_D500.md)
- [ ] Validar que el detector para hardware estima el frente de forma fiable y distingue la referencia lateral disponible de la vista parcial.

## 2. Raspberry ↔ ESP32 por USB | banco comprobado
- [x] Identificar el chip ESP32-S3 y el puerto USB en la Raspberry. Royer informó que `/scan` siguió funcionando durante el ensayo. Queda por anotar el modelo completo de la placa.
- [x] Mauri sigue pendiente de entregar firmware y contrato, según lo informado por Royer. Se usa RA1 como protocolo provisional de banco.
- [x] Implementar sketch de banco y puente ROS 2 con identificación, ACK, latido y caducidad. El estado deja sensores como no disponibles y mantiene deshabilitados automático y movimiento.
- [x] Verificar el puente en Humble con el sketch ejecutado en un pseudoterminal. Pasaron conexión, ACK, caducidad, pérdida de puerto y reconexión sin repetir la consigna. La prueba local usó un bag histórico para /scan.
- [x] Probar en la Raspberry con la placa flasheada. Se confirmaron conexión, ACK, caducidad, desconexión y reconexión sin rearme. Royer informó que el D500 siguió publicando.
- [x] Guardar comando de arranque y registro de la evidencia compartida de la placa real, con puerto, secuencias, pérdida y reconexión. Queda por completar el modelo de placa y las opciones y versión de flasheo.

[Comandos y evidencia del enlace de banco](../pruebas_hardware/esp32_banco/README.md) · [Registro de la placa real](../pruebas_hardware/esp32_banco/REGISTRO_PLACA_2026-12-12.md)

**Criterio de cierre:** el LiDAR real sigue operativo; la placa real responde; al perder comunicación, ROS 2 indica enlace perdido y no habilita movimiento. Si solo pasó con emulador, marcar la placa como pendiente.

## 3. ROS 2 en hardware | después del enlace
- [x] Preparar el arranque separado de diagnóstico y el panel que recibe el LiDAR y el estado RA1, con el movimiento deshabilitado.
- [x] Confirmar en la Raspberry que el panel recibe el D500 en vivo y refleja la pérdida y recuperación del ESP32, según la prueba comunicada por Royer. [Procedimiento de la prueba](../pruebas_hardware/modo_hardware/README.md)
- [ ] Mantener lanzamientos separados. Reutilizar misión, panel y lógica de referencias donde el contrato coincida. Cambiar el adaptador de simulación por el puente al ESP32 y los controladores reales. Revisar temas, tipos, unidades, orden y nombres de articulaciones, marcos, reloj y caducidad.
- [x] Mostrar LiDAR y enlace reales y «sin medición» para ruedas, odometría y articulaciones. El panel de banco mantiene deshabilitados el movimiento y el automático.
- [ ] **Gemelo digital:** preparar la visualización desde ahora. Solo afirmar seguimiento de base y brazo cuando reciba odometría y posiciones articulares reales. Un modelo con LiDAR en vivo o con bolsas reproducidas no demuestra sincronización del robot completo.

- [ ] Integrar el flujo de control objetivo. Seguimiento LQR y estimación EKF en la Raspberry, y PI por rueda en el ESP32. La actualización registrada del 13 de diciembre prevé trayectoria de brazo sin realimentación externa de posición. Reconciliar esa decisión con el diagrama anterior de PD y los sensores instalados.

[Borrador del contrato Raspberry Pi ↔ ESP32-S3](CONTRATO_RASPBERRY_ESP32.md)

## 4. Robot ensamblado | diferido
- Royer confirmó la batería LiPo 3S de 11,1 V nominal del esquemático para el hardware.
- La vía medida del chasis físico es de 325 mm (`0.325 m`), confirmada por Royer. El CAD descrito en el paper indica 359 mm. La simulación Lua de la misión con bordes empleó 195,6 mm y el modelo provisional de base y MATLAB emplearon 165 mm.
- [ ] Verificar alimentación, cableado, parada física independiente y montaje.
- [ ] Confirmar signos, ceros y límites; probar una rueda con la base asegurada y una articulación sin carga, con el equipo. Después pasar a control manual del conjunto.
- [ ] Validar la realimentación, la parada, el atraque y finalmente la misión A→B. No extrapolar la coordinación cinemática de la simulación a un PID articular físico validado.

## Prompt listo para Codex

```text
Trabaja en el proyecto PROYECTO_ROBOTICA_APLICADA (~/proyecto_ra en WSL). Lee
documentacion/PLAN_INTEGRACION_HARDWARE.md, documentacion/Planning_proyecto_robotica.md
y los últimos registros de hardware. Implementa solo el punto 2: enlace de banco
Raspberry Pi con ROS 2 Humble ↔ ESP32 por USB. El D500 y /scan real ya se
comprobaron; no repitas el punto 1, salvo verificar que /scan coexiste con el enlace.

Primero revisa qué puente y firmware existen, confirma con la placa el modelo y el
puerto y no inventes pines. Si hay firmware de Mauri y protocolo comprobables,
adapta el puente; si no, deja un firmware de banco aislado, sin PWM ni salidas a
actuadores, y documenta su protocolo como provisional. No toques el paper ni el
lanzador de CoppeliaSim; no implementes PID, no habilites automático ni publiques
mediciones ficticias como reales.

Dame los comandos separados por WSL y Raspberry, y dime cuándo debo conectar o
flashear la placa. Verifica y registra: conexión, consigna de prueba con confirmación,
desconexión/caducidad, reconexión sin rearme y coexistencia de /scan. Si no puedes
hacer una prueba física, identifica exactamente qué se probó con emulador y qué
queda pendiente. Detente al cerrar el punto 2.
```
