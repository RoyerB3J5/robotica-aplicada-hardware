# Cierre H03: ensayos aislados

En Ubuntu/WSL con ROS 2 Humble, CoppeliaSim, `xvfb-run` y rosbag2 instalados, ejecutar desde la raíz:

```bash
bash ros2_ws/src/brazo_4gdl_coppelia/hito_07/ensayar.sh todos
```

El conjunto crea cinco procesos de simulación independientes: dos misiones completas desde escena inicial, parada en viaje, parada en manipulación y pausa de simulación en viaje (pérdida de telemetría). Tras una interrupción intenta iniciar otra vez y comprueba que la misión no reanude y que la odometría indique reposo. La pausa utiliza SIGSTOP/SIGCONT sobre el grupo de la simulación; no simula una pérdida selectiva de red. Cada caso también puede ejecutarse por separado con `normal`, `parar_viaje`, `parar_manipulacion` o `pausa` en lugar de `todos`. Se cancela si hay otra instancia de CoppeliaSim o el puerto 23000 está ocupado. Usar un dominio ROS exclusivo (`ROS_DOMAIN_ID`, por defecto 119).

El directorio impreso `REGISTROS` contiene configuración, hashes y, por ensayo, bag cerrado, salida de procesos, estados y odometría inicial/final, tiempo transcurrido y resultado. Se puede indicar un directorio padre como segundo argumento. El verificador abre el bag y exige muestras de señales periódicas; enumera cualquier otra señal registrada sin exigir eventos que podrían no ocurrir. El script detiene el conjunto al primer fallo, que queda registrado. Revisar también visualmente la escena y los logs: el ensayo no sustituye esa revisión.
