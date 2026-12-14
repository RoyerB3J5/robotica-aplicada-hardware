/**
 * firmware_robot_4wd.ino — ESP32-S3
 * Manipulador móvil 4WD skid-steering + brazo 4 GDL + gripper
 *
 * Arduino IDE: placa "ESP32S3 Dev Module", "USB CDC On Boot: Enabled" si quieres
 * depurar por el USB nativo. Librería requerida: ESP32Servo.
 * Los .h deben estar en la misma carpeta que este .ino (nombre de carpeta =
 * firmware_robot_4wd).
 *
 * Arquitectura (todo no bloqueante tras setup()):
 *   loop():  poll UART -> aplicar comandos -> watchdog -> muestreo ADC -> tick 50 Hz
 *   tick():  gyro_z -> PID ruedas -> brazo -> telemetría FB_BASE + FB_ARM
 */
#include "config.h"
#include "imu_mpu6050.h"
#include "encoders_pid.h"
#include "brazo_servos.h"
#include "serial_protocol.h"

Drivetrain  drivetrain;
RobotArm    arm;
MPU6050Gyro imu;
RpiLink     rpi;

static uint32_t nextTickUs = 0;
static uint32_t lastTickUs = 0;

#if DEBUG_SERIAL
static uint32_t nextDebugMs = 0;
#endif

static inline bool allFinite(const float* x, uint8_t n) {
  for (uint8_t i = 0; i < n; i++) if (!std::isfinite(x[i])) return false;
  return true;
}

// ----------------------------------------------------------------------------
// Lazo de control a 50 Hz
// ----------------------------------------------------------------------------
static void controlTick(float dt) {
  imu.update();                 // gyro_z [rad/s]
  drivetrain.update(dt);        // velocidades + 4 PID + PWM
  arm.update(dt);               // perfil suave + lazo externo + servos

  float vWheel[NUM_WHEELS];
  float qMeas[ARM_NUM_JOINTS];
  drivetrain.getLinearVel(vWheel);
  arm.getMeasured(qMeas);

  rpi.sendBase(vWheel, imu.gyroZ());   // FB_BASE
  rpi.sendArm(qMeas);                  // FB_ARM
}

// ----------------------------------------------------------------------------
void setup() {
#if DEBUG_SERIAL
  Serial.begin(115200);
#endif

  drivetrain.begin();           // motores con PWM = 0 desde el primer instante

  const bool imuOk = imu.begin();
  if (imuOk) imu.calibrate();   // ~0.5 s: el robot debe estar quieto al encender
#if DEBUG_SERIAL
  Serial.printf("IMU ok=%d calibrada=%d bias=%.3f dps\n", imuOk, imu.calibrated(), imu.biasDps());
#endif

  arm.begin();                  // lee potenciómetros; setpoint inicial = posición medida
  rpi.begin(Serial1);

  lastTickUs = micros();
  nextTickUs = lastTickUs + CONTROL_PERIOD_US;
}

void loop() {
  // 1) Recepción y aplicación de comandos
  rpi.poll();

  float v, w;
  if (rpi.takeBase(v, w)) {
    const float c[2] = { v, w };
    if (allFinite(c, 2)) drivetrain.setTwist(v, w);
  }
  float q[ARM_NUM_JOINTS], g;
  if (rpi.takeArm(q, g)) {
    if (allFinite(q, ARM_NUM_JOINTS) && std::isfinite(g)) arm.setTargets(q, g);
  }

  // 2) Watchdog: se evalúa en cada iteración de loop() (no solo a 50 Hz)
  if (!rpi.isAlive(millis())) {
    drivetrain.stop();          // PWM = 0 en los 4 motores
    arm.hold();                 // frena el brazo suavemente y mantiene posición
  }

  // 3) Muestreo ADC del brazo (solo actúa cuando toca)
  const uint32_t nowUs = micros();
  arm.sampleAdc(nowUs);

  // 4) Tick de control a 50 Hz con corrección de deriva
  if ((int32_t)(nowUs - nextTickUs) >= 0) {
    nextTickUs += CONTROL_PERIOD_US;
    if ((int32_t)(nowUs - nextTickUs) >= 0) nextTickUs = nowUs + CONTROL_PERIOD_US;  // sobrecarga: resync

    float dt = (float)(nowUs - lastTickUs) * 1e-6f;
    lastTickUs = nowUs;
    dt = clampf(dt, 0.5f * CONTROL_DT_S, 2.0f * CONTROL_DT_S);
    controlTick(dt);
  }

#if DEBUG_SERIAL
  if ((int32_t)(millis() - nextDebugMs) >= 0) {
    nextDebugMs = millis() + 1000;
    Serial.printf("alive=%d rxOk=%lu chk=%lu lost=%lu | w=[%.2f %.2f %.2f %.2f] pwm=[%d %d %d %d] gz=%.3f | q=%.1f %.1f %.1f %.1f deg\n",
      rpi.isAlive(millis()), rpi.rxOk(), rpi.rxBadChk(), rpi.rxLost(),
      drivetrain.omega(0), drivetrain.omega(1), drivetrain.omega(2), drivetrain.omega(3),
      drivetrain.pwm(0), drivetrain.pwm(1), drivetrain.pwm(2), drivetrain.pwm(3),
      imu.gyroZ(),
      arm.setpoint(0) * 57.2958f, arm.setpoint(1) * 57.2958f, arm.setpoint(2) * 57.2958f, arm.setpoint(3) * 57.2958f);
  }
#endif
}
