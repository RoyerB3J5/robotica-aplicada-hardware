# Diagnóstico del hito 02

Ejecutar desde WSL, con CoppeliaSim 4.7.0 rev. 4 y Xvfb:

```bash
cd ros2_ws/src/brazo_4gdl_coppelia/hito_02
RA_LIMITE=0.0015 bash ejecutar_dinamica.sh rueda_apoyada --verificar
RA_LIMITE=0.12 bash ejecutar_dinamica.sh rueda_apoyada --verificar
RA_CONTROL_CERO=1 RA_LIMITE=0.0015 bash ejecutar_dinamica.sh rueda_apoyada --verificar
RA_CONTROL_CERO=1 RA_LIMITE=0.12 bash ejecutar_dinamica.sh rueda_apoyada --verificar
bash ejecutar_dinamica.sh rueda --verificar
bash ejecutar_dinamica.sh brazo --verificar
```

Cada ejecución crea un directorio `/tmp/ra_hito02_*` con modelo, registro, CSV y gráfico. El modo apoyado usa una sola rueda motriz; las otras tres son dinámicas libres. El suelo predeterminado se desactiva para evitar que coincida con el suelo del banco. Las variables `RA_LIMITE` y `RA_CONTROL_CERO` solo se aplican a `rueda_apoyada`; el lanzador las elimina del entorno de los modos originales. El control cero mantiene referencia nula durante toda la simulación. `RA_CONTACTOS_DETALLE=1` guarda además pares y fuerzas en `respuesta.csv.contactos`. Las muestras registran contacto con el suelo por rueda y chasis, velocidades de las cuatro ruedas, par, desplazamiento y distancia del sensor. La escena consulta el mismo rayo dirigido sobre la estación A y sobre la estación B, fuera del haz. Estas consultas por objeto verifican esas distancias y direcciones; no validan un escaneo completo ni la oclusión entre objetos. El análisis exige error máximo de 0,30 rad/s por ventana, contacto observado de cada rueda, ausencia de contacto chasis-suelo, estabilidad e integridad del sensor. No se requiere contacto simultáneo en todas las muestras como criterio de aprobación; se informa su frecuencia.

## Resultados observados, 27 de noviembre de 2026

Los CSV de `evidencia/` preservan las mediciones siguientes. En los ensayos apoyados hubo contacto de cada rueda en 163/163 muestras posteriores a 1 s, cero contactos de chasis y detección de estación A en 182/182 muestras. El resultado del análisis de velocidad fue:

- 0,0015 N·m, escalones: **FALLO**, errores máximo positivo 1,1501, negativo 8,7709 y parada 6,0597 rad/s; desplazamiento final x +0,9844 m; par pico 0,001500 N·m.
- 0,0015 N·m, control cero: **FALLO**, velocidad de hasta 6,3313 rad/s y desplazamiento x −1,0099 m sin referencia de movimiento. Otro control cero previo desplazó +0,7623 m, por lo que la dirección de la deriva no es reproducible.
- 0,12 N·m provisional, dos escalones: **OK** en ambos; errores máximo positivo/negativo/parada 0,0253/0,0272/0,0104 y 0,0295/0,0245/0,0078 rad/s, respectivamente. Picos de par 0,075928 y 0,118889 N·m.
- 0,12 N·m provisional, control cero: **OK**, velocidad máxima absoluta 0,0176 rad/s y desplazamiento x −0,0031 m.
- Rueda suspendida: **OK**, par pico 0,00150 N·m. Cintura: **OK**, par pico 0,02994 N·m.

La deriva con 0,0015 N·m en control cero permanece sin explicación; no se considera validada la física de tracción para ese límite. La eliminación de contactos del suelo duplicado no la resolvió. En pruebas previas las tres ruedas pasivas quedaban frenadas por su configuración importada; se fijaron explícitamente en modo libre, y las velocidades registradas muestran que pueden girar. Los resultados de 0,12 N·m son pruebas de simulación de una rueda, con par provisional, no validación del motor ni de la plataforma completa.
