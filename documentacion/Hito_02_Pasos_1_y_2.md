# Hito 02 · Escena provisional y ensayos de rueda y cintura

**Estado** · El ensayo de cintura, el de rueda suspendida y dos repeticiones de rueda apoyada con un par provisional de 0,12 N·m pasaron en CoppeliaSim Edu 4.7 con Bullet y física activa. Los cuatro contactos con el suelo y la ausencia de contacto del chasis se observaron en las muestras registradas. Con 0,0015 N·m apareció deriva incluso con consigna cero y su causa queda pendiente. El registro completo está en [diagnóstico y evidencia](../ros2_ws/src/brazo_4gdl_coppelia/hito_02/DIAGNOSTICO.md).

## Escena provisional

El generador compone el URDF del brazo instalado en el workspace con un chasis de 0,20 × 0,14 m, cuatro ruedas de radio 0,03 m y un montaje a 0,12 m sobre el plano de referencia del chasis. Al importar se comprueban las ocho juntas móviles y el TCP inicial a 0,5576 m del plano de referencia. La escena añade suelo, dos estaciones y un sensor virtual fijado al chasis. El rayo de comprobación detecta la cara de la estación A a aproximadamente 1 m desde el sensor.

## Resultados

| Ensayo | Referencia | Resultado |
|---|---|---|
| Rueda delantera izquierda suspendida | 0 → +3 → −3 → 0 rad/s | Alcanzó los dos valores y volvió a cero. Pico de par de 0,00150 N·m, igual al límite del ensayo. [Gráfico](evidencias_hito_02/rueda.png) · [CSV](evidencias_hito_02/rueda.csv) |
| Cintura, con el carro sobre el suelo | 0 → +0,55 → −0,55 → 0 rad | Alcanzó los dos ángulos y volvió a cero. Pico de par de 0,02996 N·m. [Gráfico](evidencias_hito_02/brazo.png) · [CSV](evidencias_hito_02/brazo.csv) |

Cada ensayo registró 182 muestras. Los máximos de error en las ventanas finales de cada tramo se redondearon a 0,0000 con una presentación de cuatro decimales. Las curvas muestran el error transitorio cuando cambia la consigna. Al invertir la rueda, por ejemplo, la referencia cambió a −3 rad/s y la medición fue inicialmente −1,17 rad/s antes de estabilizarse.

Se usaron los controladores nativos de velocidad y posición del simulador. El script fija una referencia y registra la posición o velocidad que devuelve la junta tras el paso físico, junto con el par medido. El límite bajo de par de la rueda se eligió para observar la saturación durante la inversión en este banco simplificado.

En las pruebas exploratorias sobre el suelo, la velocidad de una sola rueda cayó durante parte del tramo positivo. Para aislar el lazo se probó primero con el carro suspendido. Después se identificó que las tres ruedas pasivas importadas estaban frenadas y se configuraron en modo libre. Con 0,12 N·m provisional, dos repeticiones apoyadas siguieron las consignas positivas y negativas, y un control con consigna cero se mantuvo estable. Con 0,0015 N·m el modelo derivó incluso con referencia cero, de modo que ese caso queda sin validar. El movimiento coordinado de las cuatro ruedas corresponde al paso 3.

El rayo virtual dirigido verificó la distancia a la estación A y una comprobación negativa para la estación B fuera del haz. La prueba consulta esas estaciones directamente y deja pendiente verificar un escaneo completo, incluyendo oclusiones y obstáculos.

## Repetir en la interfaz de CoppeliaSim

En una terminal de Ubuntu, ejecutar cada ensayo por separado y pulsar **Play** en la ventana del simulador. La simulación se detiene al acabar la secuencia y deja abierta la ventana. Al cerrarla, la terminal muestra la verificación y la ruta del CSV y el gráfico.

```bash
cd /home/royerbj/proyecto_ra
bash ros2_ws/src/brazo_4gdl_coppelia/hito_02/ejecutar_dinamica.sh rueda
```

```bash
bash ros2_ws/src/brazo_4gdl_coppelia/hito_02/ejecutar_dinamica.sh brazo
```

Para la ejecución automática añadir `--verificar` al comando. Este modo usa `xvfb-run` y ambos modos requieren Matplotlib para producir el gráfico. El mando integrado de ROS 2 y el panel manual corresponden a los pasos 3 y 4 del hito.
