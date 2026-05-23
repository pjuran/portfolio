#include "BreathAnalyzer.h" 

/**
 * @brief Konstruktor třídy. Inicializuje adresy I2C a SPI objekty.
 */
BreathAnalyzer::BreathAnalyzer() 
    : SFM3300_FLOW(ADDR_SFM3300), 
      INA226(&Wire1, ADDR_INA226), 
      SH1106(U8G2_R0, PIN_DISP_CLOCK, PIN_DISP_DATA, PIN_DISP_CS, PIN_DISP_DC, PIN_DISP_RESET) 
{
}

/**
 * @brief Destruktor třídy.
 */
BreathAnalyzer::~BreathAnalyzer()
{
}

/**
 * @brief Inicializuje všechna periferní zařízení na I2C a GPIO.
 * @return true.
 */
bool BreathAnalyzer::BreathAnalyzer_Inicialization()
{
    Serial.begin(115200); 
    delay(100); 

    // Konfigurace digitálních vstupů pro tlačítka s pull-down rezistory
    pinMode(PIN_SWITCH1, INPUT_PULLDOWN); 
    pinMode(PIN_SWITCH2, INPUT_PULLDOWN); 
    pinMode(PIN_SWITCH3, INPUT_PULLDOWN); 
    pinMode(PIN_SWITCH4, INPUT_PULLDOWN); 

    pinMode(PIN_RED, OUTPUT); 
    pinMode(PIN_GREEN, OUTPUT); 
    pinMode(PIN_BLUE, OUTPUT); 

    pinMode(PIN_PWM_FAN, OUTPUT); 
    
    // Nastavení parametrů PWM pro tichý chod ventilátoru
    analogWriteRange(255); 
    analogWriteFreq(25000); 

    analogReadResolution(12); 

    // Inicializace I2C sběrnic pro různé skupiny senzorů
    Wire.setSDA(PIN_I2C0_SDA);   
    Wire.setSCL(PIN_I2C0_SCL);   
    Wire.begin(); 

    Wire1.setSDA(PIN_I2C1_SDA);   
    Wire1.setSCL(PIN_I2C1_SCL);   
    Wire1.begin(); 

    if (!ADS1115.begin(ADDR_ADS1115, &Wire1)) { 
        Serial.println("Error: ADS1115 nenalezen."); 
    } else { 
        Serial.println("Success: ADS1115 připraven."); 
    }
    
    if (!BME280.begin(ADDR_BME280, &Wire1)) { 
        Serial.println("Error: BME280 nereaguje."); 
    } else { 
        Serial.println("Success: BME280 připraven."); 
    }

    // Hardwarový reset průtokoměru SFM3300 
    pinMode(PIN_RESET_SFM3300, OUTPUT); 
    digitalWrite(PIN_RESET_SFM3300, LOW); 
    delay(50); 
    digitalWrite(PIN_RESET_SFM3300, HIGH); 
    delay(200); 
    SFM3300_FLOW.begin(); 

    SH1106.begin(); 
    SH1106.clearBuffer(); 

    if(INA226.init()){ 
        INA226.setResistorRange(0.01, 1.3); 
        INA226.setCorrectionFactor(0.93); 
        INA226.waitUntilConversionCompleted(); 
        Serial.println("Success: INA226 připraven."); 
    } else { 
        Serial.println("Error: INA226 komunikace selhala!"); 
    }

    // Zápis do registru - průměrování
    writeRegisterINA3221(0x00, 0x7927); 

    return true; 
}

/**
 * @brief Čte hodnotu z ADC převodníku ADS1115.
 * @param channel Kanál ADC.
 * @param state Režim (SingleEnded/Differential).
 * @param gain Zesílení.
 * @return Hodnota ve Voltech.
 */
double BreathAnalyzer::BreathAnalyzer_ReadADS1115(BreathAnalyzer_ADS1115_Channel channel, BreathAnalyzer_ADS1115_State state, adsGain_t gain)
{
    ADS1115.setGain(gain); 
    delay(5); 

    // Volba mezi diferenčním čtením (pro TGS senzory) a běžným čtením proti GND
    if (state == STATE_DIFFERENCE && channel == CHANNEL_0) 
    {
        return ADS1115.computeVolts(ADS1115.readADC_Differential_0_1()); 
    }
    else if (state == STATE_SINGLEENDED) 
    {
        return ADS1115.computeVolts(ADS1115.readADC_SingleEnded(channel)); 
    }

    return 0.0; 
}

/**
 * @brief Přečte aktuální napětí z acetonového senzoru.
 * @return Hodnota v mV.
 */
double BreathAnalyzer::BreathAnalyzer_ReadAcetone()
{
    double val = BreathAnalyzer_ReadADS1115(CHANNEL_0, STATE_DIFFERENCE, GAIN_EIGHT); 
    return val * 1000.0; 
}

/**
 * @brief Přečte aktuální napětí z ethanolového senzoru.
 * @return Hodnota v mV.
 */
double BreathAnalyzer::BreathAnalyzer_ReadEthanol()
{
    double val = BreathAnalyzer_ReadADS1115(CHANNEL_2, STATE_SINGLEENDED, GAIN_ONE); 
    return val * 1000.0; 
}

/**
 * @brief Vyčte průtok vzduchu ze senzoru SFM3300.
 * @return Průtok v slm (standard litr/min).
 */
double BreathAnalyzer::BreathAnalyzer_ReadBreathFlow()
{
    unsigned int rawData = SFM3300_FLOW.getValue(); 
    double flow = 0.0; 
    
    // Validace dat
    if (rawData > 60000 || rawData == 0) { 
        flow = -1.0; 
    } else {
        flow = ((double(rawData) - SFM3300_OFFSET) / SFM3300_SCALEFACTOR); 
    }
    return flow; 
}

/**
 * @brief Vyčte okolní teplotu z BME280.
 */
double BreathAnalyzer::BreathAnalyzer_ReadBreathTemperature()
{
    return BME280.readTemperature(); 
}

/**
 * @brief Vyčte barometrický tlak z BME280.
 */
double BreathAnalyzer::BreathAnalyzer_ReadBreathAtmPressure()
{
    return BME280.readPressure() / 100.0F; 
}

/**
 * @brief Vyčte relativní vlhkost z BME280.
 */
double BreathAnalyzer::BreathAnalyzer_ReadBreathHumidity()
{
    return BME280.readHumidity(); 
}

/**
 * @brief Přečte logický stav fyzického tlačítka.
 * @param sw Číslo pinu.
 * @return true pokud je sepnuto.
 */
bool BreathAnalyzer::BreathAnalyzer_ReadSwitchState(UINT sw)
{
    return (digitalRead(sw) == HIGH); 
}
/**
 * @brief Přečte a vypočítá teploty z interních NTC termistorů.
 * @return Struktura BreathAnalyzer_Intern_Battery_Temperature.
 */
BreathAnalyzer_Intern_Battery_Temperature BreathAnalyzer::BreathAnalyzer_ReadInternTemperature()
{
    BreathAnalyzer_Intern_Battery_Temperature ret; 
    
    // Funkce pro Steinhart-Hartovu rovnici výpočtu teploty NTC
    auto calcNTC = [](int pin) -> double { 
        int val = analogRead(pin); 
        if(val <= 0) return -273.15; 
        if(val >= 4095) return 999.9; 
        double voltage = val * (NTC_VCC / 4095.0); 
        double r_ntc = NTC_R_REF * voltage / (NTC_VCC - voltage); 
        return 1.0/((1.0/NTC_T0) + (1.0/NTC_BETA) * log(r_ntc/NTC_R_25)) - 273.15; 
    };

    ret.temperature1 = calcNTC(PIN_INTERN_NTC1); 
    ret.temperature2 = calcNTC(PIN_INTERN_NTC2); 

    return ret; 
}

/**
 * @brief Načte elektrické parametry z INA3221 pro zvolený kanál.
 * @param channel Kanál 1, 2 nebo 3.
 * @return Struktura BreathAnalyzer_Intern_INA3221_Data.
 */
BreathAnalyzer_Intern_INA3221_Data BreathAnalyzer::BreathAnalyzer_Read_INA3221(BreathAnalyzer_INA3221_Channel channel)
{
    BreathAnalyzer_Intern_INA3221_Data ret; 
    uint8_t ch = (uint8_t)channel; 

    // Výpočet adres registrů pro napětí sběrnice a bočníku
    uint8_t regBus = 0x02 + (ch - 1) * 2; 
    uint8_t regShunt = 0x01 + (ch - 1) * 2; 

    int16_t busRaw = (int16_t)readRegisterINA3221(regBus); 
    int16_t shuntRaw = (int16_t)readRegisterINA3221(regShunt); 

    // Přepočet surových bitů
    ret.BusVoltage = (busRaw >> 3) * 8.0 / 1000.0; 
    ret.ShuntVoltage = (shuntRaw >> 3) * 0.04; 
    
    ret.Current = fabs(ret.ShuntVoltage / 0.1); 
    
    ret.Power_mW = ret.BusVoltage * ret.Current; 
    ret.LoadVoltage = ret.BusVoltage + (ret.ShuntVoltage / 1000.0); 

    return ret; 
}

/**
 * @brief Načte parametry baterie z hlavního monitoru INA226.
 * @return Struktura BreathAnalyzer_Intern_INA226_Data.
 */
BreathAnalyzer_Intern_INA226_Data BreathAnalyzer::BreathAnalyzer_Read_INA226()
{
    BreathAnalyzer_Intern_INA226_Data ret; 
    
    INA226.readAndClearFlags(); 
    
    // Kompenzace úbytku na ochranné diodě pro přesné napětí baterie
    ret.BusVoltage = INA226.getBusVoltage_V() + INA226_DIODE_DROP; 
    
    ret.Current = fabs(INA226.getCurrent_mA()); 
    ret.ShuntVoltage = INA226.getShuntVoltage_mV(); 
    
    ret.Power_mW = ret.BusVoltage * ret.Current; 
    
    ret.LoadVoltage = ret.BusVoltage + (ret.ShuntVoltage / 1000.0); 

    // Mapování napětí baterie na procentuální kapacitu (0-100%)
    double pct = (ret.BusVoltage - BAT_MIN_VOLTAGE) / (BAT_MAX_VOLTAGE - BAT_MIN_VOLTAGE) * 100.0; 
    
    if (pct < 0.0) pct = 0.0; 
    if (pct > 100.0) pct = 100.0; 
    
    ret.BatteryPercentage = (int)pct; 

    return ret; 
}

/**
 * @brief Nastaví barvy stavové RGB LED diody.
 * @return true pokud jsou hodnoty v limitu 0-255.
 */
bool BreathAnalyzer::BreathAnalyzer_SetIndicatorLight(UINT red, UINT green, UINT blue)
{
    if ((red <= 255) && (green <= 255) && (blue <= 255))  
    {
        analogWrite(PIN_RED, red); 
        analogWrite(PIN_GREEN, green); 
        analogWrite(PIN_BLUE, blue); 
        return true; 
    } 
    return false; 
}

/**
 * @brief Nastaví střídu PWM pro regulaci ventilátoru.
 * @param dutycycle Hodnota 0-255
 * @return true při úspěchu.
 */
bool BreathAnalyzer::BreathAnalyzer_SetPWM(UINT dutycycle)
{
    if (dutycycle <= 255) 
    {
        analogWrite(PIN_PWM_FAN, dutycycle); 
        return true; 
    }
    return false; 
}

/**
 * @brief Interní metoda pro vykreslení horní systémové lišty.
 * Obsahuje ikonu baterie a ikonu konektivity.
 */
void BreathAnalyzer::drawStatusBar(BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected) 
{
    // Vykreslení těla ikony baterie
    SH1106.drawFrame(110, 0, 16, 9); 
    SH1106.drawBox(126, 2, 2, 5); 
    
    // Proporcionální vyplnění vnitřku ikony dle kapacity
    int fillPixels = map(power.BatteryPercentage, 0, 100, 0, 14); 
    if (fillPixels > 0) {
        SH1106.drawBox(111, 1, fillPixels, 7); 
    }

    SH1106.setFont(u8g2_font_5x7_tr); 
    String batInfo = String(power.BatteryPercentage) + "%"; 
    
    int textWidth = batInfo.length() * 5; 
    int textX = 110 - textWidth - 5; 
    SH1106.setCursor(textX, 7); 
    SH1106.print(batInfo);

    // Indikátor aktivního spojení s počítačem
    if (serialConnected) {
        int serialX = textX - 12; 
        SH1106.drawFrame(serialX, 0, 8, 8); 
        SH1106.drawPixel(serialX + 2, 2);   
        SH1106.drawPixel(serialX + 5, 2);
        SH1106.drawLine(serialX + 4, 8, serialX + 4, 10); 
    }
}

/**
 * @brief Vykreslí úvodní uvítací text.
 */
void BreathAnalyzer::BreathAnalyzer_BootAnimation()
{
    SH1106.clearBuffer(); 
    SH1106.setFont(u8g2_font_haxrcorp4089_tr); 
    SH1106.drawStr(10, 50, "Vitejte"); 
    SH1106.sendBuffer(); 
}

/**
 * @brief Vykreslí obrazovku spánku při nečinnosti.
 */
void BreathAnalyzer::BreathAnalyzer_DrawSleep(BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected)
{
    SH1106.clearBuffer(); 
    drawStatusBar(power, usbConnected, serialConnected); 
    SH1106.drawLine(0, 11, 128, 11); 
    SH1106.setFont(u8g2_font_ncenB14_tr); 
    SH1106.drawStr(20, 45, "Spanek"); 
    SH1106.sendBuffer(); 
}

/**
 * @brief Vykreslí hlavní informační panely rozdělené do 6 stránek.
 * Obsahuje měření plynu, diagnostiku a teploty.
 */
void BreathAnalyzer::BreathAnalyzer_DrawDashboard(int page, BreathAnalyzer_Data data, BreathAnalyzer_Intern_INA226_Data power, 
                                                  BreathAnalyzer_Intern_INA3221_Data ch1, BreathAnalyzer_Intern_INA3221_Data ch2, 
                                                  BreathAnalyzer_Intern_INA3221_Data ch3, BreathAnalyzer_Intern_Battery_Temperature ntc, 
                                                  bool usbConnected, bool serialConnected)
{
    SH1106.clearBuffer(); 
    
    drawStatusBar(power, usbConnected, serialConnected); 
    SH1106.drawLine(0, 11, 128, 11); 
    
    SH1106.setFont(u8g2_font_micro_tr); 
    SH1106.setCursor(0, 8);
    SH1106.print(String(page + 1) + "/6"); 

    // Přepínání obsahu obrazovky dle zvoleného indexu stránky
    switch (page) {
        case 0: // Souhrnné fyzikální parametry dechu
            SH1106.setFont(u8g2_font_haxrcorp4089_t_cyrillic); 
            SH1106.setCursor(0, 24); SH1106.print("Acet: " + String(data.acetone, 0) + "mV"); 
            SH1106.setCursor(0, 40); SH1106.print("Eth:  " + String(data.ethanol, 0) + "mV"); 
            SH1106.setCursor(0, 56); SH1106.print("Flow: " + String(data.flow, 1) + " slm"); 
            SH1106.setCursor(64, 24); SH1106.print("Temp: " + String(data.temperature, 1) + "°C"); 
            SH1106.setCursor(64, 40); SH1106.print("Humi:  " + String(data.humidity, 0) + " %"); 
            SH1106.setCursor(64, 56); SH1106.print("Press:" + String(data.pressure, 0) + " hPa");
            break;

        case 1: // Hlavní napájení a stav baterie (INA226)
            SH1106.setFont(u8g2_font_ncenB08_tr); SH1106.setCursor(0, 24); SH1106.print("INA226");
            SH1106.setFont(u8g2_font_5x7_tr);
            SH1106.setCursor(0, 38); SH1106.print("El. napeti: " + String(power.BusVoltage, 2) + " V | " + String(power.BatteryPercentage) + " %");
            SH1106.setCursor(0, 48); SH1106.print("El. proud: " + String(power.Current, 1) + " mA");
            SH1106.setCursor(0, 58); SH1106.print("Vykon: " + String(power.Power_mW, 0) + " mW");
            break;

        case 2: // Diagnostika spotřeby (CH1)
            SH1106.setFont(u8g2_font_ncenB08_tr); SH1106.setCursor(0, 24); SH1106.print("INA3221 CH1");
            SH1106.setFont(u8g2_font_5x7_tr);
            SH1106.setCursor(0, 38); SH1106.print("El. napeti: " + String(ch1.BusVoltage, 2) + " V");
            SH1106.setCursor(0, 48); SH1106.print("El. proud: " + String(ch1.Current, 1) + " mA");
            SH1106.setCursor(0, 58); SH1106.print("Vykon: " + String(ch1.Power_mW, 0) + " mW");
            break;

        case 3: // Diagnostika spotřeby (CH2)
            SH1106.setFont(u8g2_font_ncenB08_tr); SH1106.setCursor(0, 24); SH1106.print("INA3221 CH2");
            SH1106.setFont(u8g2_font_5x7_tr);
            SH1106.setCursor(0, 38); SH1106.print("El. napeti: " + String(ch2.BusVoltage, 2) + " V");
            SH1106.setCursor(0, 48); SH1106.print("El. proud: " + String(ch2.Current, 1) + " mA");
            SH1106.setCursor(0, 58); SH1106.print("Vykon: " + String(ch2.Power_mW, 0) + " mW");
            break;

        case 4: // Diagnostika spotřeby (CH3)
            SH1106.setFont(u8g2_font_ncenB08_tr); SH1106.setCursor(0, 24); SH1106.print("INA3221 CH3");
            SH1106.setFont(u8g2_font_5x7_tr);
            SH1106.setCursor(0, 38); SH1106.print("El. napeti: " + String(ch3.BusVoltage, 2) + " V");
            SH1106.setCursor(0, 48); SH1106.print("El. proud: " + String(ch3.Current, 1) + " mA");
            SH1106.setCursor(0, 58); SH1106.print("Vykon: " + String(ch3.Power_mW, 0) + " mW");
            break;
            
        case 5: // Monitoring teploty baterie
            SH1106.setFont(u8g2_font_ncenB08_tr); SH1106.setCursor(0, 24); SH1106.print("TEPLOTY BATERIE");
            SH1106.setFont(u8g2_font_5x7_tr);
            SH1106.setCursor(0, 40); SH1106.print("NTC1: " + String(ntc.temperature1, 1) + " C");
            SH1106.setCursor(0, 55); SH1106.print("NTC2: " + String(ntc.temperature2, 1) + " C");
            break;
    }

    SH1106.sendBuffer(); 
}

/**
 * @brief Vykreslí rotační symbol načítání pro vizuální zpětnou vazbu.
 */
void BreathAnalyzer::BreathAnalyzer_DrawLoading(int frame, BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected)
{
    SH1106.clearBuffer(); 
    drawStatusBar(power, usbConnected, serialConnected); 
    
    SH1106.drawLine(0, 11, 128, 11); 

    SH1106.setFont(u8g2_font_ncenB08_tr); 
    SH1106.drawStr(15, 30, "Vyhodnocuji"); 

    // Sekvenční výběr ASCII znaku pro animaci otáčení
    int step = frame % 4; 
    
    SH1106.setFont(u8g2_font_helvB14_tr); 
    if (step == 0) SH1106.drawStr(58, 55, "|"); 
    else if (step == 1) SH1106.drawStr(58, 55, "/"); 
    else if (step == 2) SH1106.drawStr(58, 55, "-"); 
    else if (step == 3) SH1106.drawStr(58, 55, "\\"); 

    SH1106.sendBuffer(); 
}

/**
 * @brief Univerzální metoda pro výpis textového oznámení.
 */
void BreathAnalyzer::BreathAnalyzer_DrawNotification(String title, String line1, String line2, BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected)
{
    SH1106.clearBuffer(); 
    drawStatusBar(power, usbConnected, serialConnected); 
    SH1106.drawLine(0, 11, 128, 11); 

    SH1106.setFont(u8g2_font_ncenB08_tr); 
    SH1106.setCursor(0, 25); SH1106.print(title); 

    SH1106.setFont(u8g2_font_5x7_tr); 
    SH1106.setCursor(0, 45); SH1106.print(line1); 
    SH1106.setCursor(0, 58); SH1106.print(line2); 
    SH1106.sendBuffer(); 
}

/**
 * @brief Sestaví naměřený fyzikální snímek do JSON.
 */
std::string BreathAnalyzer::BreathAnalyzer_PrepareJSONData(BreathAnalyzer_Data data)
{
    std::string json; 
    json += "{"; 
    json += "\"acetone\":" + std::to_string(data.acetone) + ","; 
    json += "\"ethanol\":" + std::to_string(data.ethanol) + ","; 
    json += "\"flow\":" + std::to_string(data.flow) + ","; 
    json += "\"temperature\":" + std::to_string(data.temperature) + ","; 
    json += "\"humidity\":" + std::to_string(data.humidity) + ","; 
    json += "\"pressure\":" + std::to_string(data.pressure); 
    json += "}"; 
    return json; 
}

/**
 * @brief Odešle řetězec přes USB/Serial terminál.
 */
bool BreathAnalyzer::BreathAnalyzer_SendData(std::string prepared_data)
{
    Serial.println(prepared_data.c_str()); 
    return true; 
}

/**
 * @brief Přímý zápis do registrů INA3221 po I2C.
 */
void BreathAnalyzer::writeRegisterINA3221(uint8_t reg, uint16_t value) {
    Wire1.beginTransmission(ADDR_INA3221); 
    Wire1.write(reg);                      // Adresa registru musí předcházet datovým bajtům
    Wire1.write((value >> 8) & 0xFF); 
    Wire1.write(value & 0xFF); 
    Wire1.endTransmission(); 
}

/**
 * @brief Přímé čtení z registrů INA3221 po I2C.
 */
uint16_t BreathAnalyzer::readRegisterINA3221(uint8_t reg) {
    Wire1.beginTransmission(ADDR_INA3221); 
    Wire1.write(reg); 
    Wire1.endTransmission(false); 
    Wire1.requestFrom((uint8_t)ADDR_INA3221, (uint8_t)2); 
    
    uint16_t value = 0; 
    if (Wire1.available() >= 2) { 
        value = Wire1.read() << 8; 
        value |= Wire1.read(); 
    }
    return value; 
}

/**
 * @brief Vypočítá poměr Rs/R0 pro ethanolový senzor TGS2620.
 * Používá naměřené napětí k odvození odporu polovodičové vrstvy.
 * @return Hodnota Rs/R0.
 */
double BreathAnalyzer::BreathAnalyzer_CalculateEthanolRatio(double peak_mV)
{
    double R0 = 232.859;    // Odpor v čistém vzduchu
    double Vc = 5;          // Napětí obvodu
    double RL = 510;        // Diferenciální zátěžový odpor

    if (peak_mV <= 0.0) return 1.0; 

    // Výpočet odporu senzoru (Rs)
    double V_RL = peak_mV / 1000.0; 
    double Rs = ((Vc / V_RL) - 1.0) * RL; 
    
    return Rs / R0; 
}
