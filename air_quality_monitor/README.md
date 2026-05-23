# Monitor kvality ovzduší

Embedded systém pro monitorování okolního prostředí postavená na mikropočítači ESP32, který v reálném čase měří 15 veličin a ukládá data do MySQL databáze. Tento projekt vznikl jako bakalářská práce a účastnil jsem se s ním na soutěži STOČ (Studentská tvůrčí odborná činnost) 2025 na VŠB, kde jsem získal 2. místo. Součástí systému je vlastní DPS, TFT displej s informačním panelem a PHP skript pro komunikaci s databází a ukládání dat. 

---

## Přehled

Kvalita vzduchu ve vnitřním i venkovním prostředí přímo ovlivňuje lidské zdraví, ale většina cenově dostupných senzorů měří jen jeden nebo dva parametry. Tento projekt přináší komplexní multisenzorové měřicí zařízení, které je schopné zachytit teplotu, vlhkost, atmosférický tlak, prachové částice (PM1,0 / PM2,5 / PM4,0 / PM10) a širokou škálu plynných životu nebezpečných látek.

Software je postaven na FreeRTOS a běží ve třech souběžných úlohách synchronizovaných pomocí semaforu. Semafor koordinuje čtení senzorů, aktualizaci displeje a vstupy z fyzických přepínačů.

## Hlavní vlastnosti

| Kategorie | Podrobnosti |
|---|---|
| Mikrokontrolér | ESP32 s Wi-Fi (konfigurace přes WiFiManager) |
| Plynové senzory | CO₂, CO, NO₂, NH₃, H₂, C₂H₅OH (ethanol), CH₄, O₃ |
| Senzor prachových částic | Sensirion SPS30 - PM1,0, PM2,5, PM4,0, PM10 (µg/m³) |
| Meteorologické veličiny | Teplota (°C), vlhkost (%), atmosférický tlak (hPa) |
| Displej | TFT LCD zobrazující aktuální hodnoty a stav systému |
| Ukládání dat | do MySQL databáze přes PHP skript |
| Měřicí režimy | Krátký interval (~10 s) a dlouhý interval (60 s) volitelný hardwarovým přepínačem |

## Architektura

Software na ESP32 čte všech 15 hodnot ze senzorů a odesílá je přes Wi-Fi jako HTTP GET požadavek na PHP skript běžící na lokálním XAMPP serveru. PHP skript přijatá data validuje, ošetří je proti SQL injection a vkládá nový řádek do MySQL databáze. Současně software vykresluje všechny aktuální hodnoty na TFT displeji připojeném přes SPI sběrnici.

### Návrh úloh ve FreeRTOS

Firmware běží ve třech souběžných FreeRTOS úlohách koordinovaných pomocí mutex semaforu:

- Task_Switches - sleduje fyzická tlačítka a přepínače na panelu (zapnutí, start, stop, reset, interval měření). Řídí životní cyklus zbylých dvou úloh pozastavováním a obnovováním podle vstupu od uživatele.
- Task_Measuring - čte hodnoty ze všech senzorů (koncentrace plynů, prachové částice ze SPS30, teplota, vlhkost, tlak), data zabalí a odešle do databáze.
- Task_Disp_Mainpage - vykresluje informační panel se živými hodnotami ze senzorů na TFT displeji, včetně stavu Wi-Fi, stavu měření a aktuálně zvoleného intervalu.

## Měřené parametry

| # | Parametr | Jednotka | Senzor |
|---|----------|----------|--------|
| 1 | Teplota | °C | BME280 |
| 2 | Vlhkost | % | BME280 |
| 3 | Atmosférický tlak | hPa | BME280 |
| 4 | CO₂ | ppm | MH-Z19B |
| 5 | CO | ppm | SEN0377 |
| 6 | NO₂ | ppm | SEN0377 |
| 7 | NH₃ | ppm | SEN0377 |
| 8 | H₂ | ppm | SEN0377 |
| 9 | C₂H₅OH (ethanol) | ppm | SEN0377 |
| 10 | CH₄ (methan) | ppm | SEN0377 |
| 11 | O₃ (ozon) | µg/m³ | SP3-61-00  |
| 12 | PM1,0 | µg/m³ | Sensirion SPS30 |
| 13 | PM2,5 | µg/m³ | Sensirion SPS30 |
| 14 | PM4,0 | µg/m³ | Sensirion SPS30 |
| 15 | PM10 | µg/m³ | Sensirion SPS30 |

## Struktura projektu

```
air_quality_monitor/
├── embedded/
│   ├── main.ino                 # Hlavní soubor (ESP32)
│   ├── MeasurementDevice.cpp    # Knihovna pro obsluhu senzorů a periferií
│   └── MeasurementDevice.h      # Knihovna pro obsluhu senzorů a periferií
├── database/
│   └── Odeslani_dat.php         # PHP skript pro zápis dat do MySQL
├── schematics/
│   ├── Schema_desky.sch/.brd    # Schéma a layout hlavní DPS
│   ├── Schema_senzory.sch/.brd  # Schéma a layout senzorové desky
│   └── Zapojeni_mericiho_systemu.sxe  # Schéma zapojení systému
└── images/
    ├── img1.jpg
    └── img2.jpg
```

## Galerie

![Fotografie zařízení 1](images/img1.jpg)

![Fotografie zařízení 2](images/img2.jpg)

## Technologický stack

- Firmware: C/C++ (Arduino framework), FreeRTOS
- Backend: PHP 7+, MySQL (XAMPP)
- Návrh hardwaru: Eagle PCB (`.sch` / `.brd`)
- Komunikace: HTTP přes Wi-Fi (WiFiManager pro konfiguraci)
