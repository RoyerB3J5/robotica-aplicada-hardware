# Registro de banco ESP32 · 12 de diciembre de 2026

Fuente: salida de la terminal de la Raspberry compartida por Royer durante el ensayo. El puente y el firmware de banco emplearon el protocolo provisional RA1.

- Chip informado por el firmware: `ESP32-S3`.
- Puerto del ESP32: `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5C83119453-if00`, identificado como `ttyACM0` durante el ensayo. El adaptador del LiDAR figuraba como `ttyUSB0`.
- Conexión inicial: evento `enlace_confirmado`, sesión `fd3fa286e54a3de0`, secuencia activa 0.
- Consigna: valor `42` enviado con secuencia `978`, seguido por ACK con la misma secuencia y valor. La secuencia activa pasó por `978` y volvió a `0` con el enlace conectado.
- Desconexión USB: `enlace_perdido` con motivo `error_puerto`, sesión y consigna confirmada vacías.
- Reconexión: `enlace_confirmado` con sesión nueva `d838f3e7fbc35c57`, secuencia activa 0 y consigna confirmada vacía.
- Una orden con la sesión anterior produjo `consigna_rechazada_sesion_o_enlace`.
- Nueva orden tras reconexión: Royer envió `-42` con la nueva sesión. La salida del puente mostró `consigna_confirmada` con secuencia `694` y valor `-42`, además de `secuencia_activa: 0`. El puente solo rellena la confirmación al procesar el ACK coincidente.
- Royer informó que la terminal de `/scan` siguió funcionando durante el ensayo. La salida de frecuencia del LiDAR no se adjuntó a este registro, por lo que no se cuantificó la continuidad durante el corte.
- Todos los estados registrados mostraron `automatico_habilitado: false`, `movimiento_habilitado: false` y sensores no disponibles.

El criterio funcional de banco del punto 2 queda cumplido con la observación de `/scan` comunicada por Royer. Para completar la trazabilidad quedan por registrar el modelo exacto de la placa y la versión, perfil y opciones del core Arduino-ESP32 utilizados al flashear. El chip informado no identifica por sí solo el modelo completo de la placa. El procedimiento y el protocolo están en el [README](README.md).