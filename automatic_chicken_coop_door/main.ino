#include <AccelStepper.h>
#include <BH1750.h>

#define dirPin 4
#define stepPin 6
#define lowerSensor 2
#define upperSensor 3
#define irSensor 5

BH1750 luxSenzor;
AccelStepper Motor = AccelStepper(AccelStepper::DRIVER, stepPin, dirPin);

bool zapnutiDolu = false;
bool zapnutiNahoru = false;
bool vypnuti = false;
bool spodnisensor = 0;
bool hornisensor = 0;

void setup() {
  pinMode(upperSensor, INPUT);
  pinMode(lowerSensor, INPUT);
  pinMode(irSensor, INPUT);
  Motor.setMaxSpeed(1800);
  spodnisensor = digitalRead(lowerSensor);
  hornisensor = digitalRead(upperSensor);
  luxSenzor.begin();
}

void loop() {
  uint16_t LightValue = luxSenzor.readLightLevel();
  spodnisensor = digitalRead(lowerSensor);
  hornisensor = digitalRead(upperSensor);

  if (digitalRead(irSensor) == LOW) {

    if (LightValue >= 30) {
      zapnutiNahoru = true;
    } else {
      zapnutiNahoru = false;
    }

    if (LightValue < 30) {
      zapnutiDolu = true;
    } else {
      zapnutiDolu = false;
    }

    if (zapnutiNahoru == true) {
      hornisensor = digitalRead(upperSensor);
      uint16_t LightValue = luxSenzor.readLightLevel();
      if (hornisensor == 0 && LightValue >= 30) {
        Motor.setSpeed(-1500);
        Motor.enableOutputs();
        Motor.runSpeed();
      }
      if (hornisensor == 1) {
        Motor.stop();
        Motor.disableOutputs();
      }
    } else {
      Motor.stop();
    }

    if (zapnutiDolu == true) {
      spodnisensor = digitalRead(lowerSensor);
      uint16_t LightValue = luxSenzor.readLightLevel();
      if (spodnisensor == 0 && LightValue < 30) {
        Motor.setSpeed(1500);
        Motor.enableOutputs();
        Motor.runSpeed();
      }
      if (spodnisensor == 1) {
        Motor.stop();
        Motor.disableOutputs();
      }
    } else {
      Motor.stop();
    }
  } else if (digitalRead(irSensor) == HIGH) {  // NECO SE NACHAZI MEZI DVIRKAMA
    zapnutiNahoru = false;
    zapnutiDolu = false;
    Motor.stop();
    Motor.disableOutputs();
    
  }
}