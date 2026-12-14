# Hito 03 — Pinza y tubo en simulación

El banco es exclusivamente virtual. La pinza usa órdenes de abrir/cerrar, con una sujeción simplificada por evento; no valida fuerza ni contacto reales.

Para alinear automáticamente el brazo con el tubo desde la pose actual del chasis, detén la base, deja la pinza abierta y el tubo libre, y pulsa **Preparar toma** en el panel. Espera el estado `listo`; después pulsa **Cerrar** y confirma `cerrada · sujeto`. La preparación usa cinemática inversa y no mueve la base: si el tubo está fuera del alcance, acerca el carro manualmente y vuelve a pulsar. El contacto geométrico entre dedos y tubo se simplifica; la verificación final de captura por posición/orientación sigue activa.

Con CoppeliaSim cerrado, en una terminal:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_03
bash ejecutar_pinza.sh A
```

En otra terminal:

```bash
cd /home/royerbj/proyecto_ra/ros2_ws/src/brazo_4gdl_coppelia/hito_03
bash panel_pinza.sh
```

Para preparar el ensayo local de entrega, reiniciar ambos programas y cambiar `A` por `B`. Esto no demuestra una navegación de A a B. Las consignas articulares, la secuencia de ensayo, las limitaciones, las pruebas realizadas y la validación visual pendiente están en [Hito 03, paso 3](../../../../documentacion/Hito_03_Paso_3.md).

`bash visualizar.sh viaje` abre un banco geométrico estático diferente, con un tubo marcador; no es la escena dinámica de la pinza.
