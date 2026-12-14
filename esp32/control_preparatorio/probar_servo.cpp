#include "servo_referencia.h"
#include <cassert>
#include <cmath>
#include <limits>
int main() {
  // Valores sintéticos solo para verificar la aritmética; no son calibraciones.
  CalibracionServo c = {-1, 1, 1000, 2000, 900, 2100, false};
  assert(!referencia_a_pulso(c, 0).valido);
  c.verificada = true;
  assert(referencia_a_pulso(c, -1).pulso_us == 1000);
  assert(referencia_a_pulso(c, 0).pulso_us == 1500);
  assert(referencia_a_pulso(c, 1).pulso_us == 2000);
  assert(!referencia_a_pulso(c, 1.01f).valido);
  assert(!referencia_a_pulso(c, std::numeric_limits<float>::quiet_NaN()).valido);
  c.pulso_en_min_us = 2000; c.pulso_en_max_us = 1000;
  assert(referencia_a_pulso(c, -1).pulso_us == 2000);
  assert(referencia_a_pulso(c, 1).pulso_us == 1000);
  c.pulso_seguro_max_us = 1900;
  assert(!referencia_a_pulso(c, 0).valido);
}
