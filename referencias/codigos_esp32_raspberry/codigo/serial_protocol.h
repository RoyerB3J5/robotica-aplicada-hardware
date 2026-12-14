/**
 * serial_protocol.h — Enlace UART binario con la Raspberry Pi 4B
 *
 * Formato de trama (little-endian, floats IEEE-754 de 32 bits):
 *
 *   [0xAA][0x55][ID][LEN][SEQ][PAYLOAD (LEN bytes)][CHK]
 *
 *   CHK = XOR de todos los bytes desde ID hasta el último byte del payload
 *         (ID ^ LEN ^ SEQ ^ payload...). Los bytes de cabecera NO entran.
 *   SEQ = contador de 8 bits del emisor, +1 por trama enviada (cualquier ID).
 *         El receptor solo lo usa para estadística de tramas perdidas.
 *
 *   RPi -> ESP32:
 *     0x01 CMD_BASE  (8 B)  : v [m/s], w [rad/s]
 *     0x02 CMD_ARM   (20 B) : q1, q2, q3, q4 [rad], gripper [0 = abierto .. 1 = cerrado]
 *   ESP32 -> RPi (50 Hz):
 *     0x81 FB_BASE   (20 B) : v_FL, v_RL, v_FR, v_RR [m/s], gyro_z [rad/s]
 *     0x82 FB_ARM    (16 B) : q1, q2, q3, q4 medidos [rad]
 *
 * Watchdog: si pasan más de WATCHDOG_TIMEOUT_MS sin ninguna trama válida
 * (CMD_BASE o CMD_ARM), isAlive() devuelve false. También es false hasta
 * recibir la primera trama válida tras el arranque.
 * La RPi debe enviar CMD_BASE a >= 10 Hz (recomendado 20-50 Hz).
 *
 * Todo es no bloqueante: poll() procesa como máximo MAX_BYTES_PER_POLL bytes
 * y sendFrame() descarta la trama si el buffer TX no tiene espacio.
 */
#pragma once
#include "config.h"

namespace proto {
constexpr uint8_t  SOF1 = 0xAA;
constexpr uint8_t  SOF2 = 0x55;

constexpr uint8_t  ID_CMD_BASE = 0x01;
constexpr uint8_t  ID_CMD_ARM  = 0x02;
constexpr uint8_t  ID_FB_BASE  = 0x81;
constexpr uint8_t  ID_FB_ARM   = 0x82;

constexpr uint8_t  LEN_CMD_BASE = 8;
constexpr uint8_t  LEN_CMD_ARM  = 20;
constexpr uint8_t  LEN_FB_BASE  = 20;
constexpr uint8_t  LEN_FB_ARM   = 16;

constexpr uint8_t  MAX_PAYLOAD  = 20;
constexpr uint8_t  HEADER_SIZE  = 5;     // SOF1 SOF2 ID LEN SEQ
constexpr uint8_t  MAX_FRAME    = HEADER_SIZE + MAX_PAYLOAD + 1;

constexpr uint8_t  MAX_BYTES_PER_POLL = 96;
constexpr uint32_t INTERBYTE_TIMEOUT_US = 5000;   // trama a medias => resincronizar

// Longitud esperada de los comandos que acepta el ESP32 (0 = ID no válido)
inline uint8_t expectedRxLen(uint8_t id) {
  switch (id) {
    case ID_CMD_BASE: return LEN_CMD_BASE;
    case ID_CMD_ARM:  return LEN_CMD_ARM;
    default:          return 0;
  }
}
}  // namespace proto

class RpiLink {
public:
  void begin(HardwareSerial& port) {
    _port = &port;
    _port->setRxBufferSize(512);
    _port->setTxBufferSize(256);
    _port->begin(RPI_BAUD, SERIAL_8N1, PIN_RPI_RX, PIN_RPI_TX);
    _state = S_SOF1;
    _haveValid = false;
  }

  // ---- Recepción: llamar en cada iteración de loop() -----------------------
  void poll() {
    const uint32_t nowUs = micros();
    uint8_t n = 0;
    while (n < proto::MAX_BYTES_PER_POLL && _port->available() > 0) {
      const int r = _port->read();
      if (r < 0) break;
      n++;
      // Trama a medias y silencio largo: descartar y buscar nueva cabecera
      if (_state != S_SOF1 && (uint32_t)(nowUs - _lastByteUs) > proto::INTERBYTE_TIMEOUT_US) {
        _state = S_SOF1;
        _rxTimeouts++;
      }
      _lastByteUs = nowUs;
      feed((uint8_t)r);
    }
  }

  // Devuelven true una sola vez por trama nueva (la última recibida gana)
  bool takeBase(float& v, float& w) {
    if (!_newBase) return false;
    v = _cmdV; w = _cmdW; _newBase = false;
    return true;
  }
  bool takeArm(float q[4], float& gripper) {
    if (!_newArm) return false;
    for (uint8_t i = 0; i < 4; i++) q[i] = _cmdQ[i];
    gripper = _cmdGrip; _newArm = false;
    return true;
  }

  // ---- Watchdog ------------------------------------------------------------
  bool isAlive(uint32_t nowMs) const {
    return _haveValid && (uint32_t)(nowMs - _lastValidMs) <= WATCHDOG_TIMEOUT_MS;
  }

  // ---- Transmisión (no bloqueante) -----------------------------------------
  bool sendBase(const float vWheel[4], float gyroZ) {
    float p[5] = { vWheel[0], vWheel[1], vWheel[2], vWheel[3], gyroZ };   // FL, RL, FR, RR, gz
    return sendFrame(proto::ID_FB_BASE, (const uint8_t*)p, proto::LEN_FB_BASE);
  }
  bool sendArm(const float q[4]) {
    float p[4] = { q[0], q[1], q[2], q[3] };
    return sendFrame(proto::ID_FB_ARM, (const uint8_t*)p, proto::LEN_FB_ARM);
  }

  // ---- Estadísticas --------------------------------------------------------
  uint32_t rxOk()       const { return _rxOk; }
  uint32_t rxBadChk()   const { return _rxBadChk; }
  uint32_t rxBadLen()   const { return _rxBadLen; }
  uint32_t rxLost()     const { return _rxLost; }
  uint32_t rxTimeouts() const { return _rxTimeouts; }
  uint32_t txDrops()    const { return _txDrops; }

private:
  enum State : uint8_t { S_SOF1, S_SOF2, S_ID, S_LEN, S_SEQ, S_PAYLOAD, S_CHK };

  // Máquina de estados: un byte por llamada
  void feed(uint8_t b) {
    switch (_state) {
      case S_SOF1:
        if (b == proto::SOF1) _state = S_SOF2;
        break;
      case S_SOF2:
        if (b == proto::SOF2)      _state = S_ID;
        else if (b == proto::SOF1) _state = S_SOF2;   // AA AA 55 ...
        else                       _state = S_SOF1;
        break;
      case S_ID:
        _id = b; _chk = b; _state = S_LEN;
        break;
      case S_LEN:
        _len = b; _chk ^= b;
        if (proto::expectedRxLen(_id) == 0 || _len != proto::expectedRxLen(_id)) {
          _rxBadLen++;
          _state = (b == proto::SOF1) ? S_SOF2 : S_SOF1;
        } else {
          _state = S_SEQ;
        }
        break;
      case S_SEQ:
        _seq = b; _chk ^= b; _idx = 0; _state = S_PAYLOAD;
        break;
      case S_PAYLOAD:
        _buf[_idx++] = b; _chk ^= b;
        if (_idx >= _len) _state = S_CHK;
        break;
      case S_CHK:
        if (b == _chk) handleFrame();
        else           _rxBadChk++;
        _state = S_SOF1;
        break;
    }
  }

  void handleFrame() {
    if (_haveSeq) _rxLost += (uint8_t)(_seq - _lastSeq - 1);
    _lastSeq = _seq; _haveSeq = true;

    if (_id == proto::ID_CMD_BASE) {
      memcpy(&_cmdV, _buf + 0, 4);
      memcpy(&_cmdW, _buf + 4, 4);
      _newBase = true;
    } else if (_id == proto::ID_CMD_ARM) {
      memcpy(_cmdQ, _buf, 16);
      memcpy(&_cmdGrip, _buf + 16, 4);
      _newArm = true;
    }
    _rxOk++;
    _lastValidMs = millis();
    _haveValid = true;
  }

  bool sendFrame(uint8_t id, const uint8_t* payload, uint8_t len) {
    const uint8_t size = proto::HEADER_SIZE + len + 1;
    if ((int)_port->availableForWrite() < (int)size) { _txDrops++; return false; }
    uint8_t f[proto::MAX_FRAME];
    f[0] = proto::SOF1; f[1] = proto::SOF2;
    f[2] = id; f[3] = len; f[4] = _txSeq++;
    memcpy(f + proto::HEADER_SIZE, payload, len);
    uint8_t chk = 0;
    for (uint8_t i = 2; i < proto::HEADER_SIZE + len; i++) chk ^= f[i];
    f[proto::HEADER_SIZE + len] = chk;
    _port->write(f, size);
    return true;
  }

  HardwareSerial* _port = nullptr;

  // Parser
  State    _state = S_SOF1;
  uint8_t  _id = 0, _len = 0, _seq = 0, _chk = 0, _idx = 0;
  uint8_t  _buf[proto::MAX_PAYLOAD];
  uint32_t _lastByteUs = 0;

  // Últimos comandos
  float _cmdV = 0, _cmdW = 0, _cmdQ[4] = {0, 0, 0, 0}, _cmdGrip = 0;
  bool  _newBase = false, _newArm = false;

  // Watchdog y secuencia
  uint32_t _lastValidMs = 0;
  bool     _haveValid = false;
  uint8_t  _lastSeq = 0, _txSeq = 0;
  bool     _haveSeq = false;

  // Estadísticas
  uint32_t _rxOk = 0, _rxBadChk = 0, _rxBadLen = 0, _rxLost = 0, _rxTimeouts = 0, _txDrops = 0;
};
