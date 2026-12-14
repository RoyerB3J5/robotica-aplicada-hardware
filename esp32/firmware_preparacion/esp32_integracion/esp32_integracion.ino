#include <Arduino.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <string.h>
#include "protocolo.h"
#include "sensores.h"
// Preparación: cálculos disponibles, aún sin comandos ni conexión a salidas.
#include "pi_rueda.h"
#include "servo_referencia.h"

using namespace protocolo;

constexpr uint8_t ENC_A[] = {38, 40, 42, 48};
constexpr uint8_t ENC_B[] = {39, 41, 47, 7};
constexpr uint8_t POT[] = {1, 2, 3, 4};
constexpr uint8_t PIN_BAT = 5, PIN_PE = 6;
constexpr uint8_t MPU = 0x68;
constexpr uint32_t VIGENCIA_MS = 1500;

// Decodificación de cuadratura x4 del prototipo, con cuentas módulo 2^32.
static const DRAM_ATTR int8_t CUADRATURA[] = {
  0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0
};
struct Encoder {
  uint8_t a, b, previo;
  volatile uint32_t cuenta;
};
Encoder enc[4];
uint8_t entrada[MAX_TRAMA + 1];
size_t usados = 0;
bool descartar = false, imuIniciada = false, busIniciado = false;
uint8_t mascaraEnc = 0, mascaraPot = 0, mascaraExtras = 0;
uint32_t sesion = 0, ultimaSolicitud = 0, secuencia = 0;
uint32_t ultimoHello = 0, ultimaMuestra = 0, ultimoEstado = 0;

void IRAM_ATTR leerEncoder(void *arg) {
  auto *e = static_cast<Encoder *>(arg);
  uint8_t actual = (gpio_get_level(gpio_num_t(e->a)) << 1) |
                   gpio_get_level(gpio_num_t(e->b));
  e->cuenta += CUADRATURA[(e->previo << 2) | actual];
  e->previo = actual;
}

bool leerMpu(uint8_t registro, uint8_t *datos, uint8_t n) {
  Wire.beginTransmission(MPU);
  Wire.write(registro);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MPU, n) != n) return false;
  for (uint8_t i = 0; i < n; ++i) datos[i] = Wire.read();
  return true;
}

bool iniciarMpu() {
  uint8_t id;
  if (!leerMpu(0x75, &id, 1) || id != 0x68) return false;
  Wire.beginTransmission(MPU);
  Wire.write(0x6b);
  Wire.write(0);
  return Wire.endTransmission() == 0;
}

void emitir(uint8_t tipo, const uint8_t *datos, uint8_t n) {
  uint8_t cruda[MAX_TRAMA], alambre[MAX_TRAMA + 2];
  cruda[0] = VERSION;
  cruda[1] = tipo;
  poner32(cruda + 2, sesion);
  poner32(cruda + 6, ++secuencia);
  cruda[10] = n;
  memcpy(cruda + CABECERA, datos, n);
  const size_t fin = CABECERA + n;
  poner16(cruda + fin, crc(cruda, fin));
  const size_t total = codificar(cruda, fin + 2, alambre);
  Serial.write(alambre, total);
}

void configurarSensores(uint8_t ruedas, uint8_t articulaciones, uint8_t extras) {
  for (uint8_t i = 0; i < 4; ++i) {
    if (mascaraEnc & (1 << i)) {
      detachInterrupt(enc[i].a);
      detachInterrupt(enc[i].b);
    }
    if (!(ruedas & (1 << i))) continue;
    enc[i] = {ENC_A[i], ENC_B[i], 0, 0};
    pinMode(enc[i].a, INPUT);
    pinMode(enc[i].b, INPUT);
    leerEncoder(&enc[i]);
    enc[i].cuenta = 0;
    attachInterruptArg(enc[i].a, leerEncoder, &enc[i], CHANGE);
    attachInterruptArg(enc[i].b, leerEncoder, &enc[i], CHANGE);
  }
  mascaraEnc = ruedas;
  mascaraPot = articulaciones;
  mascaraExtras = extras;
  imuIniciada = false;
  if (extras & 4) {
    if (!busIniciado) {
      busIniciado = Wire.begin(8, 9);
      if (busIniciado) Wire.setTimeOut(5);
    }
    if (busIniciado) imuIniciada = iniciarMpu();
  }
}

void recibirHello() {
  uint8_t cruda[MAX_TRAMA];
  const size_t n = decodificar(entrada, usados, cruda);
  if (n < CABECERA + 2 || cruda[0] != VERSION || cruda[1] != HELLO) return;
  const uint8_t longitud = cruda[10];
  if ((longitud != 0 && longitud != 3) || n != CABECERA + longitud + 2 ||
      leer16(cruda + n - 2) != crc(cruda, n - 2)) return;
  const uint8_t ruedas = longitud ? cruda[CABECERA] : ENCODERS_CONECTADOS;
  const uint8_t articulaciones = longitud ? cruda[CABECERA + 1] : POTS_CONECTADOS;
  const uint8_t extras = longitud ? cruda[CABECERA + 2] :
                         (BAT_CONECTADA ? 1 : 0) | (PE_CONECTADA ? 2 : 0) | (PROBAR_IMU ? 4 : 0);
  if (ruedas > 15 || articulaciones > 15 || extras > 7) return;
  const uint32_t id = leer32(cruda + 2), solicitud = leer32(cruda + 6);
  if (!id || !solicitud || (id == sesion && solicitud <= ultimaSolicitud)) return;
  if (id != sesion) {
    configurarSensores(ruedas, articulaciones, extras);
    secuencia = 0;
  } else if (ruedas != mascaraEnc || articulaciones != mascaraPot || extras != mascaraExtras) {
    return;
  }
  sesion = id;
  ultimaSolicitud = solicitud;
  ultimoHello = millis();
  uint8_t respuesta[] = {0, 2, 0, 0, 0, 0, 0};  // firmware 0.2.0
  poner32(respuesta + 3, solicitud);
  emitir(READY, respuesta, sizeof(respuesta));
}

void setup() {
  // Deshabilitación lógica durante el diagnóstico. La potencia de actuadores
  // se mantiene separada en el banco, también durante el reset.
  gpio_set_level(GPIO_NUM_21, 0);
  gpio_set_direction(GPIO_NUM_21, GPIO_MODE_OUTPUT);
  gpio_set_level(GPIO_NUM_10, 1);
  gpio_set_direction(GPIO_NUM_10, GPIO_MODE_OUTPUT);
  Serial.begin(115200);
  analogReadResolution(12);
}

void loop() {
  if (sesion && uint32_t(millis() - ultimoHello) >= VIGENCIA_MS) {
    sesion = 0;
    configurarSensores(0, 0, 0);
  }
  for (int i = 0; i < 64 && Serial.available(); ++i) {
    int byte = Serial.read();
    if (byte == 0) {
      if (!descartar) recibirHello();
      usados = 0;
      descartar = false;
    } else if (byte > 0 && !descartar) {
      if (usados == sizeof(entrada)) descartar = true;
      else entrada[usados++] = byte;
    }
  }
  if (!sesion) return;
  const uint32_t ahora = millis();
  if (uint32_t(ahora - ultimaMuestra) >= 50) {
    ultimaMuestra = ahora;
    uint8_t base[23] = {}, brazo[13] = {};
    poner32(base, ahora);
    poner32(brazo, ahora);
    base[4] = mascaraEnc;
    brazo[4] = mascaraPot;
    for (uint8_t i = 0; i < 4; ++i) {
      poner32(base + 5 + 4*i, enc[i].cuenta);
      if (mascaraPot & (1 << i)) poner16(brazo + 5 + 2*i, analogRead(POT[i]));
    }
    uint8_t gyro[2];
    if (imuIniciada && leerMpu(0x47, gyro, 2)) {
      base[4] |= 0x10;
      poner16(base + 21, (uint16_t(gyro[0]) << 8) | gyro[1]);
    }
    emitir(BASE, base, sizeof(base));
    emitir(ARM, brazo, sizeof(brazo));
  }
  if (uint32_t(ahora - ultimoEstado) >= 500) {
    ultimoEstado = ahora;
    uint8_t estado[9] = {};
    poner32(estado, ahora);
    estado[4] = mascaraExtras & 3;
    if (mascaraExtras & 1) poner16(estado + 5, analogRead(PIN_BAT));
    if (mascaraExtras & 2) poner16(estado + 7, analogRead(PIN_PE));
    emitir(protocolo::STATUS, estado, sizeof(estado));
  }
}
