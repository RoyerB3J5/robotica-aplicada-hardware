#include "pi_rueda.h"
#include <cassert>
#include <cmath>
#include <limits>
int main() {
  PIRueda pi({0.5f, 1.0f, 1.0f, 0.2f});
  auto r = pi.paso(1, 0, 0.1f);
  assert(r.valido && std::fabs(r.salida - 0.6f) < 1e-6f);
  for (int i = 0; i < 100; ++i) assert(pi.paso(10, 0, 0.1f).salida <= 1);
  r = pi.paso(0, 0, 0.1f);
  assert(r.valido && std::fabs(r.salida - 0.1f) < 1e-5f);
  assert(!pi.paso(0, 0, 1).valido);
  assert(pi.paso(0, 0, 0.1f).salida == 0);
  assert(!pi.paso(std::numeric_limits<float>::quiet_NaN(), 0, 0.1f).valido);
  assert(!PIRueda({-1, 0, 1, 1}).paso(1, 0, 0.1f).valido);
  PIRueda izquierda({1, 0, 1, 1}), derecha({1, 0, 1, 1});
  assert(izquierda.paso(0.5f, 0, 0.1f).salida == 0.5f);
  assert(derecha.paso(-0.5f, 0, 0.1f).salida == -0.5f);
}
