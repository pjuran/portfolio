#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#include "Adafruit_VL53L0X.h"
#include <NewPing.h>

// Nastavení WiFi Access Pointu
const char *ssid = "Tym_3_Vozidlo_Autonomni";
const char *password = "Tym_3_A15151110101";

// Nastavení UDP
WiFiUDP udp;
const int udpPort = 1234;
char packetBuffer[255];
IPAddress clientIP;    
uint16_t clientPort = 0;

// Piny Motorů
const int IN1 = 4;
const int IN2 = 16;
const int IN3 = 17;
const int IN4 = 33;
const int pwmFreq = 5000;
const int pwmResolution = 8;

// Senzor 1: MPU-6050 
const int MPU_addr = 0x68;
int16_t AcX, AcY, AcZ, Tmp, GyX, GyY, GyZ;

// Senzor 2: VL53L0X 
#define I2C2_SDA 32
#define I2C2_SCL 14
Adafruit_VL53L0X lox = Adafruit_VL53L0X();

// Senzor 3: Ultrazvuk HY-SRF05 
#define pinTrigger    5
#define pinEcho       18
#define maxVzdalenost 450
NewPing sonar(pinTrigger, pinEcho, maxVzdalenost);

// Senzor 4: 5-kanálový IR senzor sledování čáry
const int IR1 = 19; // Úplně vlevo
const int IR2 = 23; // Vlevo
const int IR3 = 34; // Střed
const int IR4 = 35; // Vpravo
const int IR5 = 36; // Úplně vpravo

// Časovač pro odesílání telemetrie 
unsigned long lastSensorTime = 0;
const int sensorInterval = 100; // Odeslání dat každých 100 ms (10 Hz)

void setup() {
  Serial.begin(115200);
  Serial.println("\n--- Startuji ESP32 Robot OS ---");

  // IR senzory jako vstupy
  pinMode(IR1, INPUT);
  pinMode(IR2, INPUT);
  pinMode(IR3, INPUT);
  pinMode(IR4, INPUT);
  pinMode(IR5, INPUT);

  // Motory
  ledcAttach(IN1, pwmFreq, pwmResolution); ledcAttach(IN2, pwmFreq, pwmResolution);
  ledcAttach(IN3, pwmFreq, pwmResolution); ledcAttach(IN4, pwmFreq, pwmResolution);
  setMotor(0, IN1, IN2); setMotor(0, IN3, IN4);

  // MPU-6050
  Wire.begin();
  Wire.beginTransmission(MPU_addr); Wire.write(0x6B); Wire.write(0); Wire.endTransmission(true);

  // VL53L0X
  Wire1.begin(I2C2_SDA, I2C2_SCL);
  if (!lox.begin(0x29, false, &Wire1)) Serial.println("VL53L0X nenalezen!");

  // WiFi AP a UDP
  WiFi.softAP(ssid, password);
  WiFi.setSleep(false);
  udp.begin(udpPort);
}

void setMotor(int speed, int pinA, int pinB) {
  speed = constrain(speed, -255, 255);
  if (speed > 0) { ledcWrite(pinA, speed); ledcWrite(pinB, 0); }
  else if (speed < 0) { ledcWrite(pinA, 0); ledcWrite(pinB, -speed); }
  else { ledcWrite(pinA, 0); ledcWrite(pinB, 0); }
}

void loop() {
  // 1. PŘÍJEM ŘÍZENÍ MOTORŮ Z PC 
  int packetSize = udp.parsePacket();
  if (packetSize) {
    clientIP = udp.remoteIP();
    clientPort = udp.remotePort();

    int len = udp.read(packetBuffer, 255);
    if (len > 0) packetBuffer[len] = '\0';
   
    int leftSpeed = 0, rightSpeed = 0;
    // Očekáváme povel např. "L:200,R:200"
    if (sscanf(packetBuffer, "L:%d,R:%d", &leftSpeed, &rightSpeed) == 2) {
      setMotor(leftSpeed, IN1, IN2);
      setMotor(rightSpeed, IN3, IN4);
    }
  }

  // 2. ČTENÍ VŠECH SENZORŮ A ODESLÁNÍ DO PC 
  if (millis() - lastSensorTime >= sensorInterval) {
    lastSensorTime = millis();

    // Čtení čáry (HIGH/LOW)
    int s1 = digitalRead(IR1); int s2 = digitalRead(IR2); int s3 = digitalRead(IR3);
    int s4 = digitalRead(IR4); int s5 = digitalRead(IR5);

    // Ostatní senzory
    int ultraDist = sonar.ping_cm();
    VL53L0X_RangingMeasurementData_t measure;
    lox.rangingTest(&measure, false);
    int laserDist = (measure.RangeStatus != 4) ? measure.RangeMilliMeter : -1;

    Wire.beginTransmission(MPU_addr); Wire.write(0x3B); Wire.endTransmission(false);
    Wire.requestFrom(MPU_addr, 14, true);
    AcX = Wire.read()<<8 | Wire.read(); AcY = Wire.read()<<8 | Wire.read(); AcZ = Wire.read()<<8 | Wire.read();
    Tmp = Wire.read()<<8 | Wire.read();
    GyX = Wire.read()<<8 | Wire.read(); GyY = Wire.read()<<8 | Wire.read(); GyZ = Wire.read()<<8 | Wire.read();
    float tempC = Tmp / 340.00 + 36.53;

    // Odeslání dat do PC (Pokud už PC něco poslalo)
    if (clientPort != 0) {
      char sensorData[128];
      snprintf(sensorData, sizeof(sensorData), "S:U%d,L%d,Ax%d,Ay%d,Az%d,T%.1f,Gx%d,Gy%d,Gz%d,IR:%d%d%d%d%d",
               ultraDist, laserDist, AcX, AcY, AcZ, tempC, GyX, GyY, GyZ, s1, s2, s3, s4, s5);

      udp.beginPacket(clientIP, clientPort);
      udp.print(sensorData);
      udp.endPacket();
    }
  }
}
