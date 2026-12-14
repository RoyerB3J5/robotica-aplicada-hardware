# Estado de hardware y próximos pasos

Actualización del 7 de diciembre de 2026. Este registro recoge lo informado por Royer y las comprobaciones de la conversación. Las dimensiones y componentes previstos en el paper son datos de diseño hasta verificarse en banco. Los planes relacionados son [plan general](Planning_proyecto_robotica.md), [ensayos del equipo](../contexto_2/PLAN_AVANCE.md) y [contraste del paper](Revision_paper_2026-12-04.md).

## Punto de partida

- Royer dispone de una Raspberry Pi y un LiDAR D500 con sensor STL-19P. El modelo exacto de la Raspberry y el adaptador y cables del LiDAR están por confirmar. La Pi 4B y el resto de componentes que describe el paper son la configuración propuesta.
- Royer considera culminado el Hito 03 como base para continuar. La [versión integrada de simulación](../version_robot_sim_h03/robot_sim/ESTADO_H03_EXPERIMENTAL.md) cuenta con una misión A→B que Royer observó funcionar y un registro anterior hasta `FINALIZADO,entregado`. Las verificaciones de repetibilidad y fallos que permanecen en los registros no se convierten en pruebas físicas.
- No se ha obtenido todavía acceso SSH autenticado, comprobado ROS 2 en la Raspberry ni registrado un escaneo del LiDAR físico. Tampoco hay evidencia de prueba física de motores, brazo, encoders, IMU o ESP32 en esta conversación.

## Acceso a Raspberry y microSD

La Raspberry original se conectó por Ethernet al router. El router mostró `SCARA-ARCAM`, LAN3, en `192.168.18.208`. Desde Ubuntu WSL se obtuvo respuesta al ping y el puerto 22 estaba abierto. Esa dirección era válida en ese momento y puede cambiar.

La partición de arranque de la microSD mostró `Raspberry Pi reference 2026-10-06`, generada con pi-gen, lo que identifica una imagen de la familia Raspberry Pi OS. Royer identificó el usuario anterior como `scara_arcam`, pero no recordaba la contraseña. Una prueba SSH con autenticación por clave llegó al equipo y respondió `Permission denied (publickey,password)`: rechazó la clave ofrecida. No se probó una contraseña válida. No se registran contraseñas ni claves privadas en este documento.

Windows detectó una unidad USB de 62.534.975.488 bytes como disco 1, con una partición FAT32 y otra que Windows mostraba como desconocida. La primera se leyó desde WSL como `/mnt/e`; las identidades y letras de disco pueden cambiar al volver a conectar. El disco interno figuraba como disco 0. Estos números sirven solo para contextualizar la observación y no deben utilizarse para seleccionar una unidad futura sin volver a identificarla.

Royer autorizó empezar desde cero en la tarjeta. Se propuso Ubuntu Server 22.04 LTS de 64 bits para trabajar con ROS 2 Humble en la arquitectura del proyecto. No se confirmó qué imagen llegó a seleccionarse o grabarse. Raspberry Pi Imager informó `Media error detected. The storage device may be damaged or counterfeit` durante la escritura, incluso tras probar otro puerto. No hay evidencia de una escritura y verificación exitosas, ni de que el sistema anterior permanezca intacto tras los intentos. No está confirmado si se ha probado otra tarjeta o lector. El error puede deberse a la tarjeta, lector o conexión y no demuestra por sí solo que la tarjeta sea falsa o que una pieza concreta haya fallado.

## Continuación inmediata

1. Preguntar qué tarjeta y lector se usaron en el último intento, si se dispone de otra microSD o lector y, si se recuerda, en qué porcentaje falló. Para aislar el problema, probar la misma tarjeta con otro lector o una tarjeta diferente con el lector actual. Comprobar la pestaña `LOCK` si se usa adaptador SD. No realizar reparaciones destructivas sobre la unidad interna; identificar siempre la tarjeta por capacidad y dispositivo antes de escribir.
2. Preparar la microSD elegida desde Raspberry Pi Imager, elegir el modelo real de placa y una imagen compatible con el entorno ROS acordado, configurar un usuario y contraseña nuevos y habilitar SSH. La autorización para borrar la tarjeta anterior no demuestra que exista copia de su contenido. Esperar a que escritura y verificación terminen correctamente.
3. Arrancar la Raspberry por Ethernet, identificar la nueva IP en el router y acceder por SSH. Tras reinstalar, una clave de host SSH distinta es esperable; verificar que la dirección corresponde a la Raspberry antes de resolver el aviso de clave cambiada. No pedir ni guardar la contraseña en el chat.
4. Registrar mediante comprobaciones en la Raspberry su modelo, sistema, arquitectura, estado de red y distribución ROS instalada. Confirmar compatibilidad antes de instalar dependencias o trasladar código de simulación.

## LiDAR y electrónica pendientes

1. **LiDAR D500, ELE-08.** Confirmar kit, adaptador y conexión, detectar el dispositivo, elegir y verificar un controlador compatible con STL-19P y publicar un `LaserScan`. Registrar frecuencia, continuidad y mediciones frente a una pared a 0,5 y 1 m, con referencia independiente y rosbag. El plan propone ±10 mm; la ficha del fabricante citada durante la conversación indica ±20 mm a 1 m bajo sus condiciones. Registrar ambos, el método y las condiciones antes de valorar el resultado.
2. **Detección de estación.** Con sensor fijo y poses conocidas, grabar el tablero y una esquina, incluidos casos de visibilidad parcial. Evaluar distancia normal, orientación y desplazamiento lateral. Una recta sin extremos o referencia lateral no determina por sí sola ese último desplazamiento.
3. **Raspberry–ESP32 e instrumentación.** Acordar con Mauri protocolo UART, unidades, frecuencia, secuencia, integridad y caducidad. Probar el puente con un emulador si el firmware no está disponible. Confirmar disponibilidad y conexión de ESP32-S3, MPU6050 y encoders antes de pruebas de banco.
4. **Control y ensamble.** Validar alimentación y protecciones según los planes del equipo; comprobar una rueda y una articulación, sus sentidos, límites y sensores. Verificar si existen cuatro canales de motor independientes o dos por lado, y calibrar encoders, lazos y odometría con mediciones independientes.
5. **Integración física.** Medir geometría y montaje reales, verificar agarre y retención con tubos de prueba, y comparar recorridos con y sin atraque de acuerdo con un protocolo del equipo. Conservar resultados y limitaciones de cada fase por separado.

## Referencias de la simulación

La variante activa de `robot_sim` usa movimiento y sujeción cinemáticos. Publica `/joint_states` mediante un adaptador ROS con nombres `robot_sim_q1` a `robot_sim_q4`; su prueba aislada registró mensajes, pero no se repitió un ciclo completo con el adaptador. El URDF anterior usa nombres y convenciones distintas. El estado de cada ensayo y sus limitaciones están en [ESTADO_H03_EXPERIMENTAL.md](../version_robot_sim_h03/robot_sim/ESTADO_H03_EXPERIMENTAL.md).
