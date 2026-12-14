# Panel manual · simulación

La aplicación usa PyQt5 y ROS 2 Humble directamente, exclusivamente con los tópicos `/ra_sim`; no conecta con hardware. Requiere CoppeliaSim 4.7, el plugin simROS2, PyQt5 y un entorno gráfico WSL.

Desde `hito_02/base`, inicie la simulación en una terminal:

```bash
bash ejecutar.sh --visual
```

En otra terminal, desde la misma carpeta, inicie el panel:

```bash
bash panel/ejecutar.sh
```

Ambos usan por defecto `ROS_DOMAIN_ID=83` y `ROS_LOCALHOST_ONLY=1`. El estado conectado exige odometría, estado de las cuatro ruedas y las cuatro articulaciones recibidos recientemente. Si se cierra o pausa el simulador, la conexión se marca como perdida y se cancela el mando. Tras reanudar, suelte el control; el panel envía cero y permite una nueva pulsación. Si la pausa es breve y continúa pulsando, el controlador mantiene el movimiento desarmado hasta recibir cero.

Mantenga presionado avance, retroceso o giro con el ratón o las flechas. Al soltar, perder el foco, perder telemetría o cerrar la ventana se envía cero; el controlador del simulador también detiene los motores si no recibe comandos durante 0,5 s. La barra espaciadora y el botón PARAR envían cero. La pantalla separa las velocidades medidas de las consignas. Las órdenes son velocidades fijas conservadoras, no velocidades de hardware.

Las consignas de las cuatro articulaciones están limitadas a ±1,57 rad y se solicitan de una en una con la base detenida. Se muestran por separado la posición medida y el objetivo aceptado. Mientras alguna articulación no esté estabilizada, se bloquean las órdenes de base. Al pausar se mantienen las posiciones medidas. `JointState` publica las cuatro articulaciones y las ruedas, en mensajes individuales con marcas del simulador. Royer confirmó que probó el movimiento de las cuatro juntas; véase el registro del Hito 03.

El historial muestra velocidad lineal y posición de cintura. El panel guarda un CSV temporal cuyo nombre se muestra en la ventana; contiene consignas y mediciones durante la sesión. Si se necesitan controles automáticos sin ventana visible, desde esta carpeta ejecute `bash verificar.sh`. Esa prueba usa una instancia aislada de CoppeliaSim y el puerto ZMQ local 23000; se niega a ejecutarse si hay otra instancia activa o el puerto está ocupado. El resultado se conserva en `/tmp/ra_panel_verificacion.*`.

Limitaciones: simulación no calibrada físicamente; la detección de desconexión usa antigüedad de las muestras y no identifica la causa. Los comandos ROS carecen de identificación de propietario: no ejecute otros publicadores de movimiento simultáneamente con el panel.

En la prueba integrada se comprobó cintura con consigna +0,35 rad: se observó 0,306 rad mientras aún se movía, y después se ordenó el retorno y se comprobó estabilidad cerca de cero. El 28 de noviembre de 2026, Royer informó que probó el panel y el movimiento funcionó correctamente. No detalló los resultados individuales del teclado.
