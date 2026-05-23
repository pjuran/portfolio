#include "MeasurementDevice.h"

//
// Připojení potřebných knihoven
//

#include <math.h>
#include <Wire.h>
#include <SPI.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include "DFRobot_MICS.h"
#include <ErriezMHZ19B.h>
#include <SoftwareSerial.h>
#include <sps30.h>

//
// I2C HEX Adresa senzoru BME280
//

#define BME280_ADRESA (0x76)
#define mhzSerial Serial2

#define CALIBRATION_TIME 0

//
// Deklarace jednotlivých proměnných
//

const float referenceVoltage = 3.3;
const int PWM_Channel = 0;
const int PWM_Freq = 5000;
const int PWM_Res = 8;

//
// Deklarace knihovny + objekty
//

Adafruit_BME280 Modul_BME280;
DFRobot_MICS_I2C mics(&Wire, 0x75);
ErriezMHZ19B mhz19b(&mhzSerial);

//
// Struktura typu typedef enum s názvem Outputs,
// Definuje výstupní piny mikropočítače
//

typedef enum Outputs {
  SH1_PIN = 0,
  SH2_PIN = 32,
  Fan_PWM_PIN = 33
} Outputs_ESP32;

//
// Struktura typu typedef enum s názvem Inputs,
// Definuje vstupní piny mikropočítače
//

typedef enum Inputs {
  SW1_PIN = 26,
  SW2_PIN = 27,
  SW3_PIN = 14,
  SW4_PIN = 12,
  SW5_PIN = 13,
  A_O3_PIN = 34
} Inputs_ESP32;

//
// Základní a inicializační funkce knihovny
// Nutno použít ve funkci setup()
//

void MeasurementDevice_Inicialization() {

  pinMode(SW1_PIN, INPUT_PULLDOWN);
  pinMode(SW2_PIN, INPUT_PULLDOWN);
  pinMode(SW3_PIN, INPUT_PULLDOWN);
  pinMode(SW4_PIN, INPUT_PULLDOWN);
  pinMode(SW5_PIN, INPUT_PULLDOWN);

  pinMode(SH1_PIN, OUTPUT);
  pinMode(SH2_PIN, OUTPUT);
  pinMode(Fan_PWM_PIN, OUTPUT);

  sensirion_i2c_init();

  mhzSerial.begin(9600);

  ledcSetup(PWM_Channel, PWM_Freq, PWM_Res);
  ledcAttachPin(Fan_PWM_PIN, PWM_Channel);

  if (!Modul_BME280.begin(BME280_ADRESA)) {
    Serial.println("BME280 senzor nenalezen, zkontrolujte zapojeni!");
  }

  while (!mics.begin()) {
    Serial.println("Žádné připojené zařízení");
    delay(1000);
  }
  Serial.println("Zařízení úspěšně připojeno");

  uint8_t mode = mics.getPowerState();
  if (mode == SLEEP_MODE) {
    mics.wakeUpMode();
    Serial.println("Senzor probuzen");
  } else {
    Serial.println("Senzor je v režimu probuzení");
  }
  while (!mics.warmUpTime(CALIBRATION_TIME)) {
    Serial.println("Počkejte, prosím, až skončí zahřívací čas!");
    delay(1000);
  }
}

//
// Jednotlivé funkce pro získávání dat ze senzorů
//

float MeasurementDevice_GetTemperature() {
  return Modul_BME280.readTemperature();
}

float MeasurementDevice_GetHumidity() {
  return Modul_BME280.readHumidity();
}

float MeasurementDevice_GetPressure() {
  return Modul_BME280.readPressure() / 100.0F;
}

float MeasurementDevice_GetCO2() {
  return mhz19b.readCO2();
}

float MeasurementDevice_GetCO() {
  return mics.getGasData(CO);
}

float MeasurementDevice_GetNO2() {
  return mics.getGasData(NO2);
}

float MeasurementDevice_GetNH3() {
  return mics.getGasData(NH3);
}

float MeasurementDevice_GetH2() {
  return mics.getGasData(H2);
}

float MeasurementDevice_GetC2H5OH() {
  return mics.getGasData(C2H5OH);
}

float MeasurementDevice_GetCH4() {
  return mics.getGasData(CH4);
}

float MeasurementDevice_GetOzone() {
  float Analogvalue = analogRead(A_O3_PIN);
  Serial.print("Analogová hodnota: ");
  Serial.println(Analogvalue);
  float voltage_ozonpin = 2.5 + ((Analogvalue / 4095.0) * referenceVoltage);
  Serial.print("Na pinu je (+2,5V): ");
  Serial.println(voltage_ozonpin);
  float Rgas = ((100000 * 5) / voltage_ozonpin) - 100000;
  Serial.print("Rsgas je: ");
  Serial.println(Rgas);
  const int Rair = 10000;
  float S = Rgas / Rair;
  Serial.print("S je: ");
  Serial.println(S);
  float O3ppb = log(S) / 0.019;
  Serial.print("Hodnota ozonu v ppb je: ");
  Serial.println(O3ppb);

  float concentration_ugm3 = O3ppb * 1.96;
  Serial.print("Koncentrace v ug/m3 je: ");
  Serial.println(concentration_ugm3);


  return concentration_ugm3;
}

//
// Ovládání žárovek SH1 (Start měření) a SH2 (Stop měření) na panelu
//

void MeasurementDevice_Digital_SH1(Digital_states State) {
  if (State == enabled) {
    digitalWrite(SH1_PIN, HIGH);
  } else {
    digitalWrite(SH1_PIN, LOW);
  }
}

void MeasurementDevice_Digital_SH2(Digital_states State) {
  if (State == enabled) {
    digitalWrite(SH2_PIN, HIGH);
  } else {
    digitalWrite(SH2_PIN, LOW);
  }
}

//
// PEM řízení ventilátoru, náběh do hodnoty 120 a poté zase do 0.
//

void MeasurementDevice_PWM_Fan(Digital_states State) {
  int dutyCycle = 0;
  if (State == enabled) {
    while (dutyCycle <= 120) {
      ledcWrite(PWM_Channel, dutyCycle);
      dutyCycle += 5;
    }
  }

  else if (State == disabled) {
    while (dutyCycle >= 0) {
      ledcWrite(PWM_Channel, dutyCycle);
      dutyCycle -= 5;
    }
  }
}

//
// Funkce pro zjišťování sepnutého tlačítka
// Vrací hodnotu bool
//

bool MeasurementDevice_GetDigitalSW(int SW) {
  switch (SW) {
    case 1:
      if (digitalRead(SW1_PIN) == HIGH) {
        return HIGH;
      } else {
        return LOW;
      }
    case 2:
      if (digitalRead(SW2_PIN) == HIGH) {
        return HIGH;
      } else {
        return LOW;
      }
    case 3:
      if (digitalRead(SW3_PIN) == HIGH) {
        return HIGH;
      } else {
        return LOW;
      }
    case 4:
      if (digitalRead(SW4_PIN) == HIGH) {
        return HIGH;
      } else {
        return LOW;
      }
    case 5:
      if (digitalRead(SW5_PIN) == HIGH) {
        return HIGH;
      } else {
        return LOW;
      }
    default:
      break;
  }
}
