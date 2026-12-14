/**
 * config.h — Configuración global del firmware (ESP32-S3)
 * Manipulador móvil 4WD skid-steering + brazo 4 GDL + gripper
 *
 * TODO lo que depende del hardware físico está AQUÍ. Los valores marcados
 * con [AJUSTAR] son valores iniciales razonables, no medidos.
 *
 * Supuesto de pines: módulo ESP32-S3 SIN PSRAM octal (p. ej. WROOM-1-N8/N16),
 * por lo que GPIO33–37 están libres. Si usas un módulo N8R8/N16R8 (PSRAM
 * octal), GPIO33–37 NO están disponibles: remapea PIN_MOT_* aquí.
 */
#pragma once
#include <Arduino.h>
#include <cmath>
#include <cstring>

#define DEBUG_SERIAL 0        // 1 = diagnóstico por USB-CDC (Serial) cada 1 s

// ============================================================================
// Utilidades
// ============================================================================
constexpr float PI_F      = 3.14159265358979f;
constexpr float TWO_PI_F  = 6.28318530717959f;
constexpr inline float deg2rad(float d) { return d * (PI_F / 180.0f); }
inline float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

// ============================================================================
// Temporización
// ============================================================================
constexpr uint32_t CONTROL_PERIOD_US   = 20000UL;   // 50 Hz
constexpr float    CONTROL_DT_S        = 0.020f;    // dt nominal = 20 ms
constexpr uint32_t WATCHDOG_TIMEOUT_MS = 200;       // sin tramas válidas -> motores a 0

// ============================================================================
// Pines ESP32-S3
// ============================================================================
// --- UART hacia Raspberry Pi 4B (UART1 ruteada a GPIO43/44 por la matriz) ---
// Depura por el puerto USB nativo (USB-CDC), no por el UART0 de la placa.
constexpr int      PIN_RPI_RX = 44;   // <- TX de la RPi (GPIO14 / pin 8)
constexpr int      PIN_RPI_TX = 43;   // -> RX de la RPi (GPIO15 / pin 10)
constexpr uint32_t RPI_BAUD   = 115200;

// --- I2C (MPU6050) ---
constexpr int PIN_I2C_SDA = 8;
constexpr int PIN_I2C_SCL = 9;

// --- Ruedas: índice 0..3 = FL, RL, FR, RR ---
constexpr uint8_t NUM_WHEELS = 4;
enum : uint8_t { W_FL = 0, W_RL = 1, W_FR = 2, W_RR = 3 };

constexpr uint8_t PIN_ENC_A[NUM_WHEELS] = {  6, 10, 12, 14 };
constexpr uint8_t PIN_ENC_B[NUM_WHEELS] = {  7, 11, 13, 15 };

// TB6612FNG #1 = lado izquierdo (FL, RL), TB6612FNG #2 = lado derecho (FR, RR)
constexpr uint8_t PIN_MOT_PWM[NUM_WHEELS] = { 16, 21, 35, 38 };
constexpr uint8_t PIN_MOT_IN1[NUM_WHEELS] = { 17, 33, 36, 39 };
constexpr uint8_t PIN_MOT_IN2[NUM_WHEELS] = { 18, 34, 37, 40 };
constexpr uint8_t PIN_TB_STBY             = 41;   // STBY de ambos drivers unido

// Signos: deben cumplir que PWM positivo => giro "adelante" => cuentas positivas.
// [AJUSTAR] en la puesta en marcha (ruedas en el aire). Si el signo del encoder
// no coincide con el del motor, el PID realimenta en positivo y se embala.
constexpr int8_t ENC_SIGN[NUM_WHEELS]   = { 1, 1, 1, 1 };
constexpr int8_t MOTOR_SIGN[NUM_WHEELS] = { 1, 1, 1, 1 };

// --- Brazo: ADC1 (GPIO1–10) para los potenciómetros coaxiales ---
constexpr uint8_t ARM_NUM_JOINTS = 4;
constexpr uint8_t PIN_ARM_ADC[ARM_NUM_JOINTS]   = { 1, 2, 4, 5 };
constexpr uint8_t PIN_ARM_SERVO[ARM_NUM_JOINTS] = { 42, 47, 48, 3 };
constexpr uint8_t PIN_GRIPPER_SERVO             = 46;

// ============================================================================
// Parámetros físicos (tracción)
// ============================================================================
constexpr float WHEEL_RADIUS_M = 0.040f;   // r
constexpr float TRACK_WIDTH_M  = 0.165f;   // B (ancho de vía)
constexpr float CHI            = 1.35f;    // factor skid-steering (B_efectivo = chi * B)

// Encoders JGA25-370: [AJUSTAR] PPR por canal en el eje del motor y reductora
constexpr float ENC_PPR_MOTOR        = 11.0f;   // pulsos por canal por vuelta del motor
constexpr float GEAR_RATIO           = 34.0f;   // relación de la caja
constexpr float ENC_COUNTS_PER_REV   = ENC_PPR_MOTOR * 4.0f * GEAR_RATIO;  // decodificación x4
constexpr float ENC_RAD_PER_COUNT    = TWO_PI_F / ENC_COUNTS_PER_REV;

// Límites de rueda [AJUSTAR]
constexpr float WHEEL_OMEGA_MAX = 18.0f;   // rad/s (~0.72 m/s con r = 0.04)
constexpr float WHEEL_ACCEL_MAX = 80.0f;   // rad/s^2 (rampa de referencia)
constexpr float SPEED_LPF_ALPHA = 0.6f;    // filtro 1er orden de velocidad medida (0..1)

// ============================================================================
// Actuación PWM de motores (TB6612FNG)
// ============================================================================
constexpr uint32_t MOTOR_PWM_FREQ_HZ   = 20000;   // fuera del rango audible
constexpr int16_t  MOTOR_PWM_MAX       = 255;
constexpr float    MOTOR_PWM_DEADZONE  = 35.0f;   // [AJUSTAR] PWM mínimo que mueve la rueda
constexpr float    MOTOR_PWM_MIN_ACTIVE = 2.0f;   // salida PID por debajo de esto => 0
constexpr bool     MOTOR_BRAKE_ON_STOP = true;    // true: freno (IN1=IN2=H); false: libre
constexpr float    STOP_REF_EPS        = 0.05f;   // rad/s: referencia ~0
constexpr float    STOP_MEAS_EPS       = 0.50f;   // rad/s: rueda ~parada

// ============================================================================
// PID de velocidad de rueda (salida en unidades PWM, antes de zona muerta)
// ============================================================================
constexpr float PID_KP     = 6.0f;                          // [AJUSTAR]
constexpr float PID_KI     = 20.0f;                         // [AJUSTAR]
constexpr float PID_KD     = 0.0f;                          // [AJUSTAR]
constexpr float PID_KFF    = (float)MOTOR_PWM_MAX / WHEEL_OMEGA_MAX;  // feedforward
constexpr float PID_OUT_MAX = (float)MOTOR_PWM_MAX;
constexpr float PID_D_FILTER_ALPHA = 0.3f;

// ============================================================================
// Brazo — límites articulares y calibración
// ============================================================================
// [AJUSTAR] rango mecánico real de cada articulación (rad)
constexpr float JOINT_Q_MIN[ARM_NUM_JOINTS] = { deg2rad(-90.0f), deg2rad(-90.0f), deg2rad(-90.0f), deg2rad(-90.0f) };
constexpr float JOINT_Q_MAX[ARM_NUM_JOINTS] = { deg2rad( 90.0f), deg2rad( 90.0f), deg2rad( 90.0f), deg2rad( 90.0f) };

// Calibración ADC (en mV, con analogReadMilliVolts): lectura del potenciómetro
// cuando la articulación está en Q_MIN y en Q_MAX. [AJUSTAR] midiendo en robot.
// Alimenta los pots a 3.3 V y pon 100 nF en cada pin ADC.
constexpr float ADC_MV_AT_QMIN[ARM_NUM_JOINTS] = {  400.0f,  400.0f,  400.0f,  400.0f };
constexpr float ADC_MV_AT_QMAX[ARM_NUM_JOINTS] = { 2800.0f, 2800.0f, 2800.0f, 2800.0f };
constexpr float ADC_MV_VALID_MIN = 100.0f;    // fuera de [min,max] => fallo de sensor
constexpr float ADC_MV_VALID_MAX = 3200.0f;

constexpr uint8_t  ADC_OVERSAMPLE       = 4;      // lecturas por canal por muestra
constexpr uint8_t  ADC_WINDOW           = 16;     // media móvil (muestras)
constexpr uint32_t ADC_SAMPLE_PERIOD_US = 4000;   // 250 Hz -> ventana de 64 ms

// Mapeo ángulo articular -> ancho de pulso del servo (us). Invertir = intercambiar.
constexpr float SERVO_US_AT_QMIN[ARM_NUM_JOINTS] = {  500.0f,  500.0f,  500.0f,  500.0f };
constexpr float SERVO_US_AT_QMAX[ARM_NUM_JOINTS] = { 2500.0f, 2500.0f, 2500.0f, 2500.0f };
constexpr int   SERVO_US_ABS_MIN = 500;
constexpr int   SERVO_US_ABS_MAX = 2500;

// Perfil de movimiento suave (rampa de velocidad con aceleración limitada)
constexpr float ARM_V_MAX[ARM_NUM_JOINTS] = { 1.0f, 1.0f, 1.0f, 1.5f };   // rad/s
constexpr float ARM_A_MAX[ARM_NUM_JOINTS] = { 3.0f, 3.0f, 3.0f, 4.0f };   // rad/s^2

// Lazo externo con el potenciómetro coaxial: corrige el comando del servo
constexpr float ARM_CORR_KP         = 0.4f;
constexpr float ARM_CORR_KI         = 1.5f;              // 1/s
constexpr float ARM_CORR_MAX        = deg2rad(8.0f);     // corrección máxima
constexpr float ARM_CORR_ACTIVE_ERR = deg2rad(15.0f);    // integra solo si |e| < esto

// Gripper (microservo): comando normalizado 0 = abierto, 1 = cerrado
constexpr float GRIPPER_US_OPEN   = 1000.0f;   // [AJUSTAR]
constexpr float GRIPPER_US_CLOSED = 2000.0f;   // [AJUSTAR]
constexpr float GRIPPER_RATE      = 2.0f;      // unidades/s (recorrido completo en 0.5 s)

// ============================================================================
// IMU MPU6050
// ============================================================================
constexpr uint8_t  MPU_ADDR            = 0x68;    // AD0 a GND
constexpr uint32_t I2C_CLOCK_HZ        = 400000;
constexpr float    MPU_GYRO_LSB_PER_DPS = 65.5f;  // rango +-500 dps
constexpr uint8_t  MPU_CAL_SAMPLES     = 100;
constexpr uint8_t  MPU_CAL_PERIOD_MS   = 5;
constexpr float    MPU_CAL_MAX_STD_DPS = 1.0f;    // si hay más ruido => el robot se movió
constexpr int8_t   GYRO_Z_SIGN         = 1;       // +1 si gyro_z>0 gira antihorario visto desde arriba
