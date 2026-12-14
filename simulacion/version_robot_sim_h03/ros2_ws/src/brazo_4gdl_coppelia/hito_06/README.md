# Hito 03 · Paso 6: panel y registro

El panel de misión y rosbag trabajan con el escenario provisional del Hito 03. Se requiere ROS 2 Humble y CoppeliaSim configurados en Ubuntu. La validación visual y las pruebas finales de fallo quedan para el cierre del hito.

## Inicio

Desde la raíz del proyecto, con CoppeliaSim cerrado, inicia cada comando en una terminal Ubuntu distinta. Mantén las terminales abiertas:

**1. Simulador de misión**

```bash
cd /home/royerbj/proyecto_ra
export RA_MISION_H03=1
bash ros2_ws/src/brazo_4gdl_coppelia/hito_03/ejecutar_pinza.sh A
```

**2. Árbitro, navegador y coordinador**

```bash
cd /home/royerbj/proyecto_ra
bash ros2_ws/src/brazo_4gdl_coppelia/hito_05/ejecutar_mision.sh
```

**3. Panel**

```bash
cd /home/royerbj/proyecto_ra
bash ros2_ws/src/brazo_4gdl_coppelia/hito_06/ejecutar_panel.sh
```

**4. Registro antes de iniciar la misión**

```bash
cd /home/royerbj/proyecto_ra
bash ros2_ws/src/brazo_4gdl_coppelia/hito_06/grabar_ensayo.sh
```

El registrador muestra la ruta de una carpeta nueva bajo `registros_hito_03`. Espera a que los componentes estén activos y revisa la escena inicial. En el panel, solicita **AUTO**, comprueba que el estado mostrado cambie a `AUTO` con datos recientes y pulsa **Iniciar misión**. El panel muestra la fase, subfase y motivo comunicados por el coordinador; una solicitud no equivale a una confirmación.

Para control manual, usa **PARAR** y espera reposo antes de solicitar **MANUAL**. El botón **PARAR** envía parada al árbitro y al coordinador; la barra espaciadora también la solicita. Al perder foco se suelta el mando de la base manual. Cerrar el panel en modo misión envía cero al canal manual; la misión automática puede continuar, por lo que usa **PARAR** si deseas detenerla.

**Solicitar reinicio** no restaura la escena. Para un ensayo nuevo, detén la misión, cierra y vuelve a iniciar la escena y el coordinador, y comprueba que robot y tubo vuelvan a la condición inicial. Después selecciona el modo e inicia expresamente. El panel y el registrador pueden mantenerse abiertos si reciben los nuevos estados.

## Cierre e inspección del registro

Pulsa Ctrl-C en la terminal del registrador y espera a que indique que terminó; así se escriben los metadatos del bag. `configuracion.txt` contiene fecha, dominio ROS, hashes de los archivos principales y campos que debes completar con condición inicial, resultado y ubicación del vídeo si existe.

Para inspeccionar un bag sustituye la ruta por la impresa al iniciar:

```bash
source /opt/ros/humble/setup.bash
ros2 bag info /ruta/del/ensayo/bag
```

El registro incluye consignas manuales, automáticas y autorizadas, odometría, escaneo, estados articulares y de pinza/tubo, referencias, órdenes y estados de modo, navegación y misión. Usa el reloj de sistema de rosbag; `/ra_sim/sim_time` queda registrado por separado. ROS descubre los tópicos mientras aparecen y negocia QoS automáticamente. Un tópico sin publicador o sin mensajes durante el ensayo puede estar ausente o tener cero mensajes: revisa `ros2 bag info` antes de usar la evidencia. El ensayo sintético de este paso verificó la lectura de escaneo, odometría y estado de misión; la cobertura de todos los tópicos con la escena completa se comprobará en el cierre.

El panel histórico sigue disponible mediante los lanzadores anteriores sin `RA_MISION_H03`. En una misión, usa los cuatro comandos de arriba para que simulador, panel y árbitro compartan los canales esperados. El arbitraje es de simulación, no constituye seguridad física ni autenticación de fuentes ROS.
