#pragma once
#include <cmath>

// Conversión de referencia angular a pulso. Sin I2C, GPIO ni movimiento.
// Los extremos son puntos verificados sobre la articulación, no datos de catálogo.
struct CalibracionServo {
  float angulo_min_rad;
  float angulo_max_rad;
  float pulso_en_min_us;
  float pulso_en_max_us;
  float pulso_seguro_min_us;
  float pulso_seguro_max_us;
  bool verificada;
};
struct ResultadoServo { bool valido; float pulso_us; };

inline ResultadoServo referencia_a_pulso(const CalibracionServo& c, float q) {
  if (!c.verificada || !std::isfinite(q) || !std::isfinite(c.angulo_min_rad) ||
      !std::isfinite(c.angulo_max_rad) || !std::isfinite(c.pulso_en_min_us) ||
      !std::isfinite(c.pulso_en_max_us) || !std::isfinite(c.pulso_seguro_min_us) ||
      !std::isfinite(c.pulso_seguro_max_us) || c.angulo_min_rad >= c.angulo_max_rad ||
      c.pulso_seguro_min_us <= 0 || c.pulso_seguro_min_us >= c.pulso_seguro_max_us ||
      c.pulso_en_min_us == c.pulso_en_max_us ||
      c.pulso_en_min_us < c.pulso_seguro_min_us || c.pulso_en_min_us > c.pulso_seguro_max_us ||
      c.pulso_en_max_us < c.pulso_seguro_min_us || c.pulso_en_max_us > c.pulso_seguro_max_us ||
      q < c.angulo_min_rad || q > c.angulo_max_rad) return {false, 0};
  float fraccion = (q - c.angulo_min_rad) / (c.angulo_max_rad - c.angulo_min_rad);
  float pulso = c.pulso_en_min_us + fraccion * (c.pulso_en_max_us - c.pulso_en_min_us);
  if (!std::isfinite(fraccion) || !std::isfinite(pulso) ||
      pulso < c.pulso_seguro_min_us || pulso > c.pulso_seguro_max_us) return {false, 0};
  return {true, pulso};
}
