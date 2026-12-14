# PI preparatorio por rueda

`pi_rueda.h` es un cálculo portátil e independiente. No está integrado en el firmware, no abre puertos, no configura pines y no produce PWM. La referencia y la medida deben tener las mismas unidades; la salida es una magnitud acordada por quien la integre. Cada rueda requiere una instancia y calibración. No se asignan ganancias ni tiempos al robot.

El cálculo limita la salida y usa integración condicional contra saturación. Devuelve `valido=false` y reinicia su integral ante parámetros, mediciones o periodos inválidos. La integración deberá reiniciar cada PI ante parada, pérdida de comunicación, deshabilitación o medición caducada; una salida cero de este módulo por sí sola no es una parada física. La dirección compartida por lado, la inversión y la estimación de velocidad de encoder siguen pendientes.

Prueba en WSL:

```bash
cd ~/proyecto_ra/pruebas_hardware/control_preparatorio
g++ -std=c++11 -Wall -Wextra -Werror probar_pi.cpp -o /tmp/ra_probar_pi
/tmp/ra_probar_pi && echo 'Pruebas PI correctas'
```

Antes de usarlo con hardware: confirmar geometría, calibración y signo de cada encoder, periodo real, límites y ganancias, TB6612, parada y rearme; validar una rueda a la vez con el robot asegurado. Las pruebas matemáticas no demuestran estabilidad ni seguridad del robot real. El protocolo de actuación y el controlador de servos aún no están definidos.

## Conversión preparatoria de servo

`servo_referencia.h` transforma una referencia articular en radianes en un ancho de pulso mediante dos puntos de calibración. Admite sentidos invertidos, rechaza referencias fuera de los límites y exige una calibración marcada como verificada. No escribe al PCA9685 y no debe considerarse una medición ni un controlador completo. La bandera no verifica físicamente la calibración; es responsabilidad del operador. Antes de conectar cualquier salida hacen falta límites mecánicos, asignaciones y pulsos comprobados por canal, estado de encendido y parada.

La ficha del fabricante del DS3218 indica PWM de 500 a 2500 µs, centro 1500 µs y variantes de 180° o 270°; **esos no son límites seguros automáticamente para el brazo montado**. [Ficha DS3218](https://www.dsservo.com/d_file/DS3218%20datasheet.pdf). La garra requiere su propia ficha y calibración.

Prueba local sin placa: `g++ -std=c++11 -Wall -Wextra -Werror probar_servo.cpp -o /tmp/ra_probar_servo && /tmp/ra_probar_servo`.
