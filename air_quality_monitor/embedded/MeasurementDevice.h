#ifndef MeasurementDevice_H
#define MeasurementDevice_H

#include <stdbool.h>

typedef enum State {
  enabled = 1,
  disabled = 0
} Digital_states;

struct PM {
  float pm1;
  float pm25;
  float pm4;
  float pm10;
};

/*
    Inicializační funkce
*/

void MeasurementDevice_Inicialization(void);

/*
    Jednotlivé funkce, které se starají o získávání dat ze senzorů
*/

float MeasurementDevice_GetTemperature(void);
float MeasurementDevice_GetHumidity(void);
float MeasurementDevice_GetPressure(void);
float MeasurementDevice_GetCO2(void);
float MeasurementDevice_GetCO(void);
float MeasurementDevice_GetNO2(void);
float MeasurementDevice_GetNH3(void);
float MeasurementDevice_GetH2(void);
float MeasurementDevice_GetC2H5OH(void);
float MeasurementDevice_GetCH4(void);
float MeasurementDevice_GetOzone(void);

/*
    Ovládání žárovek na panelu, řízení PWM signálu ventilátoru
*/

void MeasurementDevice_Digital_SH1(Digital_states State);
void MeasurementDevice_Digital_SH2(Digital_states State);
void MeasurementDevice_PWM_Fan(Digital_states State);


/*
    Funkce pro čtení vstupů - tlačítka
*/

bool MeasurementDevice_GetDigitalSW(int SW);

#endif