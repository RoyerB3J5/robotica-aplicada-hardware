// Libraries
#include "RPi_Pico_TimerInterrupt.h"
#include <Servo.h>
#include <Wire.h>

#define PIN_SERVO_1 16
#define PIN_RELAY_PWR 17

#define SAMPLING_FREQUENCY 100
#define MAX_RECORDING_TIME  10 // [s]
#define J1_SERVO_MIN 0
#define J1_SERVO_MAX 180

const int sample_period = 1000000 / SAMPLING_FREQUENCY;
const int playback_period = sample_period / 10;
const int max_samples = MAX_RECORDING_TIME * SAMPLING_FREQUENCY;

Servo j1_servo;


// Variables
int j1_pos[max_samples] = {};
int j1_min, j1_max;
bool record_flag = false;
bool playback_flag = false;
float playback_speed = 1.00; // Range from 0.1 to 10
volatile int playback_trigger = 0;
volatile int playback_counter = 0;
int i = 0;
bool first = true;

RPI_PICO_Timer Timer_Sampling(0);
RPI_PICO_Timer Timer_Playback(1);
RPI_PICO_Timer Timer_Plotter(2);

void CalibrationProcedure()
{
  Serial.println("Starting Calibration Procedure");
  j1_servo.write(0);
  delay(1000);
  int sum = 0;
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  j1_min = sum / 5;
  sum = 0;
  j1_servo.write(180);
  delay(1000);
  sum = 0;
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  sum += analogRead(26);
  delay(20);
  j1_max = sum / 5;
  Serial.println("Calibration Procedure Ended");
  j1_servo.write(90);
  delay(1000);
}

bool TimerHandlerSampling(struct repeating_timer *t)
{
  (void) t;
  if (first == true)
  {
    //Serial.println("Starting to record");
    first = false;
  }
  if (record_flag == true)
  {
    if (i > max_samples)
    {
      //Serial.println("Recording done");
      record_flag = false;
      first = true;
      return true;
    }
    j1_pos[i] = analogRead(26);
    i++;
  }

  return true;
}


bool TimerHandlerPlayback(struct repeating_timer *t)
{
  (void) t;
  if (first == true && playback_flag == true)
  {
    digitalWrite(PIN_RELAY_PWR, HIGH);
    //Serial.println("Starting playback");
    first = false;
  }
  if (playback_flag == true)
  {
    playback_trigger++;
    if (playback_trigger >= (1 / playback_speed) * 10)
    {
      playback_trigger = 0;
      j1_servo.write(map(j1_pos[playback_counter], j1_min, j1_max, J1_SERVO_MIN, J1_SERVO_MAX));
      playback_counter++;
      if(playback_counter >= max_samples) playback_counter = 0;
    }
  }

  return true;
}

bool Plot(struct repeating_timer *t)
{
  (void) t;

  Serial.print("Potentiometer1:");
  Serial.println(analogRead(26));

  return true;
}

void PrintSetup()
{
  Serial.println("Current setup:");
  Serial.print("Sample period: ");
  Serial.println(sample_period);
  Serial.print("Playback period: ");
  Serial.println(playback_period);
  Serial.print("Max samples: ");
  Serial.println(max_samples);
}

void setup() {
  // put your setup code here, to run once:
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(PIN_RELAY_PWR, OUTPUT);
  delay(15000);
  digitalWrite(PIN_RELAY_PWR, HIGH);
  delay(500);
  j1_servo.attach(PIN_SERVO_1, 500, 2500);
  CalibrationProcedure();
  delay(500);
  digitalWrite(PIN_RELAY_PWR, LOW);
  delay(500);
  //Serial.println("Starting the recording sequence that will last 5 seconds");
  record_flag = true;
  digitalWrite(PIN_RELAY_PWR, LOW);
  //delay(500);
  //PrintSetup();
  //delay(1000);

  // Interval in microsecs
  if (Timer_Sampling.attachInterruptInterval(sample_period, TimerHandlerSampling))
  {
    //Serial.print(F("Starting Sampling Timer OK, millis() = ")); Serial.println(millis());
  }
  //else
    //Serial.println(F("Can't set Sampling Timer. Select another freq. or timer"));

  // Interval in microsecs
  if (Timer_Playback.attachInterruptInterval(playback_period, TimerHandlerPlayback))
  {
    //Serial.print(F("Starting Playback Timer OK, millis() = ")); Serial.println(millis());
  }
  //else
    //Serial.println(F("Can't set Playback Timer. Select another freq. or timer"));
  // Interval in microsecs
  if (Timer_Plotter.attachInterruptInterval(50000, Plot))
  {
    //Serial.print(F("Starting Playback Timer OK, millis() = ")); Serial.println(millis());
  }
  
  
}

void loop() {
  // put your main code here, to run repeatedly:
  if (record_flag == false) playback_flag = true;
}
