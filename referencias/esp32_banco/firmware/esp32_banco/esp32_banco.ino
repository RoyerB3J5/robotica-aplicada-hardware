#include <Arduino.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace {
constexpr uint32_t PLAZO_LATIDO_MS = 1500;
constexpr uint32_t PLAZO_CONSIGNA_MS = 1000;
constexpr unsigned long MAX_SECUENCIA = 2147483647;
char linea[128];
size_t longitud = 0;
bool descartando = false;
char sesion[17] = "";
uint32_t ultimoLatido = 0;
uint32_t ultimaConsigna = 0;
unsigned long ultimaSecuencia = 0;
unsigned long consignaActiva = 0;
long valorBanco = 0;

uint16_t crc16(const char *texto) {
  uint16_t crc = 0xFFFF;
  for (; *texto; ++texto) {
    crc ^= static_cast<uint16_t>(*texto) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
    }
  }
  return crc;
}

void responder(const char *tipo, unsigned long secuencia, const char *dato) {
  char cuerpo[100];
  snprintf(cuerpo, sizeof(cuerpo), "RA1,%s,%s,%lu,%s", tipo, sesion, secuencia, dato);
  char salida[128];
  int n = snprintf(salida, sizeof(salida), "%s,%04X\n", cuerpo,
                   static_cast<unsigned>(crc16(cuerpo)));
  if (n > 0 && static_cast<size_t>(n) < sizeof(salida)) {
    Serial.write(reinterpret_cast<const uint8_t *>(salida), n);
  }
}

void limpiarConsigna() {
  consignaActiva = 0;
  valorBanco = 0;
}

void caducar(uint32_t ahora) {
  if (sesion[0] && ahora - ultimoLatido >= PLAZO_LATIDO_MS) {
    sesion[0] = '\0';
    ultimaSecuencia = 0;
    limpiarConsigna();
  }
  if (consignaActiva && ahora - ultimaConsigna >= PLAZO_CONSIGNA_MS) {
    limpiarConsigna();
  }
}

bool sesionValida(const char *id) {
  return strlen(id) == 16 && strspn(id, "0123456789abcdef") == 16;
}

void procesar(uint32_t ahora) {
  char *crc = strrchr(linea, ',');
  if (!crc) return;
  *crc++ = '\0';
  char esperado[5];
  snprintf(esperado, sizeof(esperado), "%04X", static_cast<unsigned>(crc16(linea)));
  if (strcmp(crc, esperado) != 0) return;

  char *campos[5] = {linea};
  for (size_t i = 1; i < 5; ++i) {
    char *coma = strchr(campos[i - 1], ',');
    if (!coma) return;
    *coma = '\0';
    campos[i] = coma + 1;
  }
  const char *tipo = campos[1];
  const char *id = campos[2];
  const char *numero = campos[3];
  const char *dato = campos[4];
  if (strcmp(campos[0], "RA1") != 0 || !sesionValida(id) || strchr(dato, ',')) return;

  if (strcmp(tipo, "HELLO") == 0 && strcmp(numero, "0") == 0 && strcmp(dato, "-") == 0) {
    if (strcmp(id, sesion) != 0) {
      memcpy(sesion, id, sizeof(sesion));
      ultimaSecuencia = 0;
      limpiarConsigna();
      ultimoLatido = ahora;
    }
    responder("READY", 0, ESP.getChipModel());
    return;
  }

  if (strcmp(sesion, id) != 0 || numero[0] < '1' || numero[0] > '9'
      || strlen(numero) > 10 || strspn(numero, "0123456789") != strlen(numero)) return;
  unsigned long secuencia = strtoul(numero, nullptr, 10);
  if (secuencia > MAX_SECUENCIA || secuencia <= ultimaSecuencia) return;

  if (strcmp(tipo, "PING") == 0 && strcmp(dato, "-") == 0) {
    ultimaSecuencia = secuencia;
    ultimoLatido = ahora;
    char activa[12];
    snprintf(activa, sizeof(activa), "%lu", consignaActiva);
    responder("PONG", secuencia, activa);
  } else if (strcmp(tipo, "SET") == 0 && ultimaSecuencia != 0) {
    if (strlen(dato) > 4) return;
    long valor = strtol(dato, nullptr, 10);
    char confirmado[6];
    // El rango cabe en la trama y corresponde a un entero sin unidad.
    if (valor < -100 || valor > 100) return;
    snprintf(confirmado, sizeof(confirmado), "%ld", valor);
    if (strcmp(dato, confirmado) != 0) return;
    valorBanco = valor;
    ultimaSecuencia = consignaActiva = secuencia;
    ultimaConsigna = ahora;
    snprintf(confirmado, sizeof(confirmado), "%ld", valorBanco);
    responder("ACK", secuencia, confirmado);
  }
}
}  // namespace

void setup() {
  Serial.begin(115200);
}

void loop() {
  caducar(millis());
  for (int i = 0; i < 128 && Serial.available() > 0; ++i) {
    int byte = Serial.read();
    if (byte == '\n') {
      if (!descartando) {
        uint32_t ahora = millis();
        caducar(ahora);
        linea[longitud] = '\0';
        procesar(ahora);
      }
      longitud = 0;
      descartando = false;
    } else if (!descartando) {
      if (longitud == sizeof(linea) - 1 || byte < 32 || byte > 126) {
        descartando = true;
      } else {
        linea[longitud++] = static_cast<char>(byte);
      }
    }
  }
}
