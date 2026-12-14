/**
 * brazo_servos.h — Brazo 4 GDL + gripper
 *
 * - ADC: oversampling (ADC_OVERSAMPLE) + media móvil (ADC_WINDOW) muestreado
 *   a 250 Hz desde loop() sin bloquear. Mapeo lineal mV -> rad por articulación.
 * - Trayectoria: rampa de velocidad con aceleración limitada y frenado
 *   anticipado (sin sobreimpulso) desde el setpoint interpolado q_sp.
 * - Lazo externo PI sobre el potenciómetro coaxial: corrige el comando enviado
 *   al servo (q_cmd = q_sp + corrección) para anular el error estático.
 * - PWM 50 Hz con ESP32Servo.
 */
#pragma once
#include "config.h"
#include <ESP32Servo.h>

class RobotArm {
public:
  void begin() {
    analogReadResolution(12);
    analogSetAttenuation(ADC_11db);
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      pinMode(PIN_ARM_ADC[j], INPUT);
      analogSetPinAttenuation(PIN_ARM_ADC[j], ADC_11db);
      _sum[j] = 0;
      for (uint8_t k = 0; k < ADC_WINDOW; k++) _win[j][k] = 0;
    }
    _wi = 0; _filled = 0;

    // Llenar la ventana antes de leer la posición inicial (setup, una sola vez)
    for (uint8_t k = 0; k < ADC_WINDOW; k++) {
      sampleOnce();
      delayMicroseconds(ADC_SAMPLE_PERIOD_US);
    }
    computeMeasured();

    // Arranque sin salto: el setpoint inicial es la posición medida
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      const float q0 = clampf(_qMeas[j], JOINT_Q_MIN[j], JOINT_Q_MAX[j]);
      _qSp[j] = _qRef[j] = q0;
      _vSp[j] = 0.0f;
      _integ[j] = 0.0f;
    }
    _gripRef = _gripSp = 0.0f;   // pinza abierta al arrancar

    // Servos (los 4 timers LEDC quedan disponibles para ESP32Servo)
    ESP32PWM::allocateTimer(0);
    ESP32PWM::allocateTimer(1);
    ESP32PWM::allocateTimer(2);
    ESP32PWM::allocateTimer(3);
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      _servo[j].setPeriodHertz(50);
      _servoOk[j] = (_servo[j].attach(PIN_ARM_SERVO[j], SERVO_US_ABS_MIN, SERVO_US_ABS_MAX) > 0);
      if (_servoOk[j]) _servo[j].writeMicroseconds(angleToUs(j, _qSp[j]));
    }
    _gripper.setPeriodHertz(50);
    _gripperOk = (_gripper.attach(PIN_GRIPPER_SERVO, SERVO_US_ABS_MIN, SERVO_US_ABS_MAX) > 0);
    if (_gripperOk) _gripper.writeMicroseconds(gripperToUs(_gripSp));

    _nextAdcUs = micros() + ADC_SAMPLE_PERIOD_US;
  }

  // Llamar desde loop() en cada iteración: solo actúa cuando toca muestrear.
  void sampleAdc(uint32_t nowUs) {
    if ((int32_t)(nowUs - _nextAdcUs) < 0) return;
    _nextAdcUs += ADC_SAMPLE_PERIOD_US;
    if ((int32_t)(nowUs - _nextAdcUs) >= 0) _nextAdcUs = nowUs + ADC_SAMPLE_PERIOD_US;
    sampleOnce();
  }

  // Objetivos desde la RPi: q en rad, gripper normalizado 0..1
  void setTargets(const float q[ARM_NUM_JOINTS], float gripper) {
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++)
      _qRef[j] = clampf(q[j], JOINT_Q_MIN[j], JOINT_Q_MAX[j]);
    _gripRef = clampf(gripper, 0.0f, 1.0f);
    _holding = false;
  }

  // Parada suave en el punto de frenado (se usa cuando salta el watchdog). Idempotente.
  void hold() {
    if (_holding) return;
    _holding = true;
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      const float stopDist = _vSp[j] * fabsf(_vSp[j]) / (2.0f * ARM_A_MAX[j]);
      _qRef[j] = clampf(_qSp[j] + stopDist, JOINT_Q_MIN[j], JOINT_Q_MAX[j]);
    }
    _gripRef = _gripSp;
  }

  // Llamar a 50 Hz
  void update(float dt) {
    if (dt <= 0.0f || dt > 0.1f) dt = CONTROL_DT_S;
    computeMeasured();

    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      // --- 1) Perfil suave: v_deseada con frenado anticipado, v limitada en aceleración
      const float err = _qRef[j] - _qSp[j];
      float vDes = 0.0f;
      if (fabsf(err) > 1e-4f) {
        const float vBrake = sqrtf(2.0f * ARM_A_MAX[j] * fabsf(err));
        vDes = copysignf(fminf(ARM_V_MAX[j], vBrake), err);
      }
      const float dvMax = ARM_A_MAX[j] * dt;
      _vSp[j] += clampf(vDes - _vSp[j], -dvMax, dvMax);

      float stepQ = _vSp[j] * dt;
      if ((err > 0 && stepQ > err) || (err < 0 && stepQ < err)) { stepQ = err; _vSp[j] = 0.0f; }
      _qSp[j] += stepQ;

      // --- 2) Lazo externo PI con el potenciómetro (solo si el sensor es válido)
      float corr = 0.0f;
      if (!_fault[j]) {
        const float e = _qSp[j] - _qMeas[j];
        if (fabsf(e) < ARM_CORR_ACTIVE_ERR) {
          _integ[j] = clampf(_integ[j] + ARM_CORR_KI * e * dt, -ARM_CORR_MAX, ARM_CORR_MAX);
        }
        corr = clampf(ARM_CORR_KP * e + _integ[j], -ARM_CORR_MAX, ARM_CORR_MAX);
      } else {
        _integ[j] = 0.0f;
      }

      // --- 3) Salida PWM al servo
      const float qCmd = clampf(_qSp[j] + corr, JOINT_Q_MIN[j], JOINT_Q_MAX[j]);
      if (_servoOk[j]) _servo[j].writeMicroseconds(angleToUs(j, qCmd));
    }

    // Gripper: rampa lineal de velocidad constante
    const float gstep = GRIPPER_RATE * dt;
    _gripSp += clampf(_gripRef - _gripSp, -gstep, gstep);
    if (_gripperOk) _gripper.writeMicroseconds(gripperToUs(_gripSp));
  }

  void getMeasured(float q[ARM_NUM_JOINTS]) const {
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) q[j] = _qMeas[j];
  }
  float setpoint(uint8_t j) const { return _qSp[j]; }
  bool  sensorFault(uint8_t j) const { return _fault[j]; }
  bool  servoAttached(uint8_t j) const { return _servoOk[j]; }

private:
  void sampleOnce() {
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      uint32_t acc = 0;
      for (uint8_t k = 0; k < ADC_OVERSAMPLE; k++) acc += analogReadMilliVolts(PIN_ARM_ADC[j]);
      const uint16_t mv = (uint16_t)(acc / ADC_OVERSAMPLE);
      _sum[j] = _sum[j] - _win[j][_wi] + mv;
      _win[j][_wi] = mv;
    }
    _wi = (uint8_t)((_wi + 1) % ADC_WINDOW);
    if (_filled < ADC_WINDOW) _filled++;
  }

  void computeMeasured() {
    if (_filled == 0) return;
    for (uint8_t j = 0; j < ARM_NUM_JOINTS; j++) {
      const float mv = (float)_sum[j] / (float)_filled;
      _fault[j] = (mv < ADC_MV_VALID_MIN || mv > ADC_MV_VALID_MAX);
      const float t = (mv - ADC_MV_AT_QMIN[j]) / (ADC_MV_AT_QMAX[j] - ADC_MV_AT_QMIN[j]);
      _qMeas[j] = JOINT_Q_MIN[j] + t * (JOINT_Q_MAX[j] - JOINT_Q_MIN[j]);
    }
  }

  static int angleToUs(uint8_t j, float q) {
    const float t  = (q - JOINT_Q_MIN[j]) / (JOINT_Q_MAX[j] - JOINT_Q_MIN[j]);
    const float us = SERVO_US_AT_QMIN[j] + t * (SERVO_US_AT_QMAX[j] - SERVO_US_AT_QMIN[j]);
    return (int)clampf(us, (float)SERVO_US_ABS_MIN, (float)SERVO_US_ABS_MAX);
  }

  static int gripperToUs(float g) {
    const float us = GRIPPER_US_OPEN + g * (GRIPPER_US_CLOSED - GRIPPER_US_OPEN);
    return (int)clampf(us, (float)SERVO_US_ABS_MIN, (float)SERVO_US_ABS_MAX);
  }

  Servo _servo[ARM_NUM_JOINTS];
  Servo _gripper;
  bool  _servoOk[ARM_NUM_JOINTS] = {false, false, false, false};
  bool  _gripperOk = false;

  // Filtro ADC
  uint16_t _win[ARM_NUM_JOINTS][ADC_WINDOW];
  uint32_t _sum[ARM_NUM_JOINTS];
  uint8_t  _wi = 0, _filled = 0;
  uint32_t _nextAdcUs = 0;

  // Estado articular
  float _qMeas[ARM_NUM_JOINTS] = {0, 0, 0, 0};
  float _qRef[ARM_NUM_JOINTS]  = {0, 0, 0, 0};
  float _qSp[ARM_NUM_JOINTS]   = {0, 0, 0, 0};
  float _vSp[ARM_NUM_JOINTS]   = {0, 0, 0, 0};
  float _integ[ARM_NUM_JOINTS] = {0, 0, 0, 0};
  bool  _fault[ARM_NUM_JOINTS] = {false, false, false, false};
  float _gripRef = 0.0f, _gripSp = 0.0f;
  bool  _holding = false;
};
