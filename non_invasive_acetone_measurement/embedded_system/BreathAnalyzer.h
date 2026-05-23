#ifndef BREATH_ANALYZER_H 
#define BREATH_ANALYZER_H 

// Definice knihoven
#include <SPI.h> 
#include <Wire.h> 
#include <string> 
#include <sstream> 
#include <U8g2lib.h> 
#include <SFM3300.h> 
#include <Adafruit_Sensor.h> 
#include <Adafruit_BME280.h> 
#include <Adafruit_ADS1X15.h> 
#include <INA226_WE.h> 

// Definice adres I2C senzorů
#define ADDR_ADS1115            0x48 
#define ADDR_BME280             0x76 
#define ADDR_SFM3300            0x40 
#define ADDR_INA226             0x40 
#define ADDR_INA3221            0x41 

// Definice neplatné hodnoty
#define INVALID_VALUE           NAN 

// Definice offsetu a scale faktoru pro SFM3300
#define SFM3300_OFFSET          32768.0 
#define SFM3300_SCALEFACTOR     120.0 

// Definice konstant pro NTC termistor
#define NTC_VCC                 3.3 
#define NTC_R_REF               10000.0 
#define NTC_R_25                10000.0 
#define NTC_BETA                3950.0 
#define NTC_T0                  298.15 

// Definice úbytku napětí na diodě pro INA226
#define INA226_DIODE_DROP       0.79 

// Definice prahových hodnot pro baterii
#define BAT_MIN_VOLTAGE         6.00 
#define BAT_MAX_VOLTAGE         8.40 

// Definice pinů pro Raspberry Pi Pico 2W

// LED 
#define PIN_RED                 6    
#define PIN_GREEN               7    
#define PIN_BLUE                8    

// Tlačítka
#define PIN_SWITCH1             3    
#define PIN_SWITCH2             2    
#define PIN_SWITCH3             5    
#define PIN_SWITCH4             4    

// Reset SFM3300
#define PIN_RESET_SFM3300       22   

// Displej
#define PIN_DISP_CLOCK          10   
#define PIN_DISP_DATA           11   
#define PIN_DISP_CS             13   
#define PIN_DISP_DC             14   
#define PIN_DISP_RESET          12   

// Interní NTC termistory
#define PIN_INTERN_NTC1         27   
#define PIN_INTERN_NTC2         26   

// Ventilátor
#define PIN_PWM_FAN             20   

// I2C sběrnice
#define PIN_I2C0_SDA            16   
#define PIN_I2C0_SCL            17   
#define PIN_I2C1_SDA            18   
#define PIN_I2C1_SCL            19   

// Kanály tříkanálového senzoru INA3221
enum BreathAnalyzer_INA3221_Channel 
{
    INA3221_CHANNEL_1 = 1, 
    INA3221_CHANNEL_2 = 2, 
    INA3221_CHANNEL_3 = 3  
};

// Režim čtení ADC převodníku ADS1115 (diferenční a proti GND)
enum BreathAnalyzer_ADS1115_State 
{
    STATE_DIFFERENCE = 0, 
    STATE_SINGLEENDED = 1 
};

// Čtyři vstupní kanály ADS1115
enum BreathAnalyzer_ADS1115_Channel 
{
    CHANNEL_0 = 0, 
    CHANNEL_1 = 1, 
    CHANNEL_2 = 2, 
    CHANNEL_3 = 3  
};

/**
 * @struct BreathAnalyzer_Data
 * @brief Hlavní výstupní struktura pro uchování dat z měření
 */
struct BreathAnalyzer_Data 
{
    double acetone; 
    double ethanol; 
    double flow; 
    double temperature; 
    double humidity; 
    double pressure; 
};

/**
 * @struct BreathAnalyzer_Intern_Battery_Temperature
 * @brief Struktura pro uchování teplot baterií.
 */
struct BreathAnalyzer_Intern_Battery_Temperature 
{
    double temperature1; 
    double temperature2; 
};

/**
 * @struct BreathAnalyzer_Intern_INA3221_Data
 * @brief Struktura pro data z tříkanálového senzoru INA3221.
 */
struct BreathAnalyzer_Intern_INA3221_Data 
{
    double BusVoltage; 
    double ShuntVoltage; 
    double Current; 
    double LoadVoltage; 
    double Power_mW;  
};

/**
 * @struct BreathAnalyzer_Intern_INA226_Data
 * @brief Struktura pro data ze senzoru napětí a proudu INA226.
 */
struct BreathAnalyzer_Intern_INA226_Data 
{
    double BusVoltage; 
    double ShuntVoltage; 
    double Current; 
    double LoadVoltage; 
    double Power_mW; 
    int BatteryPercentage; 
};
typedef unsigned int UINT; 

/**
 * @class BreathAnalyzer
 * @brief Hlavní řídicí třída embedded systému
 * 
 * Zajišťuje inicializaci hardwaru, vyčítání fyzikálních senzorů a zpracování dat
 * pro uživatelské rozhraní a analýzu.
 */
class BreathAnalyzer
{
public:

    /**
     * @brief Konstruktor třídy, inicializuje vnitřní instance.
     */
    BreathAnalyzer(); 

    /**
     * @brief Destruktor třídy.
     */
    ~BreathAnalyzer(); 

    /**
     * @brief Inicializuje veškerý hardware a senzory.
     * @return true při úspěšné inicializaci.
     */
    bool BreathAnalyzer_Inicialization(); 

    /**
     * @brief Převede naměřená data do formátu JSON.
     * @param data Struktura s naměřenými daty.
     * @return JSON řetězec.
     */
    std::string BreathAnalyzer_PrepareJSONData(BreathAnalyzer_Data data); 

    /**
     * @brief Odešle data přes sériovou linku.
     * @param prepared_data JSON řetězec k odeslání.
     * @return true při úspěšném odeslání.
     */
    bool BreathAnalyzer_SendData(std::string prepared_data); 

    /**
     * @brief Přečte stav fyzického tlačítka s ošetřením logiky.
     * @param sw Číslo pinu tlačítka.
     * @return true pokud je tlačítko aktivní.
     */
    bool BreathAnalyzer_ReadSwitchState(UINT sw); 

    /**
     * @brief Přečte hodnotu acetonu ze senzoru.
     * @return Aceton v mV.
     */
    double BreathAnalyzer_ReadAcetone(); 

    /**
     * @brief Přečte hodnotu ethanolu ze senzoru.
     * @return Ethanol v mV.
     */
    double BreathAnalyzer_ReadEthanol(); 

    /**
     * @brief Přečte průtok dechu ze senzoru SFM3300.
     * @return Průtok v sl/min.
     */
    double BreathAnalyzer_ReadBreathFlow(); 

    /**
     * @brief Přečte teplotu dechu.
     * @return Teplota ve stupních Celsia.
     */
    double BreathAnalyzer_ReadBreathTemperature(); 

    /**
     * @brief Přečte atmosférický tlak.
     * @return Tlak v hPa.
     */
    double BreathAnalyzer_ReadBreathAtmPressure(); 

    /**
     * @brief Přečte vlhkost vzduchu.
     * @return Relativní vlhkost v %.
     */
    double BreathAnalyzer_ReadBreathHumidity(); 

    /**
     * @brief Vypočítá Rs/R0 poměr pro ethanolový senzor.
     * @param peak_mV Peak napětí v mV.
     * @return Bezrozměrný poměr Rs/R0.
     */
    double BreathAnalyzer_CalculateEthanolRatio(double peak_mV); 

    /**
     * @brief Přečte vnitřní teploty baterií.
     * @return Struktura s teplotami.
     */
    BreathAnalyzer_Intern_Battery_Temperature BreathAnalyzer_ReadInternTemperature(); 

    /**
     * @brief Přečte data z INA3221.
     * @param channel Kanál INA3221.
     * @return Struktura s daty o napájení.
     */
    BreathAnalyzer_Intern_INA3221_Data BreathAnalyzer_Read_INA3221(BreathAnalyzer_INA3221_Channel channel); 

    /**
     * @brief Přečte data z INA226.
     * @return Struktura s daty o napájení.
     */
    BreathAnalyzer_Intern_INA226_Data BreathAnalyzer_Read_INA226(); 

    /**
     * @brief Nastaví barvu RGB LED indikátoru.
     * @param red Jas červené (0-255).
     * @param green Jas zelené (0-255).
     * @param blue Jas modré (0-255).
     * @return true při úspěšném nastavení.
     */
    bool BreathAnalyzer_SetIndicatorLight(UINT red, UINT green, UINT blue); 

    /**
     * @brief Nastaví PWM pro ventilátor.
     * @param dutycycle Hodnota 0-255
     * @return true při úspěšném nastavení.
     */
    bool BreathAnalyzer_SetPWM(UINT dutycycle); 

    /**
     * @brief Spustí úvodní animaci při startu.
     */
    void BreathAnalyzer_BootAnimation();
    
    /**
     * @brief Vykreslí obrazovku úsporného režimu.
     * @param power Data o napájení.
     * @param usbConnected Stav USB připojení.
     * @param serialConnected Stav sériové linky.
     */
    void BreathAnalyzer_DrawSleep(BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected);

    /**
     * @brief Vykreslí hlavní dashboard s daty.
     * @param page Číslo stránky.
     * @param data Naměřená data.
     * @param power Data o napájení.
     * @param ch1, ch2, ch3 Data z INA3221.
     * @param ntc Teploty baterií.
     * @param usbConnected Stav USB.
     * @param serialConnected Stav sériové linky.
     */
    void BreathAnalyzer_DrawDashboard(int page, BreathAnalyzer_Data data, BreathAnalyzer_Intern_INA226_Data power, 
                                      BreathAnalyzer_Intern_INA3221_Data ch1, BreathAnalyzer_Intern_INA3221_Data ch2, 
                                      BreathAnalyzer_Intern_INA3221_Data ch3, BreathAnalyzer_Intern_Battery_Temperature ntc, 
                                      bool usbConnected, bool serialConnected);

    /**
     * @brief Vykreslí animaci načítání/zpracování.
     * @param frame Aktuální snímek animace.
     * @param power Data o napájení.
     * @param usbConnected Stav USB.
     * @param serialConnected Stav sériové linky.
     */
    void BreathAnalyzer_DrawLoading(int frame, BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected);

    /**
     * @brief Vykreslí notifikační okno.
     * @param title Nadpis.
     * @param line1, line2 Textové řádky.
     * @param power Data o napájení.
     * @param usbConnected Stav USB.
     * @param serialConnected Stav sériové linky.
     */
    void BreathAnalyzer_DrawNotification(String title, String line1, String line2, BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected);

private:

    /**
     * @brief Čte hodnotu z ADS1115 ADC.
     * @param channel Kanál ADC.
     * @param state Režim měření (diferenciální/single-ended).
     * @param gain Zesílení ADC.
     * @return Naměřená hodnota v mV.
     */
    double BreathAnalyzer_ReadADS1115(BreathAnalyzer_ADS1115_Channel channel, BreathAnalyzer_ADS1115_State state, adsGain_t gain); 

    /**
     * @brief Čte hodnotu z registru INA3221.
     * @param reg Adresa registru.
     * @return 16ti bitová hodnota registru.
     */
    uint16_t readRegisterINA3221(uint8_t reg); 
    /**
     * @brief Zapíše hodnotu do registru INA3221.
     * @param reg Adresa registru.
     * @param value Hodnota k zápisu.
     */
    void writeRegisterINA3221(uint8_t reg, uint16_t value); 

    /**
     * @brief Vykreslí stavový řádek na displeji.
     * @param power Data o napájení.
     * @param usbConnected Stav USB.
     * @param serialConnected Stav sériové linky.
     */
    void drawStatusBar(BreathAnalyzer_Intern_INA226_Data power, bool usbConnected, bool serialConnected);

private:
    Adafruit_ADS1X15 ADS1115;                       // 16bit ADC
    Adafruit_BME280 BME280;                         // Senzor teploty, vlhkosti a tlaku
    SFM3300 SFM3300_FLOW;                           // Průtokoměr
    INA226_WE INA226;                               // Senzor napětí a proudu
    U8G2_SH1106_128X64_NONAME_F_4W_SW_SPI SH1106;   // OLED displej 128x64 SPI
};

#endif 

