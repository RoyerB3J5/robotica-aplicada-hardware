/**
 * imu_mpu6050.h — MPU6050 por I2C: solo giroscopio eje Z
 *
 * Registros accedidos directamente (sin librerías externas).
 * Configuración: reloj PLL del gyro X, DLPF 44 Hz, rango +-500 dps.
 */
#pragma once
#include "config.h"
#include <Wire.h>

class MPU6050Gyro {
public:
  // Inicializa I2C y el sensor. Devuelve false si no responde.
  bool begin() {
    Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
    Wire.setClock(I2C_CLOCK_HZ);
    Wire.setTimeOut(5);                       // ms: nunca colgar el lazo de control

    uint8_t who = 0;
    if (!readReg(REG_WHO_AM_I, &who, 1)) { _ok = false; return false; }
    // 0x68 original; algunos clones devuelven 0x70/0x72: se acepta cualquier respuesta

    bool ok = true;
    ok &= writeReg(REG_PWR_MGMT_1, 0x80);     // reset
    delay(100);
    ok &= writeReg(REG_PWR_MGMT_1, 0x03);     // despierta, reloj = PLL gyro Z
    ok &= writeReg(REG_SMPLRT_DIV, 0x04);     // 1 kHz / 5 = 200 Hz
    ok &= writeReg(REG_CONFIG,     0x03);     // DLPF ~44 Hz
    ok &= writeReg(REG_GYRO_CFG,   0x08);     // +-500 dps (65.5 LSB/dps)
    _ok = ok;
    return ok;
  }

  // Calibración de sesgo en reposo: promedio de MPU_CAL_SAMPLES muestras.
  // Bloqueante (~0.5 s) pero solo se llama en setup(). El robot debe estar quieto.
  // Reintenta hasta 3 veces si detecta movimiento (desviación estándar alta).
  bool calibrate() {
    const float maxStdLsb = MPU_CAL_MAX_STD_DPS * MPU_GYRO_LSB_PER_DPS;
    for (uint8_t attempt = 0; attempt < 3; attempt++) {
      int32_t sum = 0;
      int64_t sumSq = 0;
      uint8_t n = 0;
      for (uint8_t i = 0; i < MPU_CAL_SAMPLES; i++) {
        int16_t raw;
        if (readRawZ(raw)) {
          sum += raw;
          sumSq += (int64_t)raw * raw;
          n++;
        }
        delay(MPU_CAL_PERIOD_MS);
      }
      if (n < MPU_CAL_SAMPLES / 2) continue;           // bus con fallos
      const float mean = (float)sum / (float)n;
      float var = (float)sumSq / (float)n - mean * mean;
      if (var < 0.0f) var = 0.0f;
      _biasLsb = mean;
      _calStdLsb = sqrtf(var);
      if (_calStdLsb <= maxStdLsb) { _calOk = true; return true; }
    }
    _calOk = false;      // se conserva el último bias calculado, pero se marca como dudoso
    return false;
  }

  // Lectura de gyro_z [rad/s] (sesgo restado). Ante fallo I2C conserva el último valor.
  void update() {
    int16_t raw;
    if (readRawZ(raw)) {
      const float dps = ((float)raw - _biasLsb) / MPU_GYRO_LSB_PER_DPS;
      _gyroZ = (float)GYRO_Z_SIGN * dps * (PI_F / 180.0f);
      _ok = true;
    } else {
      _errCount++;
      _ok = false;
    }
  }

  float    gyroZ()      const { return _gyroZ; }     // rad/s
  float    biasDps()    const { return _biasLsb / MPU_GYRO_LSB_PER_DPS; }
  bool     healthy()    const { return _ok; }
  bool     calibrated() const { return _calOk; }
  uint32_t errors()     const { return _errCount; }

private:
  static constexpr uint8_t REG_SMPLRT_DIV = 0x19;
  static constexpr uint8_t REG_CONFIG     = 0x1A;
  static constexpr uint8_t REG_GYRO_CFG   = 0x1B;
  static constexpr uint8_t REG_GYRO_ZOUT  = 0x47;
  static constexpr uint8_t REG_PWR_MGMT_1 = 0x6B;
  static constexpr uint8_t REG_WHO_AM_I   = 0x75;

  bool writeReg(uint8_t reg, uint8_t val) {
    Wire.beginTransmission(MPU_ADDR);
    Wire.write(reg);
    Wire.write(val);
    return Wire.endTransmission() == 0;
  }

  bool readReg(uint8_t reg, uint8_t* buf, uint8_t len) {
    Wire.beginTransmission(MPU_ADDR);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom((uint8_t)MPU_ADDR, len) != len) return false;
    for (uint8_t i = 0; i < len; i++) buf[i] = (uint8_t)Wire.read();
    return true;
  }

  bool readRawZ(int16_t& out) {
    uint8_t b[2];
    if (!readReg(REG_GYRO_ZOUT, b, 2)) return false;
    out = (int16_t)(((uint16_t)b[0] << 8) | b[1]);
    return true;
  }

  float    _biasLsb = 0.0f;
  float    _calStdLsb = 0.0f;
  float    _gyroZ = 0.0f;
  bool     _ok = false;
  bool     _calOk = false;
  uint32_t _errCount = 0;
};
