/*
  Brazo 4 GDL + garra - ESP32 + PCA9685
  Canales: 0 base(q1), 1 hombro(q2), 2 codo(q3), 3 muneca(q4), 4 garra, 5 reserva

  Set point (armado): {90,0,0,0,0,0}  = brazo vertical
  Equivale en DH a q1=0, q2=90, q3=0, q4=0 (grados)
*/
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm;

const int NUM_SERVOS = 6;
int anguloArmado[NUM_SERVOS] = {90, 0, 0, 0, 0, 0};
// +1: el servo suma desde el armado; -1: resta (servo montado en espejo)
const int SENTIDO[NUM_SERVOS] = {1, 1, 1, 1, 1, 1};

const int SERVOMIN = 110, SERVOMAX = 490;
const float VEL_MAX = 30.0;        // grados/s (subir con cuidado)
const bool PASO_A_PASO = true;     // true: espera Enter antes de cada movimiento

const int ABIERTA = 0;             // AJUSTAR segun tu garra
const int CERRADA = 40;            // AJUSTAR: que no quede forzando

// Cada punto es el DESPLAZAMIENTO desde el set point, en grados.
// base: + / - gira a un lado u otro. hombro, codo, muneca: flexion al frente.
struct Punto {
  const char *nombre;
  float d[NUM_SERVOS];
  unsigned long esperaMs;          // pausa al llegar al punto
};

// Postura compacta: AJUSTAR si alguna pieza choca antes de llegar
const float C_HOMBRO = 0, C_CODO = 120, C_MUNECA = 100;
const unsigned long ESPERA_CARRO_MS = 10000;

const Punto ruta[] = {
  //  nombre               base hombro    codo    muneca    garra    res  espera
  {"Preparar",           {   0,   10,       40,     30,       ABIERTA, 0},  400},
  {"Aproximar",          {   0,   10,       60,     50,       ABIERTA, 0},  400},
  {"Bajar al objeto",    {   0,   25,       75,     60,       ABIERTA, 0},  400},
  {"Cerrar garra",       {   0,   25,       75,     60,       CERRADA, 0},  600},
  {"Compactar: subir",   {   0, C_HOMBRO,   75,     60,       CERRADA, 0},    0},
  {"Compactar: plegar",  {   0, C_HOMBRO, C_CODO, C_MUNECA,   CERRADA, 0},  400},
  // Aqui avanza el carro (por ahora solo se espera)
  {"Esperar carro",      {   0, C_HOMBRO, C_CODO, C_MUNECA,   CERRADA, 0},  ESPERA_CARRO_MS},
  {"Girar base",         {  60, C_HOMBRO, C_CODO, C_MUNECA,   CERRADA, 0},  400},
  {"Depositar: abrir",   {  60, C_HOMBRO,   75,     60,       CERRADA, 0},    0},
  {"Depositar: bajar",   {  60,   25,       75,     60,       CERRADA, 0},  400},
  {"Soltar",             {  60,   25,       75,     60,       ABIERTA, 0},  600},
  {"Retirar",            {  60,   10,       60,     50,       ABIERTA, 0},  400},
  {"Volver a set point", {   0,    0,        0,      0,       0,       0},  400},
};
const int NUM_PUNTOS = sizeof(ruta) / sizeof(ruta[0]);

float actual[NUM_SERVOS];          // angulo actual de cada servo

void escribirServo(int canal, float grados) {
  grados = constrain(grados, 0.0f, 180.0f);
  int pulso = SERVOMIN + (int)(grados * (SERVOMAX - SERVOMIN) / 180.0f + 0.5f);
  pwm.setPWM(canal, 0, pulso);
}

// Trayectoria quintica en espacio articular: velocidad y aceleracion
// nulas al inicio y al final; todos los servos llegan a la vez.
void moverA(const Punto &p) {
  float ini[NUM_SERVOS], delta[NUM_SERVOS], mayor = 0;
  for (int i = 0; i < NUM_SERVOS; i++) {
    float meta = constrain(anguloArmado[i] + SENTIDO[i] * p.d[i], 0.0f, 180.0f);
    ini[i] = actual[i];
    delta[i] = meta - ini[i];
    if (fabs(delta[i]) > mayor) mayor = fabs(delta[i]);
  }

  // La velocidad pico de una quintica es 1.875 veces la media
  float T = 1.875f * mayor / VEL_MAX;
  if (T < 0.8f) T = 0.8f;
  int N = (int)(T / 0.02f);        // una muestra cada 20 ms

  for (int k = 1; k <= N; k++) {
    float t = (float)k / N;
    float s = t * t * t * (10 - 15 * t + 6 * t * t);
    for (int i = 0; i < NUM_SERVOS; i++) {
      actual[i] = ini[i] + delta[i] * s;
      escribirServo(i, actual[i]);
    }
    delay(20);
  }
}

void esperarEnter() {
  while (Serial.available()) Serial.read();
  while (!Serial.available()) delay(10);
  delay(50);
  while (Serial.available()) Serial.read();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(50);
  delay(10);

  // Al encender, los servos saltan al set point: uno por uno
  for (int i = 0; i < NUM_SERVOS; i++) {
    actual[i] = anguloArmado[i];
    escribirServo(i, actual[i]);
    delay(500);
  }
  delay(2000);
}

void loop() {
  for (int j = 0; j < NUM_PUNTOS; j++) {
    if (PASO_A_PASO) {
      Serial.printf("Enter para: %s\n", ruta[j].nombre);
      esperarEnter();
    }
    Serial.println(ruta[j].nombre);
    moverA(ruta[j]);
    delay(ruta[j].esperaMs);
  }
  delay(3000);
}
