//
// Připojení knihovny pro měřicí systém
//

#include "MeasurementDevice.h"

//
// Připojení dalších potřebných knihoven
//

#include <WiFiManager.h>
#include <HTTPClient.h>
#include <TFT_eSPI.h>
#include "Free_Fonts.h"
#include <SPI.h>
#include <stdbool.h>
#include <sps30.h>

// 
// URL adresa k .php souboru, který zapisuje data do lokální databáze
//

String URL = "http://192.168.8.107/ESP32_merici_zarizeni/Odeslani_dat.php";

//
// Deklarace knihoven
//

HTTPClient http;

TFT_eSPI TFT_Disp = TFT_eSPI();

//
// Deklarace jednotlivých tasků (úloh)
//

void Task_Disp_Mainpage(void *pvParameters);
void Task_Switches(void *pvParameters);
void Task_Measuring(void *pvParameters);

//
// Deklarace funkcí
//

void Init_Function();
void Sps30_measurement();
void SendingtoDatabase();
void Wifi();

//
// Semafor
//

SemaphoreHandle_t Semaphore = NULL;

//
// Deklarace Handlerů pro jednotlivé tasky
//

TaskHandle_t Handler_Task_Disp_Mainpage = NULL;
TaskHandle_t Handler_Task_Switches = NULL;
TaskHandle_t Handler_Task_Measuring = NULL;

//
// Stavové proměnné
//

uint8_t State_var_measuring_delay = 0;  // krátkodobé meření (0), dlouhodobé měření (1)
uint8_t State_var_onoff = 0;            // Vypínač na panelu s klíčkem, vypnuto (0), zapnuto (1)
uint8_t State_var_start_measure = 0;    // tlačítko pro start měření
uint8_t State_var_stop_measure = 0;     // tlačítko pro stop měření
uint8_t State_var_reset = 0;            // tlačítko pro reset

uint8_t State_var_sh1 = 0;  // žárovka sh1
uint8_t State_var_sh2 = 0;  // žárovka sh2

//
// Globální proměrnné - komunikace mezi jednotlivými tasky
//

float temperature = 0;
float humidity = 0;
float pressure = 0;
float pm10 = 0;
float pm4 = 0;
float pm25 = 0;
float pm1 = 0;
float co2 = 0;
float co = 0;
float no2 = 0;
float nh3 = 0;
float h2 = 0;
float c2h5oh = 0;
float ch4 = 0;
float o3 = 0;

//
// Proměnné pro práci se senzorem SPS30
//

int16_t ret;
uint8_t auto_clean_days = 4;
uint32_t auto_clean;
struct sps30_measurement m;
char serial[SPS30_MAX_SERIAL_LEN];
uint16_t data_ready;

//
// Deklarace proměnné pro dlouhé měření - minuta
//

TickType_t longMeasureDelay = pdMS_TO_TICKS(60000);

//
// Funkce setup()
//

void setup() {

//
// Volání inicializační funkce
//

  Init_Function();
  Semaphore = xSemaphoreCreateMutex();

//
// Vypnutí žárovek
//

  MeasurementDevice_Digital_SH1(disabled);
  MeasurementDevice_Digital_SH2(disabled);

//
// Vytvoření tasků a definování všech parametrů, nastavení handlerů
//

  xTaskCreate(Task_Disp_Mainpage,             /* ukazatel na task */
              "Disp_Mainpage",                /* jmeno tasku pro ladeni - kernel awareness debugging */
              30000,                          /* velikost zasobniku = task stack size */
              (void *)NULL,                   /* pripadny parametr pro task = optional task startup argument */
              1,                              /* priorita tasku */
              &Handler_Task_Disp_Mainpage     /* pripadne handle na task, pokud ma byt vytvoreno */
  );
  xTaskCreate(Task_Switches,                  /* ukazatel na task */
              "Switches",                     /* jmeno tasku pro ladeni - kernel awareness debugging */
              10000,                          /* velikost zasobniku = task stack size */
              (void *)NULL,                   /* pripadny parametr pro task = optional task startup argument */
              1,                              /* priorita tasku */
              &Handler_Task_Switches          /* pripadne handle na task, pokud ma byt vytvoreno */
  );
  xTaskCreate(Task_Measuring,                 /* ukazatel na task */
              "Measuring",                    /* jmeno tasku pro ladeni - kernel awareness debugging */
              10000,                          /* velikost zasobniku = task stack size */
              (void *)NULL,                   /* pripadny parametr pro task = optional task startup argument */
              1,                              /* priorita tasku */
              &Handler_Task_Measuring         /* pripadne handle na task, pokud ma byt vytvoreno */
  );

//
// Suspendování (vypnutí) dvou tasků
//

  vTaskSuspend(Handler_Task_Disp_Mainpage);
  vTaskSuspend(Handler_Task_Measuring);
}

void loop() {

//
// Smyčka loop() je vždy prázdná
//

}

//
// Úloha pro ovládání displeje, řízena ovládána zároveň jedním semaforem, který si vyměňuje s úlohou měření
// Tato úloha je schopna vypisovat na naměřená data na displej,
// přičemž poté stále zobrazuje informace o měřicím systému - stav wifi, stav měření, aj.
//

void Task_Disp_Mainpage(void *pvParameters) {
  while (1) {
    if (xSemaphoreTake(Semaphore, pdMS_TO_TICKS(100)) == pdTRUE) {
      TFT_Disp.fillScreen(TFT_BLACK);
      TFT_Disp.setTextColor(TFT_WHITE);

      //
      // Sloupec 1
      //

      TFT_Disp.setCursor(0, 0);
      TFT_Disp.println("Teplota:");
      TFT_Disp.print(temperature);
      TFT_Disp.println(" stC");

      TFT_Disp.setCursor(0, 30);
      TFT_Disp.println("Vlhkost:");
      TFT_Disp.print(humidity);
      TFT_Disp.println(" %");

      TFT_Disp.setCursor(0, 60);
      TFT_Disp.println("Tlak:");
      TFT_Disp.print(pressure);
      TFT_Disp.println(" hPa");

      TFT_Disp.setCursor(0, 90);
      TFT_Disp.println("CO2:");
      TFT_Disp.print(co2);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(0, 120);
      TFT_Disp.println("PM10:");
      TFT_Disp.print(pm10);
      TFT_Disp.println(" ug/m3");

      TFT_Disp.setCursor(0, 150);
      TFT_Disp.println("PM4:");
      TFT_Disp.print(pm4);
      TFT_Disp.println(" ug/m3");

      TFT_Disp.setCursor(0, 180);
      TFT_Disp.println("PM2.5:");
      TFT_Disp.print(pm25);
      TFT_Disp.println(" ug/m3");

      TFT_Disp.setCursor(0, 210);
      TFT_Disp.println("PM1.0:");
      TFT_Disp.print(pm1);
      TFT_Disp.println(" ug/m3");

//
// Sloupec 2
//

      TFT_Disp.setCursor(80, 0);
      TFT_Disp.println("O3:");
      TFT_Disp.setCursor(80, 10);
      TFT_Disp.print(o3);
      TFT_Disp.println(" ug/m3");

      TFT_Disp.setCursor(80, 30);
      TFT_Disp.println("CO:");
      TFT_Disp.setCursor(80, 40);
      TFT_Disp.print(co);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(80, 60);
      TFT_Disp.println("NO2:");
      TFT_Disp.setCursor(80, 70);
      TFT_Disp.print(no2);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(80, 90);
      TFT_Disp.println("NH3:");
      TFT_Disp.setCursor(80, 100);
      TFT_Disp.print(nh3);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(80, 120);
      TFT_Disp.println("C2H5OH:");
      TFT_Disp.setCursor(80, 130);
      TFT_Disp.print(c2h5oh);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(80, 150);
      TFT_Disp.println("H2:");
      TFT_Disp.setCursor(80, 160);
      TFT_Disp.print(h2);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(80, 180);
      TFT_Disp.println("CH4:");
      TFT_Disp.setCursor(80, 190);
      TFT_Disp.print(ch4);
      TFT_Disp.println(" ppm");

      TFT_Disp.setCursor(200, 0);
      TFT_Disp.println("BAKALARSKA PRACE");
      TFT_Disp.setCursor(200, 15);
      TFT_Disp.println("PATRIK JURAN");

      TFT_Disp.setCursor(150, 50);
      TFT_Disp.println("Stav Wifi:");
      TFT_Disp.setCursor(150, 60);

//
// Výpis informací na displej, kontroluje, zda je wifi připojena
//

      if (WiFi.status() == WL_CONNECTED) {
        TFT_Disp.println("Pripojeno");
      } else {
        TFT_Disp.println("Nepripojeno");
      }

// 
// Stavové promměné, informují uživatele o tom, co se v programu děje, např. probíhá měření
//

      TFT_Disp.setCursor(150, 80);
      TFT_Disp.println("Stav mereni:");
      TFT_Disp.setCursor(150, 90);

      if (State_var_start_measure == 0) {
        TFT_Disp.println("Mereni neprobiha");
      } else if (State_var_start_measure == 1) {
        TFT_Disp.println("Mereni probiha..");
      }

      TFT_Disp.setCursor(150, 110);
      TFT_Disp.println("Porucha / Mereni zastaveno:");
      TFT_Disp.setCursor(150, 120);

      if (State_var_stop_measure == 0) {
        TFT_Disp.println("Neaktivni");
      } else if (State_var_stop_measure == 1) {
        TFT_Disp.println("Aktivni");
      }

      TFT_Disp.setCursor(150, 140);
      TFT_Disp.println("Interval mereni:");
      TFT_Disp.setCursor(150, 150);

      if (State_var_measuring_delay == 0) {
        TFT_Disp.println("Kratkodobe mereni");
      } else if (State_var_measuring_delay == 1) {
        TFT_Disp.println("Dlouhodobe mereni");
      }

      xSemaphoreGive(Semaphore);
    }

    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

//
// Úloha, která je nadřazená všem ostatním, kontroluje stavy tlačítek a podle stavů zapíná ostatní úlohy.
//

void Task_Switches(void *pvParameters) {
  while (1) {

//
// Hlavní vypínač na panelu - zapnuto, vypnuto
//

    if (MeasurementDevice_GetDigitalSW(4) == HIGH) {
      State_var_onoff = 1;
      vTaskResume(Handler_Task_Disp_Mainpage);

//
// Tlačítko pro začátek měření, poté se vždy zapne žárovka SH1 a indikuje stav zapnutí.
//

      if (MeasurementDevice_GetDigitalSW(1) == HIGH) {
        State_var_start_measure = 1;
        MeasurementDevice_Digital_SH1(enabled);
        State_var_stop_measure = 0;
        MeasurementDevice_Digital_SH2(disabled);
        vTaskResume(Handler_Task_Measuring);
      }

//
// Tlačítko pro zastavení měření, při stisku se rozsvítí žárovka SH2 a indikuje stav vypnutí či poruchy.
//

      if (MeasurementDevice_GetDigitalSW(2) == HIGH) {
        State_var_stop_measure = 1;
        MeasurementDevice_PWM_Fan(disabled);
        MeasurementDevice_Digital_SH1(disabled);
        State_var_start_measure = 0;
        MeasurementDevice_Digital_SH2(enabled);
        vTaskSuspend(Handler_Task_Measuring);
      }

//
//  Tlačítko pro resetování celého zařízení, softwarově se resetuje funkcí ESP.restart();
//

      if (MeasurementDevice_GetDigitalSW(5) == HIGH) {
        State_var_reset = 1;
        ESP.restart();
      } else {
        State_var_reset = 0;
      }

//
// Přepínač pro výběr jednotlivých meření - krátkodobé, dlouhodobé
//

      if (MeasurementDevice_GetDigitalSW(3) == HIGH) {
        State_var_measuring_delay = 1;
      } else {
        State_var_measuring_delay = 0;
      }

//
// Když je přepínač SW4 vypnut, tak musí být vypnuto vše ostatní
//

    } else {
      State_var_onoff = 0;
      MeasurementDevice_Digital_SH1(disabled);
      MeasurementDevice_Digital_SH2(disabled);
      MeasurementDevice_PWM_Fan(disabled);
      vTaskSuspend(Handler_Task_Disp_Mainpage);
      vTaskSuspend(Handler_Task_Measuring);
    }
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}

//
// Úloha pro měření, existuje ve dvou varintách - krátké a dlouhé měření.
// Krátké probíhá ob 10 sekund, dlouhé ob minutu. 
//

void Task_Measuring(void *pvParameters) {
  while (1) {
    if (State_var_start_measure == 1 && State_var_onoff == 1) {

//
// Nejprve zapneme ventilátor a počkáme, až se rozběhne, poté podmínka zkoumá, zda je zapnuto dlouhodobé nebo krátkodobé měření
// a následně se volají funkce z obslužné knihovny a výsledky se ukládají do globálních promměných
// Po vykonání měření se zavolá funkce SendingtoDatabase() a vypne se ventilátor, poté měření probíhá cyklicky, dle nastavené doby měření.
//

      MeasurementDevice_PWM_Fan(enabled);
      vTaskDelay(pdMS_TO_TICKS(3000));
      if (State_var_measuring_delay == 0) {
        if (xSemaphoreTake(Semaphore, pdMS_TO_TICKS(1000)) == pdTRUE) {
          temperature = MeasurementDevice_GetTemperature();
          humidity = MeasurementDevice_GetHumidity();
          pressure = MeasurementDevice_GetPressure();
          co2 = MeasurementDevice_GetCO2();
          co = MeasurementDevice_GetCO();
          no2 = MeasurementDevice_GetNO2();
          nh3 = MeasurementDevice_GetNH3();
          h2 = MeasurementDevice_GetH2();
          c2h5oh = MeasurementDevice_GetC2H5OH();
          ch4 = MeasurementDevice_GetCH4();
          o3 = MeasurementDevice_GetOzone();
          Sps30_measurement();
          xSemaphoreGive(Semaphore);
        }
        SendingtoDatabase();
        MeasurementDevice_PWM_Fan(disabled);
        vTaskDelay(pdMS_TO_TICKS(3000));
        //vTaskDelay(shortMeasureDelay);
      } else if (State_var_measuring_delay == 1) {
        if (xSemaphoreTake(Semaphore, pdMS_TO_TICKS(100)) == pdTRUE) {
          temperature = MeasurementDevice_GetTemperature();
          humidity = MeasurementDevice_GetHumidity();
          pressure = MeasurementDevice_GetPressure();
          co2 = MeasurementDevice_GetCO2();
          co = MeasurementDevice_GetCO();
          no2 = MeasurementDevice_GetNO2();
          nh3 = MeasurementDevice_GetNH3();
          h2 = MeasurementDevice_GetH2();
          c2h5oh = MeasurementDevice_GetC2H5OH();
          ch4 = MeasurementDevice_GetCH4();
          o3 = MeasurementDevice_GetOzone();
          Sps30_measurement();
          xSemaphoreGive(Semaphore);
        }
        SendingtoDatabase();
        MeasurementDevice_PWM_Fan(disabled);
        vTaskDelay(longMeasureDelay);
      }
    } else {
      vTaskDelay(pdMS_TO_TICKS(4000));
    }
  }
}

//
// Inicializační funkce v programu, obsahuje vše potřebné., včetně inicializace knihovny.
//

void Init_Function() {
  MeasurementDevice_Inicialization();
  MeasurementDevice_Digital_SH1(disabled);
  MeasurementDevice_Digital_SH2(disabled);
  Wifi();
  sensirion_i2c_init();
  TFT_Disp.init();
  TFT_Disp.setRotation(1);
  TFT_Disp.setTextSize(1);
  Serial.begin(115200);

  while (sps30_probe() != 0) {
    Serial.print("SPS sensor probing failed\n");
    delay(500);
  }
  ret = sps30_set_fan_auto_cleaning_interval_days(auto_clean_days);  // Used to drive the fan for pre-defined sequence every X days
  if (ret) {
    Serial.print("error setting the auto-clean interval: ");
    Serial.println(ret);
  }
  ret = sps30_start_measurement();  // Configures device ready for read every 1 second
  if (ret < 0) {
    Serial.print("error starting measurement\n");
  }
}

//
// Funkce pro zapnutí senzoru SPS30.
//

void Sps30_measurement() {
  sps30_start_measurement();  // Start of loop start fan to flow air past laser sensor
  delay(4000);                //Wait 1 second while fan is active before read data
  do {
    ret = sps30_read_data_ready(&data_ready);  // Reads the last data from the sensor
    if (ret < 0) {
      Serial.print("error reading data-ready flag: ");
      Serial.println(ret);
    } else if (!data_ready)
      Serial.print("data not ready, no new measurement available\n");
    else
      break;
    delay(100); /* retry in 100ms */
  } while (1);
  ret = sps30_read_measurement(&m);  // Ask SPS30 for measurments over I2C, returns 10 sets of data
  pm1 = m.mc_1p0;
  pm25 = m.mc_2p5;
  pm4 = m.mc_4p0;
  pm10 = m.mc_10p0;
  sps30_stop_measurement();
}

// 
// Funkce pro odeslání dat do databáze přes program napsaný v jazyce php.
//

void SendingtoDatabase() {

//
// Proměnná s datovým typem Data připravuje data k odeslání, obsahuje všechny hodnoty obsažené v globálních promměných, které byly uloženy
// při vykonání úlohy Task_Measuring
//

  String Data = "teplota=" + String(temperature) + "&vlhkost=" + String(humidity)
                + "&tlak=" + String(pressure) + "&pm10=" + String(pm10)
                + "&pm4=" + String(pm4) + "&pm25=" + String(pm25)
                + "&pm1=" + String(pm1) + "&co2=" + String(co2)
                + "&co=" + String(co) + "&no2=" + String(no2)
                + "&nh3=" + String(nh3) + "&h2=" + String(h2)
                + "&c2h5oh=" + String(c2h5oh) + "&ch4=" + String(ch4) + "&o3=" + String(o3);

//
// Příprava na odeslání, složení finální URL adresy
//

  String finalURL = URL + "?" + Data;

//
// Inicializace HTTP spojení funkcí http.begin(URL)
//

  http.begin(finalURL);

//
// Vytvoření GET požadavku na server, odpověď od serveru se ukládá do proměnné httpCode
// Při úspěšném provedení je uložena v proměnné hodnota 200 (OK).
// Při neúspěšném -1 
//

  int httpCode = http.GET();

//
// Uložení odezvy z programu do proměnné payload.
//

  String payload = http.getString();

//
// Výpis jednotlivých proměnných.
// Celá URL adresa, httpCode (odpověď od serveru). payload (uložený odezva z programu)
//

  Serial.print("URL : ");
  Serial.println(finalURL);
  Serial.print("httpCode : ");
  Serial.println(httpCode);
  Serial.print("payload : ");
  Serial.println(payload);
  Serial.print("-----------------------------------------------------------");
}

//
// Funkce wifi, která je řešena pomocí knihovny WifiManager. Mikropočítač si připojení pamatuje.
// Prvotní připojení probíhá skrze telefon a AP (Access Point)
//

void Wifi() {
  WiFiManager wm;
  bool res;

  res = wm.autoConnect("AutoConnectAP", "password");

  if (!res) {
    Serial.println("Nepodařilo se připojit");

  } else {
    Serial.println("Připojeno");
  }
}