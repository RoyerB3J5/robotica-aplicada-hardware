// Adaptación mínima para ejecutar el sketch en Linux. Solo se usa en la prueba.
#pragma once
#include <stddef.h>
#include <stdint.h>

struct PuertoVirtual {
  void begin(unsigned long);
  int available();
  int read();
  size_t write(const uint8_t *, size_t);
};

struct ChipVirtual {
  const char *getChipModel() { return "EMU-ESP32"; }
};

extern PuertoVirtual Serial;
extern ChipVirtual ESP;
uint32_t millis();
