/**
 * encoders_pid.h — Tracción 4WD: encoders, PID de velocidad y drivers TB6612FNG
 *
 * Nota de diseño: el ESP32-S3 solo tiene 8 canales LEDC. Con 4 motores + 5
 * servos (ESP32Servo usa LEDC) harían falta 9, así que el PWM de los 4 motores
 * va por el periférico MCPWM (API legacy, disponible en core 2.x y 3.x), y
 * LEDC queda completo para los servos.
 */
#pragma once
#include "config.h"
#include "driver/gpio.h"
#include "driver/mcpwm.h"

// ============================================================================
// Encoder de cuadratura x4 por interrupción (ambos canales, ambos flancos)
// ============================================================================
// Índice = (estado_previo << 2) | estado_actual, estado = (A << 1) | B.
// Transiciones inválidas (saltos de 2 estados / rebotes) => 0 (se ignoran).
static const DRAM_ATTR int8_t QEM_TABLE[16] = {
   0, +1, -1,  0,
  -1,  0,  0, +1,
  +1,  0,  0, -1,
   0, -1, +1,  0
};

class QuadEncoder {
public:
  void begin(uint8_t pinA, uint8_t pinB) {
    _a = pinA; _b = pinB;
    pinMode(_a, INPUT_PULLUP);
    pinMode(_b, INPUT_PULLUP);
    _prev  = (uint8_t)((gpio_get_level((gpio_num_t)_a) << 1) | gpio_get_level((gpio_num_t)_b));
    _count = 0;
    attachInterruptArg(_a, &QuadEncoder::isr, this, CHANGE);
    attachInterruptArg(_b, &QuadEncoder::isr, this, CHANGE);
  }

  // Lectura de 32 bits alineada: atómica en Xtensa, no requiere sección crítica.
  int32_t count() const { return _count; }

private:
  static void IRAM_ATTR isr(void* arg) {
    QuadEncoder* e = static_cast<QuadEncoder*>(arg);
    uint8_t cur = (uint8_t)((gpio_get_level((gpio_num_t)e->_a) << 1) |
                             gpio_get_level((gpio_num_t)e->_b));
    e->_count = e->_count + QEM_TABLE[(e->_prev << 2) | cur];
    e->_prev  = cur;
  }

  uint8_t _a = 0, _b = 0;
  volatile uint8_t _prev = 0;
  volatile int32_t _count = 0;
};

// ============================================================================
// Un canal del TB6612FNG: dirección por IN1/IN2 + PWM por MCPWM
// ============================================================================
class TB6612Motor {
public:
  // Configura los 2 timers MCPWM (timer0: FL/RL, timer1: FR/RR). Llamar 1 vez.
  static void initPwmTimers() {
    mcpwm_config_t cfg;
    cfg.frequency    = MOTOR_PWM_FREQ_HZ;
    cfg.cmpr_a       = 0.0f;
    cfg.cmpr_b       = 0.0f;
    cfg.counter_mode = MCPWM_UP_COUNTER;
    cfg.duty_mode    = MCPWM_DUTY_MODE_0;
    mcpwm_init(MCPWM_UNIT_0, MCPWM_TIMER_0, &cfg);
    mcpwm_init(MCPWM_UNIT_0, MCPWM_TIMER_1, &cfg);
  }

  void begin(uint8_t idx) {
    _idx = idx;
    pinMode(PIN_MOT_IN1[idx], OUTPUT);
    pinMode(PIN_MOT_IN2[idx], OUTPUT);
    digitalWrite(PIN_MOT_IN1[idx], LOW);
    digitalWrite(PIN_MOT_IN2[idx], LOW);
    // rueda i -> señal MCPWM0A/0B/1A/1B (enum con valores 0..3)
    mcpwm_gpio_init(MCPWM_UNIT_0, (mcpwm_io_signals_t)idx, PIN_MOT_PWM[idx]);
    setDuty(0);
  }

  // pwm en [-255, 255]. 0 => PWM = 0 (freno o libre según config).
  void drive(int16_t pwm) {
    pwm = (int16_t)(pwm * MOTOR_SIGN[_idx]);
    if (pwm >  MOTOR_PWM_MAX) pwm =  MOTOR_PWM_MAX;
    if (pwm < -MOTOR_PWM_MAX) pwm = -MOTOR_PWM_MAX;

    const uint8_t in1 = PIN_MOT_IN1[_idx], in2 = PIN_MOT_IN2[_idx];
    if (pwm > 0) {
      digitalWrite(in1, HIGH); digitalWrite(in2, LOW);
      setDuty((uint8_t)pwm);
    } else if (pwm < 0) {
      digitalWrite(in1, LOW);  digitalWrite(in2, HIGH);
      setDuty((uint8_t)(-pwm));
    } else {
      setDuty(0);
      const uint8_t lvl = MOTOR_BRAKE_ON_STOP ? HIGH : LOW;
      digitalWrite(in1, lvl); digitalWrite(in2, lvl);
    }
  }

private:
  void setDuty(uint8_t mag) {
    const float pct = (float)mag * 100.0f / (float)MOTOR_PWM_MAX;
    const mcpwm_timer_t     t = (mcpwm_timer_t)(_idx / 2);
    const mcpwm_generator_t g = (mcpwm_generator_t)(_idx % 2);
    mcpwm_set_duty(MCPWM_UNIT_0, t, g, pct);
    mcpwm_set_duty_type(MCPWM_UNIT_0, t, g, MCPWM_DUTY_MODE_0);
  }
  uint8_t _idx = 0;
};

// ============================================================================
// PID discreto: derivada sobre la medición (filtrada), anti-windup por
// integración condicional + límite del integrador, feedforward externo.
// ============================================================================
class PidController {
public:
  void configure(float kp, float ki, float kd, float outMin, float outMax, float dAlpha) {
    _kp = kp; _ki = ki; _kd = kd; _min = outMin; _max = outMax; _dAlpha = dAlpha;
    reset();
  }

  void reset() { _integ = 0; _dFilt = 0; _prevMeas = 0; _first = true; }

  float update(float ref, float meas, float feedforward, float dt) {
    const float e = ref - meas;

    const float dMeas = _first ? 0.0f : (meas - _prevMeas) / dt;
    _first = false;
    _prevMeas = meas;
    _dFilt += _dAlpha * (dMeas - _dFilt);

    const float uUnsat = feedforward + _kp * e - _kd * _dFilt + _integ;
    const float u = clampf(uUnsat, _min, _max);

    // Anti-windup: no integrar si saturado y el error empuja más hacia la saturación
    const bool pushing = (uUnsat > _max && e > 0.0f) || (uUnsat < _min && e < 0.0f);
    if (!pushing) _integ = clampf(_integ + _ki * e * dt, _min, _max);
    return u;
  }

private:
  float _kp = 0, _ki = 0, _kd = 0, _min = -1, _max = 1, _dAlpha = 0.3f;
  float _integ = 0, _dFilt = 0, _prevMeas = 0;
  bool  _first = true;
};

// ============================================================================
// Compensación de zona muerta: u en [-255,255] -> PWM en {0} U [±DZ, ±255]
// ============================================================================
inline int16_t applyDeadzone(float u) {
  const float a = fabsf(u);
  if (a < MOTOR_PWM_MIN_ACTIVE) return 0;
  const float maxp = (float)MOTOR_PWM_MAX;
  float out = MOTOR_PWM_DEADZONE + (a / maxp) * (maxp - MOTOR_PWM_DEADZONE);
  out = clampf(out, 0.0f, maxp);
  return (int16_t)(u > 0 ? out : -out);
}

// ============================================================================
// Cinemática inversa skid-steering: (v, w) -> (omega_izq, omega_der) [rad/s]
//   B_ef = chi * B ;  omega_L = (v - w*B_ef/2)/r ;  omega_R = (v + w*B_ef/2)/r
// Si alguna excede WHEEL_OMEGA_MAX se escalan ambas (se conserva la curvatura).
// ============================================================================
inline void skidSteerInverse(float v, float w, float& omegaL, float& omegaR) {
  const float halfB = 0.5f * CHI * TRACK_WIDTH_M;
  omegaL = (v - w * halfB) / WHEEL_RADIUS_M;
  omegaR = (v + w * halfB) / WHEEL_RADIUS_M;
  const float m = fmaxf(fabsf(omegaL), fabsf(omegaR));
  if (m > WHEEL_OMEGA_MAX) {
    const float s = WHEEL_OMEGA_MAX / m;
    omegaL *= s; omegaR *= s;
  }
}

// ============================================================================
// Tren de tracción completo: 4 encoders + 4 PID + 4 motores
// ============================================================================
class Drivetrain {
public:
  void begin() {
    pinMode(PIN_TB_STBY, OUTPUT);
    digitalWrite(PIN_TB_STBY, LOW);          // drivers en standby mientras se configura
    TB6612Motor::initPwmTimers();
    for (uint8_t i = 0; i < NUM_WHEELS; i++) {
      _mot[i].begin(i);
      _mot[i].drive(0);
      _enc[i].begin(PIN_ENC_A[i], PIN_ENC_B[i]);
      _pid[i].configure(PID_KP, PID_KI, PID_KD, -PID_OUT_MAX, PID_OUT_MAX, PID_D_FILTER_ALPHA);
      _lastCount[i] = _enc[i].count();
      _omega[i] = _ref[i] = _cmd[i] = 0.0f;
      _pwm[i] = 0;
    }
    _lastUs = micros();
    _enabled = false;
    _stopped = true;
    digitalWrite(PIN_TB_STBY, HIGH);         // drivers habilitados, PWM = 0
  }

  // Referencia de la Raspberry Pi: v [m/s], w [rad/s]
  void setTwist(float v, float w) {
    float oL, oR;
    skidSteerInverse(v, w, oL, oR);
    _ref[W_FL] = _ref[W_RL] = oL;
    _ref[W_FR] = _ref[W_RR] = oR;
    _enabled = true;
    _stopped = false;
  }

  // Parada inmediata: PWM = 0, PID y rampas a cero. Idempotente y barata.
  void stop() {
    if (_stopped) return;
    _stopped = true;
    _enabled = false;
    for (uint8_t i = 0; i < NUM_WHEELS; i++) {
      _ref[i] = _cmd[i] = 0.0f;
      _pwm[i] = 0;
      _pid[i].reset();
      _mot[i].drive(0);
    }
  }

  // Llamar a 50 Hz. dt = tiempo real transcurrido [s].
  void update(float dt) {
    if (dt <= 0.0f || dt > 0.1f) dt = CONTROL_DT_S;

    for (uint8_t i = 0; i < NUM_WHEELS; i++) {
      // 1) Velocidad medida (rad/s) con filtro pasa-bajas
      const int32_t c  = _enc[i].count();
      const int32_t dc = c - _lastCount[i];
      _lastCount[i] = c;
      const float raw = (float)ENC_SIGN[i] * (float)dc * ENC_RAD_PER_COUNT / dt;
      _omega[i] += SPEED_LPF_ALPHA * (raw - _omega[i]);

      // 2) Control
      if (!_enabled) {
        _pwm[i] = 0;
        _mot[i].drive(0);
        continue;
      }

      const float step = WHEEL_ACCEL_MAX * dt;                  // rampa de aceleración
      _cmd[i] += clampf(_ref[i] - _cmd[i], -step, step);

      if (fabsf(_cmd[i]) < STOP_REF_EPS && fabsf(_ref[i]) < STOP_REF_EPS &&
          fabsf(_omega[i]) < STOP_MEAS_EPS) {
        _pid[i].reset();                                         // evita deriva con ref = 0
        _pwm[i] = 0;
      } else {
        const float u = _pid[i].update(_cmd[i], _omega[i], PID_KFF * _cmd[i], dt);
        _pwm[i] = applyDeadzone(u);
      }
      _mot[i].drive(_pwm[i]);
    }
  }

  float   omega(uint8_t i)  const { return _omega[i]; }                      // rad/s
  float   linearVel(uint8_t i) const { return _omega[i] * WHEEL_RADIUS_M; }  // m/s
  int16_t pwm(uint8_t i)    const { return _pwm[i]; }
  bool    enabled()         const { return _enabled; }

  void getLinearVel(float out[NUM_WHEELS]) const {
    for (uint8_t i = 0; i < NUM_WHEELS; i++) out[i] = linearVel(i);
  }

private:
  QuadEncoder   _enc[NUM_WHEELS];
  TB6612Motor   _mot[NUM_WHEELS];
  PidController _pid[NUM_WHEELS];
  int32_t _lastCount[NUM_WHEELS];
  float   _omega[NUM_WHEELS];   // medida filtrada [rad/s]
  float   _ref[NUM_WHEELS];     // objetivo cinemático [rad/s]
  float   _cmd[NUM_WHEELS];     // objetivo tras rampa [rad/s]
  int16_t _pwm[NUM_WHEELS];
  uint32_t _lastUs = 0;
  bool _enabled = false;
  bool _stopped = true;
};
