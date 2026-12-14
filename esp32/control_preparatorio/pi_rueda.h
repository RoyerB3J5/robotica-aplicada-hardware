#pragma once
#include <cmath>
// Cálculo aislado: sin pines, PWM ni habilitación de actuadores.
struct ConfigPI { float kp, ki, limite_salida, dt_max; };
struct ResultadoPI { bool valido; float salida; };
class PIRueda {
 public:
  explicit PIRueda(ConfigPI c) : cfg_(c), integral_(0) {}
  void reiniciar() { integral_ = 0; }
  ResultadoPI paso(float referencia, float medida, float dt) {
    if (!config_valida() || !std::isfinite(referencia) || !std::isfinite(medida) ||
        !std::isfinite(dt) || dt <= 0 || dt > cfg_.dt_max) {
      reiniciar(); return {false, 0};
    }
    const float error = referencia - medida;
    const float p = cfg_.kp * error;
    const float incremento = cfg_.ki * error * dt;
    const float propuesta = integral_ + incremento;
    const float sin_limite = p + propuesta;
    if (!std::isfinite(error) || !std::isfinite(p) || !std::isfinite(incremento) ||
        !std::isfinite(propuesta) || !std::isfinite(sin_limite)) {
      reiniciar(); return {false, 0};
    }
    if (!((sin_limite > cfg_.limite_salida && incremento > 0) ||
          (sin_limite < -cfg_.limite_salida && incremento < 0))) integral_ = propuesta;
    const float salida = p + integral_;
    if (!std::isfinite(salida)) { reiniciar(); return {false, 0}; }
    return {true, salida > cfg_.limite_salida ? cfg_.limite_salida :
                  salida < -cfg_.limite_salida ? -cfg_.limite_salida : salida};
  }
 private:
  bool config_valida() const {
    return std::isfinite(cfg_.kp) && std::isfinite(cfg_.ki) &&
      std::isfinite(cfg_.limite_salida) && std::isfinite(cfg_.dt_max) &&
      cfg_.kp >= 0 && cfg_.ki >= 0 && cfg_.limite_salida > 0 && cfg_.dt_max > 0;
  }
  ConfigPI cfg_;
  float integral_;
};
