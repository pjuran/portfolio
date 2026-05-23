#include <Arduino.h> 
#include <FreeRTOS.h> 
#include <task.h> 
#include <semphr.h> 
#include <Wire.h> 
#include "BreathAnalyzer.h" 

// Instance
BreathAnalyzer analyzer; 

// Stavový automat
// Definuje životní cyklus měření od zahřátí po odeslání dat
enum SystemState { 
    STATE_WARMUP,           // Stabilizace teploty chemických senzorů (nastaveno na pár sekund pro ukázku)
    STATE_MEASURE_WAIT,     // Čekání na detekci výdechu (průtok vzduchu > prahová hodnota)
    STATE_MEASURE_SAMPLING, // Uživatel vydechuje, sbírají se data v reálném čase
    STATE_MEASURE_EVALUATE, // Výdech skončil, čeká se na ustálení senzoru a nalezení maxima (peak)
    STATE_MEASURE_RESULT,   // Data odeslána, zobrazení výsledné notifikace na UI
    STATE_PURGING,          // Ventilátor běží na plný výkon pro odvětrání zbytků plynů z komory
    STATE_SLEEP,            // Vypnutí periferií a indikace spánku na displeji
    STATE_CONTINUOUS        // Kontinuální měření – CSV výstup po sériové lince
};

// Globální stav sdílený mezi thready
volatile SystemState currentState = STATE_WARMUP;  

// Aktuální index zobrazené stránky na dashboardu (0-5)
volatile int currentPage = 0; 

// Stav ventilátoru v kontinuálním režimu (zapnutí přes BTN1)
volatile bool continuousFanOn = false; 

// Handlery
TaskHandle_t SensorTaskHandle;  
TaskHandle_t DisplayTaskHandle; 

// Mutex
SemaphoreHandle_t DataMutex; 

// Struktura pro bezpečný přenos naměřených dat
struct MeasurementData { 
    double baseline_acetone; // Referenční napětí acetonového senzoru 
    double baseline_ethanol; // Referenční napětí ethanolového senzoru 
    double peak_acetone;     // Maximální detekované napětí 
    double peak_ethanol;     // Maximální detekované napětí 
    double env_temp;         // Teplota vzorku dechu (maximum)
    double env_hum;          // Vlhkost vzorku dechu (maximum)
    double env_press;        // Atmosférický tlak během měření
    double max_flow;         // Maximální zaznamenaný průtok
    
    // Okamžité hodnoty pro živé zobrazení na vizualizace
    double current_flow; 
    double current_acet;
    double current_eth;
    double current_temp; 
    double current_hum; 
    
    // Diagnostická data o napájení a vnitřních teplotách
    BreathAnalyzer_Intern_INA226_Data pwr; 
    BreathAnalyzer_Intern_INA3221_Data ch1; 
    BreathAnalyzer_Intern_INA3221_Data ch2;
    BreathAnalyzer_Intern_INA3221_Data ch3;
    BreathAnalyzer_Intern_Battery_Temperature ntc; 
} currentMeasurement; 

/**
 * @brief RTOS Task obsluhující grafické uživatelské rozhraní.
 * Zajišťuje překreslování displeje na základě aktuálního stavu systému.
 * @param pvParameters Parametry tasku (nepoužito).
 */
void DisplayTask(void *pvParameters) { 

	// Animace načítání
    int loadingFrame = 0; 
    
	// Úvodní obrazovka po spuštění
    analyzer.BreathAnalyzer_BootAnimation(); 
    vTaskDelay(pdMS_TO_TICKS(2000)); 
    
    while (true) { 
        SystemState localState; 
        MeasurementData localData; 
        
        // Mutex zajišťuje přístup k datům, aby nedošlo k rozpadu při čtení nebo zápisu
        if (xSemaphoreTake(DataMutex, portMAX_DELAY) == pdTRUE) { 
            localState = currentState; 
            localData = currentMeasurement; 
            xSemaphoreGive(DataMutex); 
        }

		// Detekce stavu připojení 
        bool usbConnected = true; 
        bool serialConnected = false; 
        if (Serial) serialConnected = true; 

        BreathAnalyzer_Intern_INA226_Data pwr = localData.pwr; 
        
        // Vykreslení obrazovky dle stavu
        switch (localState) { 

            case STATE_WARMUP: // Systém se zahřívá
                analyzer.BreathAnalyzer_DrawNotification("Zapinani senzoru", "Vyckejte prosim...", "", pwr, usbConnected, serialConnected); 
                analyzer.BreathAnalyzer_SetIndicatorLight(255, 165, 0); // Oranžová - probíhá příprava
                break; 

            case STATE_SLEEP: // Úsporný režim, minimální odběr a info na displeji
                analyzer.BreathAnalyzer_DrawSleep(pwr, usbConnected, serialConnected); 
                analyzer.BreathAnalyzer_SetIndicatorLight(0, 0, 0); // LED vypnuty
                break;

            case STATE_MEASURE_WAIT: 
            case STATE_PURGING: 
            {
                // Vizualizace zobrazuje živá data ze senzorů v reálném čase
                BreathAnalyzer_Data dispFrame; 
                dispFrame.flow = localData.current_flow; 
                dispFrame.acetone = localData.current_acet; 
                dispFrame.ethanol = localData.current_eth;
                dispFrame.temperature = localData.current_temp; 
                dispFrame.humidity = localData.current_hum;
                dispFrame.pressure = localData.env_press;
                
                analyzer.BreathAnalyzer_DrawDashboard(currentPage, dispFrame, pwr, localData.ch1, localData.ch2, localData.ch3, localData.ntc, usbConnected, serialConnected); 
                
                if (localState == STATE_PURGING) {
                    analyzer.BreathAnalyzer_SetIndicatorLight(255, 255, 255); // Bílá - aktivní čištění
                } else {
                    analyzer.BreathAnalyzer_SetIndicatorLight(0, 0, 100); // Modrá - připraven k měření
                }
                break;
            }

            case STATE_MEASURE_SAMPLING: // Uživatel fouká do přístroje
                analyzer.BreathAnalyzer_DrawNotification("Mereni probiha", "Plynuly vydech", "", pwr, usbConnected, serialConnected); 
                analyzer.BreathAnalyzer_SetIndicatorLight(255, 0, 0); // Červená - probíhá sběr dat
                break;

            case STATE_MEASURE_EVALUATE: // Výdech skončil, probíhá výpočet špiček a stabilizace
                analyzer.BreathAnalyzer_DrawLoading(loadingFrame, pwr, usbConnected, serialConnected); 
                loadingFrame++; 
                analyzer.BreathAnalyzer_SetIndicatorLight(255, 255, 0); // Žlutá - proces vyhodnocení
                break;

            case STATE_MEASURE_RESULT: // Data byla odeslána do PC
                analyzer.BreathAnalyzer_DrawNotification("Dokonceno!", "Data byla odeslana", "", pwr, usbConnected, serialConnected); 
                analyzer.BreathAnalyzer_SetIndicatorLight(0, 255, 0); // Zelená - úspěšné měření
                break;

            case STATE_CONTINUOUS: // Kontinuální režim měření – CSV výstup
                analyzer.BreathAnalyzer_DrawNotification("Kontinualni", "mereni aktivni", "BTN3 = stop", pwr, usbConnected, serialConnected);
                analyzer.BreathAnalyzer_SetIndicatorLight(255, 0, 255); // Fialová - kontinuální režim měření 
                break;
        }

        vTaskDelay(pdMS_TO_TICKS(100)); 
    }
}

/**
 * @brief RTOS Task pro vyčítání senzorů a řízení stavového automatu.
 * Časově kritická smyčka s vysokou prioritou pro sběr dat v reálném čase.
 * @param pvParameters Parametry tasku (nepoužito).
 */
void SensorTask(void *pvParameters) { 
	// Časovač 
    unsigned long stateTimer = xTaskGetTickCount(); 
    unsigned long peakUpdateTimer = xTaskGetTickCount(); 
	
	// Prahová hodnota průtoku pro detekci začátku výdechu
    const double TRIGGER_FLOW = 2.0; 

    while (true) { 
        // Sběr dat ze senzorů
        double currentFlow = analyzer.BreathAnalyzer_ReadBreathFlow(); 			// Hmotnostní průtok (slm)
        double currentAcet = analyzer.BreathAnalyzer_ReadAcetone();    			// Acetonové senzory (mV)
        double currentEth = analyzer.BreathAnalyzer_ReadEthanol();     			// Ethanolový senzor (mV)
        double currentTemp = analyzer.BreathAnalyzer_ReadBreathTemperature();	// Teplota (°C) 
        double currentHum = analyzer.BreathAnalyzer_ReadBreathHumidity(); 		// Vlhkost (%)

        // Diagnostické I2C sensory (napájení a vnitřní teploty)
        BreathAnalyzer_Intern_INA226_Data currentPwr = analyzer.BreathAnalyzer_Read_INA226(); 
        BreathAnalyzer_Intern_INA3221_Data c1 = analyzer.BreathAnalyzer_Read_INA3221(INA3221_CHANNEL_1);
        BreathAnalyzer_Intern_INA3221_Data c2 = analyzer.BreathAnalyzer_Read_INA3221(INA3221_CHANNEL_2);
        BreathAnalyzer_Intern_INA3221_Data c3 = analyzer.BreathAnalyzer_Read_INA3221(INA3221_CHANNEL_3);
        BreathAnalyzer_Intern_Battery_Temperature t_ntc = analyzer.BreathAnalyzer_ReadInternTemperature();
        
        // Zápis do sdílené paměti pod ochranou mutexu
        xSemaphoreTake(DataMutex, portMAX_DELAY); 
        currentMeasurement.current_flow = currentFlow; 
        currentMeasurement.current_acet = currentAcet;
        currentMeasurement.current_eth = currentEth;
        currentMeasurement.current_temp = currentTemp;
        currentMeasurement.current_hum = currentHum;
        currentMeasurement.pwr = currentPwr; 
        currentMeasurement.ch1 = c1;
        currentMeasurement.ch2 = c2;
        currentMeasurement.ch3 = c3;
        currentMeasurement.ntc = t_ntc;
        xSemaphoreGive(DataMutex); 

        // Obsluha tlačítek
        static bool lastBtn1 = false, lastBtn2 = false, lastBtn3 = false, lastBtn4 = false;
        bool btn1 = analyzer.BreathAnalyzer_ReadSwitchState(PIN_SWITCH1); // Předchozí stránka
        bool btn2 = analyzer.BreathAnalyzer_ReadSwitchState(PIN_SWITCH2); // Další stránka
        bool btn3 = analyzer.BreathAnalyzer_ReadSwitchState(PIN_SWITCH3); // Domů, probuzení nebo cancel
        bool btn4 = analyzer.BreathAnalyzer_ReadSwitchState(PIN_SWITCH4); // Spánek

        // Detekce současného stisku BTN3 + BTN4 -> vstup do kontinuálního měření
        bool combo34 = btn3 && btn4;
        bool comboEdge = combo34 && (!lastBtn3 || !lastBtn4);

        if (comboEdge && currentState == STATE_MEASURE_WAIT) {
            currentState = STATE_CONTINUOUS;
            continuousFanOn = false; // Defaultně je ventilátor vypnutý
            analyzer.BreathAnalyzer_SetPWM(0); // Ventilátor je vypnutý při vstupu do kontinuálního režimu
            // Odeslání CSV hlavičky 
            Serial.println("timestamp_ms,acetone_baseline,acetone_diff,acetone_peak,ethanol_ratio,ethanol_mV,flow,humidity,pressure,temperature,battery_pct,battery_temp1,battery_temp2,primary_bus_voltage_V,primary_current_mA,primary_power_mW,CH1_bus_voltage_V,CH1_current_mA,CH1_power_mW,CH2_bus_voltage_V,CH2_current_mA,CH2_power_mW,CH3_bus_voltage_V,CH3_current_mA,CH3_power_mW");
            stateTimer = xTaskGetTickCount();
        } else if (!combo34) {
            // Individuální obsluha tlačítek
            if (btn1 && !lastBtn1) {
                if (currentState == STATE_CONTINUOUS) {
                    // V kontinuálním režimu BTN1 je zapnutí ventilátoru
                    continuousFanOn = !continuousFanOn;
                    analyzer.BreathAnalyzer_SetPWM(continuousFanOn ? 255 : 0);
                } else {
                    currentPage--; if (currentPage < 0) currentPage = 5;
                }
            }
            if (btn2 && !lastBtn2) { currentPage++; if (currentPage > 5) currentPage = 0; }

            // Funkční tlačítko 3 (Reset stavu, probuzení, nebo ukončení kontinuálního měření)
            if (btn3 && !lastBtn3) {
                currentPage = 0;
                if (currentState == STATE_CONTINUOUS) {
                    analyzer.BreathAnalyzer_SetPWM(0); // Vypnutí ventilátoru
                    currentState = STATE_MEASURE_WAIT;
                } else if (currentState == STATE_MEASURE_SAMPLING || currentState == STATE_MEASURE_EVALUATE) {
                    currentState = STATE_PURGING;
                    analyzer.BreathAnalyzer_SetPWM(255); // Nouzové profouknutí
                } else if (currentState == STATE_SLEEP) {
                    currentState = STATE_MEASURE_WAIT; // Probuzení
                }
            }

            // Tlačítko 4 je určené pro manuální vynucení spánku (ne během kontinuálního měření)
            if (btn4 && !lastBtn4) {
                if (currentState != STATE_CONTINUOUS) {
                    currentState = STATE_SLEEP;
                }
            }
        }

        lastBtn1 = btn1; lastBtn2 = btn2; lastBtn3 = btn3; lastBtn4 = btn4;

        if (currentState == STATE_SLEEP) {
            analyzer.BreathAnalyzer_SetIndicatorLight(0,0,0);
            analyzer.BreathAnalyzer_SetPWM(0);
            vTaskDelay(pdMS_TO_TICKS(100)); 
            continue; 
        }

        // Hlavní logický uzel který definuje chování 
        switch (currentState) { 

            case STATE_WARMUP: 
                // Čekání na tepelnou stabilizaci plynových senzorů.
                // Trvá přibližně 10 sekund (jen pouze pro testovací účely), v reálném provozu by to byla hodina a více. 
                if ((xTaskGetTickCount() - stateTimer) > pdMS_TO_TICKS(10000)) { 
                    
                    xSemaphoreTake(DataMutex, portMAX_DELAY); 
                    // Uložení referenční hladiny okolního vzduchu (baseline).
                    // Tato hodnota se odečítá od Peak hodnoty
                    currentMeasurement.baseline_acetone = currentAcet; 
                    currentMeasurement.baseline_ethanol = currentEth; 
                    currentMeasurement.env_temp = analyzer.BreathAnalyzer_ReadBreathTemperature(); 
                    currentMeasurement.env_hum = analyzer.BreathAnalyzer_ReadBreathHumidity();
                    currentMeasurement.env_press = analyzer.BreathAnalyzer_ReadBreathAtmPressure();
                    xSemaphoreGive(DataMutex); 

                    currentState = STATE_MEASURE_WAIT; // Přechod do stavu připravenosti
                }
                vTaskDelay(pdMS_TO_TICKS(50)); 
                break;

            case STATE_MEASURE_WAIT: 
            {
                static bool isArmed = false; 
                
                // Přístroj se aktivuje (Armed) až po ustálení průtoku k nule.
                // To zabraňuje falešné detekci začátku dechu
                if (currentFlow < 0.5) {
                    isArmed = true; 
                }

                // Detekce začátku výdechu: pokud je Armed a průtok překročí 2.0 slm (TRIGGER_FLOW).
                if (isArmed && currentFlow > TRIGGER_FLOW) { 
                    isArmed = false; 
                    xSemaphoreTake(DataMutex, portMAX_DELAY); 
                    currentMeasurement.baseline_acetone = currentAcet;
                    currentMeasurement.baseline_ethanol = currentEth;
                    // Peak se inicializuje na stejnou hodnotu jako baseline.
                    currentMeasurement.peak_acetone = currentAcet; 
                    currentMeasurement.peak_ethanol = currentEth;
                    currentMeasurement.max_flow = currentFlow; 
                    currentMeasurement.env_temp = -100.0; 
                    currentMeasurement.env_hum = -100.0; 
                    xSemaphoreGive(DataMutex);

                    stateTimer = xTaskGetTickCount(); 
                    currentState = STATE_MEASURE_SAMPLING; // Zahájení aktivního vzorkování
                }
                vTaskDelay(pdMS_TO_TICKS(50)); 
                break;
            }

            case STATE_MEASURE_SAMPLING: 
                xSemaphoreTake(DataMutex, portMAX_DELAY);
                // Ukládání peakových hodnot
                // Hledám absolutní maximum napětí
                if (currentAcet > (currentMeasurement.peak_acetone + 0.5)) {
                    currentMeasurement.peak_acetone = currentAcet; 
                    peakUpdateTimer = xTaskGetTickCount(); 
                }
                if (currentEth > (currentMeasurement.peak_ethanol + 0.5)) {
                    currentMeasurement.peak_ethanol = currentEth;
                    peakUpdateTimer = xTaskGetTickCount(); 
                }
                
                // Zachycení maximální teploty a vlhkosti výdechu
                if (currentTemp > currentMeasurement.env_temp) currentMeasurement.env_temp = currentTemp; 
                if (currentHum > currentMeasurement.env_hum) currentMeasurement.env_hum = currentHum;

                // Sledování síly dechu
                if (currentFlow > currentMeasurement.max_flow) currentMeasurement.max_flow = currentFlow;
                xSemaphoreGive(DataMutex);

                // Ukončení vzorkování - uživatel přestal foukat (průtok < 1.0 slm) nebo timeout 60s.
                if (currentFlow < 1.0 || (xTaskGetTickCount() - stateTimer > pdMS_TO_TICKS(60000))) { 
                    stateTimer = xTaskGetTickCount(); 
                    currentState = STATE_MEASURE_EVALUATE; 
                }
                vTaskDelay(pdMS_TO_TICKS(20));
                break;
 
            case STATE_MEASURE_EVALUATE: 
                xSemaphoreTake(DataMutex, portMAX_DELAY);
                // Doznívání - senzor může růst i po skončení výdechu
                if (currentAcet > (currentMeasurement.peak_acetone + 0.5)) {
                    currentMeasurement.peak_acetone = currentAcet;
                    peakUpdateTimer = xTaskGetTickCount(); 
                }
                if (currentEth > (currentMeasurement.peak_ethanol + 0.5)) {
                    currentMeasurement.peak_ethanol = currentEth;
                    peakUpdateTimer = xTaskGetTickCount(); 
                }
                if (currentTemp > currentMeasurement.env_temp) currentMeasurement.env_temp = currentTemp; 
                if (currentHum > currentMeasurement.env_hum) currentMeasurement.env_hum = currentHum;

                xSemaphoreGive(DataMutex);
                // Pokud je signál stabilní po dobu 3.5s, považuji měření za hotové
                if ((xTaskGetTickCount() - peakUpdateTimer > pdMS_TO_TICKS(3500)) || (xTaskGetTickCount() - stateTimer > pdMS_TO_TICKS(30000))) {
                    
                    xSemaphoreTake(DataMutex, portMAX_DELAY);
                    // Bezpečné kopírování dat pro finální JSON zprávu
                    double diff_acet   = currentMeasurement.peak_acetone - currentMeasurement.baseline_acetone;
                    double ratio_eth   = analyzer.BreathAnalyzer_CalculateEthanolRatio(currentMeasurement.peak_ethanol);
                    double temp        = currentMeasurement.env_temp;
                    double hum         = currentMeasurement.env_hum;
                    double press       = currentMeasurement.env_press;
                    double flow        = currentMeasurement.max_flow;
                    double baseline_acet = currentMeasurement.baseline_acetone;
                    double peak_acet   = currentMeasurement.peak_acetone;
                    BreathAnalyzer_Intern_Battery_Temperature ntc = currentMeasurement.ntc;
                    BreathAnalyzer_Intern_INA226_Data pwr         = currentMeasurement.pwr;
                    BreathAnalyzer_Intern_INA3221_Data c1         = currentMeasurement.ch1;
                    BreathAnalyzer_Intern_INA3221_Data c2         = currentMeasurement.ch2;
                    BreathAnalyzer_Intern_INA3221_Data c3         = currentMeasurement.ch3;
                    xSemaphoreGive(DataMutex);

                    // Sestavení uceleného JSON balíku
                    String json = "{\n";
                    json += "  \"acetone_baseline\": "  + String(baseline_acet, 6) + ",\n";
                    json += "  \"acetone_diff\": "      + String(diff_acet, 6)     + ",\n";
                    json += "  \"acetone_peak\": "      + String(peak_acet, 6)     + ",\n";
                    json += "  \"battery\": {\n";
                    json += "    \"percentage\": "      + String(pwr.BatteryPercentage)      + ",\n";
                    json += "    \"temperature_1\": "   + String(ntc.temperature1, 6)         + ",\n";
                    json += "    \"temperature_2\": "   + String(ntc.temperature2, 6)         + "\n";
                    json += "  },\n";

                    json += "  \"ethanol_ratio\": "     + String(ratio_eth, 6)    + ",\n";
                    json += "  \"flow\": "              + String(flow, 6)          + ",\n";
                    json += "  \"humidity\": "          + String(hum, 6)           + ",\n";
                    json += "  \"pressure\": "          + String(press, 6)         + ",\n";

                    json += "  \"primary_measurement\": {\n";
                    json += "    \"bus_voltage_V\": "   + String(pwr.BusVoltage, 6)  + ",\n";
                    json += "    \"current_mA\": "      + String(pwr.Current, 6)     + ",\n";
                    json += "    \"power_mW\": "        + String(pwr.Power_mW, 6)    + "\n";
                    json += "  },\n";

                    json += "  \"secondary_measurement\": {\n";
                    json += "    \"CH1_bus_voltage_V\": " + String(c1.BusVoltage, 6) + ",\n";
                    json += "    \"CH1_current_mA\": "    + String(c1.Current, 6)    + ",\n";
                    json += "    \"CH1_power_mW\": "      + String(c1.Power_mW, 6)   + ",\n";
                    json += "    \"CH2_bus_voltage_V\": " + String(c2.BusVoltage, 6) + ",\n";
                    json += "    \"CH2_current_mA\": "    + String(c2.Current, 6)    + ",\n";
                    json += "    \"CH2_power_mW\": "      + String(c2.Power_mW, 6)   + ",\n";
                    json += "    \"CH3_bus_voltage_V\": " + String(c3.BusVoltage, 6) + ",\n";
                    json += "    \"CH3_current_mA\": "    + String(c3.Current, 6)    + ",\n";
                    json += "    \"CH3_power_mW\": "      + String(c3.Power_mW, 6)   + "\n";
                    json += "  },\n";

                    json += "  \"temperature\": "       + String(temp, 6)          + "\n";
                    json += "}";

                    Serial.println(json);

                    currentState = STATE_MEASURE_RESULT; 
                    stateTimer = xTaskGetTickCount(); 
                }
                vTaskDelay(pdMS_TO_TICKS(50)); 
                break;

            case STATE_MEASURE_RESULT: 
				// Zobrazení výsledku 3 sekundy, pak automatické čištění
                if ((xTaskGetTickCount() - stateTimer) > pdMS_TO_TICKS(3000)) { 
                    currentState = STATE_PURGING; 
                    stateTimer = xTaskGetTickCount(); 
					
					// Plný výkon ventilátoru
                    analyzer.BreathAnalyzer_SetPWM(255); 
                }
                vTaskDelay(pdMS_TO_TICKS(200)); 
                break;

            case STATE_PURGING: // Aktivní odvětrání komory
                // Motor ventilátoru běží na plný výkon pro vyčištění komory
                {
					// Načtení aktuální baseline pro porovnání návratu na čistý vzduch
                    xSemaphoreTake(DataMutex, portMAX_DELAY);
                    double base_acet = currentMeasurement.baseline_acetone;
                    double base_eth  = currentMeasurement.baseline_ethanol;
                    xSemaphoreGive(DataMutex);

                    // Ukončení čištění, pokud hodnoty klesnou k baseline nebo vyprší časový limit (45s)
                    if (currentAcet <= (base_acet + 20.0) && currentEth <= (base_eth + 20.0)) {
                        analyzer.BreathAnalyzer_SetPWM(0); 
                        currentState = STATE_MEASURE_WAIT; 
                    } else if ((xTaskGetTickCount() - stateTimer) > pdMS_TO_TICKS(45000)) {
                        // Pojistka - nečekáme déle než 45 s ani když se senzor neustálí
						analyzer.BreathAnalyzer_SetPWM(0); 
                        currentState = STATE_MEASURE_WAIT; 
                    }
                }

                vTaskDelay(pdMS_TO_TICKS(100)); 
                break;

            case STATE_CONTINUOUS: // Kontinuální režim – odesílání CSV dat
            {
                double press = analyzer.BreathAnalyzer_ReadBreathAtmPressure();
                double ratio_eth = analyzer.BreathAnalyzer_CalculateEthanolRatio(currentEth);

                // Sestavení CSV balíku
                String csv = String(millis());
                csv += "," + String(currentAcet, 6);              	// acetone_baseline
                csv += "," + String(0.0, 6);                      	// acetone_diff (N/A)
                csv += "," + String(currentAcet, 6);              	// acetone_peak
                csv += "," + String(ratio_eth, 6);                	// ethanol_ratio (Rs/R0)
                csv += "," + String(currentEth, 6);               	// ethanol_mV
                csv += "," + String(currentFlow, 6);              	// flow
                csv += "," + String(currentHum, 6);               	// humidity
                csv += "," + String(press, 6);                    	// pressure
                csv += "," + String(currentTemp, 6);              	// temperature
                csv += "," + String(currentPwr.BatteryPercentage);	// battery_pct
                csv += "," + String(t_ntc.temperature1, 6);      	// battery_temp1
                csv += "," + String(t_ntc.temperature2, 6);      	// battery_temp2
                csv += "," + String(currentPwr.BusVoltage, 6);   	// primary_bus_voltage_V
                csv += "," + String(currentPwr.Current, 6);      	// primary_current_mA
                csv += "," + String(currentPwr.Power_mW, 6);     	// primary_power_mW
                csv += "," + String(c1.BusVoltage, 6);           	// CH1_bus_voltage_V
                csv += "," + String(c1.Current, 6);              	// CH1_current_mA
                csv += "," + String(c1.Power_mW, 6);             	// CH1_power_mW
                csv += "," + String(c2.BusVoltage, 6);           	// CH2_bus_voltage_V
                csv += "," + String(c2.Current, 6);              	// CH2_current_mA
                csv += "," + String(c2.Power_mW, 6);             	// CH2_power_mW
                csv += "," + String(c3.BusVoltage, 6);           	// CH3_bus_voltage_V
                csv += "," + String(c3.Current, 6);              	// CH3_current_mA
                csv += "," + String(c3.Power_mW, 6);             	// CH3_power_mW

                Serial.println(csv);
                vTaskDelay(pdMS_TO_TICKS(100)); // Perioda 100ms
                break;
            }
        }
    }
}

/**
 * @brief Inicializační funkce, vytváří RTOS tasky a synchronizační prvky.
 */
void setup() {
    // Okamžitá inicializace I2C sběrnic a kontrola přítomnosti všech čipů.
    if (analyzer.BreathAnalyzer_Inicialization()) { 
        Serial.println("Success: Systemova inicializace probehla uspesne.");
    } else { 
        Serial.println("Error: Systemova inicializace selhala!");
        while(1); // Zastavení systému při HW chybě
    }

    // Inicializace Mutexu pro ochranu sdílené struktury MeasurementData.
    // Bez Mutexu by mohlo dojít k poškození dat při čtení displayem a zápisu senzory.
    DataMutex = xSemaphoreCreateMutex(); 
    if (DataMutex == NULL) {
        Serial.println("Error: Vytvoreni Mutexu selhalo!");
        while(1);
    }

    // Inicializace globální struktury naměřených dat
    currentMeasurement.baseline_acetone = 0;
    currentMeasurement.baseline_ethanol = 0;
    currentMeasurement.max_flow = 0;
    
    // Vytvoření RTOS tasků
    // Task pro senzory má vyšší prioritu (2), aby měření nebylo ovlivněno pomalým vykreslováním displeje
    xTaskCreate(
        SensorTask,         // Task pro cteni senzoru    
        "Sensors_I2C",      // Nazev tasku    
        4096,               // Velikost zasobniku    
        NULL,               // Parametry tasku    
        2,                  // Priorita tasku    
        &SensorTaskHandle   // Handle tasku    
    );

    xTaskCreate(
        DisplayTask,        // Task pro vykreslovani na displej    
        "UI_Screen",        // Nazev tasku    
        4096,               // Velikost zasobniku    
        NULL,               // Parametry tasku    
        1,                  // Priorita tasku    
        &DisplayTaskHandle  // Handle tasku    
    );
}

void loop() {
    vTaskDelay(pdMS_TO_TICKS(1000)); 
}
