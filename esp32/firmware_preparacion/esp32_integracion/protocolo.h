#pragma once
#include <stddef.h>
#include <stdint.h>

namespace protocolo {
constexpr uint8_t VERSION = 1;
constexpr uint8_t HELLO = 1, READY = 2, STATUS = 3, BASE = 4, ARM = 5;
constexpr size_t CABECERA = 11, MAX_DATOS = 24;
constexpr size_t MAX_TRAMA = CABECERA + MAX_DATOS + 2;

inline void poner16(uint8_t *p, uint16_t n) {
  p[0] = n; p[1] = n >> 8;
}

inline void poner32(uint8_t *p, uint32_t n) {
  poner16(p, n); poner16(p + 2, n >> 16);
}

inline uint16_t leer16(const uint8_t *p) {
  return uint16_t(p[0]) | (uint16_t(p[1]) << 8);
}

inline uint32_t leer32(const uint8_t *p) {
  return uint32_t(leer16(p)) | (uint32_t(leer16(p + 2)) << 16);
}

inline uint16_t crc(const uint8_t *datos, size_t n) {
  uint16_t valor = 0xffff;
  while (n--) {
    valor ^= uint16_t(*datos++) << 8;
    for (int i = 0; i < 8; ++i)
      valor = (valor & 0x8000) ? (valor << 1) ^ 0x1021 : valor << 1;
  }
  return valor;
}

// MAX_TRAMA < 254, por lo que cada bloque termina al encontrar un cero.
inline size_t codificar(const uint8_t *datos, size_t n, uint8_t *salida) {
  size_t bloque = 0, pos = 1;
  for (size_t i = 0; i < n; ++i) {
    if (!datos[i]) {
      salida[bloque] = pos - bloque;
      bloque = pos++;
    } else {
      salida[pos++] = datos[i];
    }
  }
  salida[bloque] = pos - bloque;
  salida[pos++] = 0;
  return pos;
}

inline size_t decodificar(const uint8_t *datos, size_t n, uint8_t *salida) {
  size_t pos = 0, i = 0;
  while (i < n) {
    const uint8_t codigo = datos[i++];
    if (!codigo || codigo == 255 || codigo - 1u > n - i) return 0;
    for (uint8_t j = 1; j < codigo; ++j) salida[pos++] = datos[i++];
    if (i < n) salida[pos++] = 0;
  }
  return pos;
}
}
