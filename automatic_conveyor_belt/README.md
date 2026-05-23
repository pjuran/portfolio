# Automatický pásový dopravník - třídička a počítadlo šestihranných matic

Průmyslově laděný systém pro třídění a počítání šestihranných matic M8 / M10 / M12 na pohybujícím se dopravníkovém pásu. Raspberry Pi 5 obsluhuje pipeline počítačového vidění a webové rozhraní ve Flasku, zatímco Arduino DUE řídí krokový motor, který pohybuje pásem, a dvě serva, která jednotlivé matice odstrčí do jednotlivých krabiček.

---

## Galerie

![Dopravník — schéma](images/img1.PNG)

![Dopravník — celkový pohled](images/img2.PNG)

---

## Přehled technologií

| Vrstva | Technologie |
|---|---|
| Výpočetní část | Raspberry Pi 5 (Python 3.11+) |
| Kamera | Basler USB3.0 přes `pypylon` |
| Počítačové vidění | OpenCV - Cannyho hrany + kontury + `minEnclosingCircle` |
| Webové UI | Flask + MJPEG stream + dotazování v čistém JavaScriptu |
| Linka RPi ↔ MCU | USB sériová linka přes `pyserial` @ 115 200 baud |
| MCU | Arduino DUE (SAM3X8E, 3,3 V) — firmware v C++ |
| Akční členy | 2× servo (MG90S), 1× krokový motor s driverem STEP/DIR/EN |

## Provozní režimy

- Třídění (`trideni`) — centroidový tracker přiřazuje každé detekované matici stabilní ID. Po pevně daném zpoždění (`SERVO_ACTIVATE = 5,5 s`) odpovídající servo odhodí matici do její dráhy: M8 → vpravo, M10 → vlevo, M12 → rovně.
- Počítání (`pocitani`) — každá matice v zorném poli je detekována a započítána právě jednou, když její těžiště překročí vodorovnou „počítací linii" (s pásmem ±10 px pro odolnost vůči výpadkům snímků a vysokým rychlostem pásu).

## Pipeline počítačového vidění

1. Předzpracování — převod do odstínů šedé, vyhlazení Gaussem 9×9 (σ = 2), poté Canny (prahy 50 / 120) a morfologické uzavření 5×5 eliptickým prvkem.
2. ROI maska — ořezává 8 % šířky na každé straně a 3 % nahoře/dole, aby vypadly okraje pásu.
3. Kontury — `findContours(RETR_EXTERNAL)`, filtrace podle poměru plochy (0,002 – 0,15 snímku) a kruhovitosti (4πA / p² ≥ 0,5 pro třídění, volnější pro počítání).
4. Měření — pro každou přijatou konturu `minEnclosingCircle` vrátí pixelový průměr, který je převeden na milimetry kalibrační konstantou (`DEFAULT_PX_PER_MM = 9,72`).
5. Klasifikace — práh nad fyzickým průměrem, díky čemuž je pipeline po zkalibrování nezávislá na výšce kamery a objektivu:

   ```
   d < 15 mm        → M8
   15 ≤ d < 18 mm   → M10
   d ≥ 18 mm        → M12
   ```

`MedianBuffer` přes posledních 3–5 snímků každého sledovaného objektu vyhladí jednorázové odchylky, než se výsledný štítek potvrdí.

## Sériový protokol (Raspberry Pi -> Arduino DUE)

115 200 baud, výchozí port `/dev/ttyACM0` (lze přepsat proměnnou prostředí `ARDUINO_PORT`).

| Příkaz | Účinek |
|---|---|
| `SORT M8` / `SORT M10` / `SORT M12` | Nastaví serva do odpovídající dráhy; po 1 s se automaticky vrátí a odpoví `DONE M…` |
| `RESET` | Okamžitě vrátí obě serva do klidové polohy |
| `START` / `STOP` | Zapne / vypne driver krokového motoru (pás zap / vyp) |
| `SPEED <hz>` | Přepočítá hodnotu RC časovače pro požadovanou frekvenci kroků (1 – 20 000 Hz) |
| `STATUS` | Vrátí stav pásu, aktuální úlohu třídění, stav serv, RC a počet kroků |
| `TEST S1` / `TEST S2` / `TEST MOTOR` | Diagnostické sekvence |

## Hardwarové poznámky

### Pinout Arduina DUE

| Signál | Pin DUE | Účel |
|---|---|---|
| Servo 1 | D9 | Pravé servo pro odstrčení (M8) |
| Servo 2 | D10 | Levé servo pro odstrčení (M10) |
| STEP krokového motoru | D5 | Pulzy generuje ISR TC6 - hardwarově časované |
| DIR krokového motoru | D6 | Směr (`HIGH` = jmenovitý) |
| ENABLE krokového motoru | D7 | Aktivní v nule (`HIGH` = driver vypnutý) |

### Časování krokového motoru

Pulzy generuje kanál 0 TC2 (TC6) s `TIMER_CLOCK3` = 2 625 000 Hz, takže

```
step_frequency = TIMER_CLK / (2 × RC)
```

Výchozí hodnota `DEFAULT_STEP_HZ = 1000`, rozsah 1 – 20 000 Hz.

## Rozložení projektu

```
automatic_conveyor_belt/
├── main.py                       # Vstupní bod Flasku — http://0.0.0.0:5000
├── app/
│   ├── camera/camera_worker.py   # pypylon snímací smyčka + MJPEG buffer + dispatcher
│   ├── vision/
│   │   ├── detection.py          # Canny → kontury → minEnclosingCircle
│   │   └── classification.py     # kalibrace px→mm + prahy + MedianBuffer
│   ├── logic/
│   │   ├── sorting_queue.py      # CentroidTracker, fronta třídění, vlákno servo_worker
│   │   └── counting_tracker.py   # CountingTracker s počítací linií
│   ├── hardware/
│   │   ├── serial_comm.py        # ArduinoSerial 
│   │   ├── motor_control.py      # Příkazy START / STOP / SPEED
│   │   └── servo_control.py      # Příkazy SORT / RESET
│   └── web/
│       ├── api.py                # Flask routy (/, /video_feed, /detection_status, …)
│       └── templates/index.html  # Jednostránkové UI (vlastní CSS, vanilla JS polling)
├── arduino/firmware/firmware.ino # Firmware pro Arduino DUE
├── images/                       # Fotografie projektu
│   ├── img1.PNG
│   └── img2.PNG
├── main.py
└── requirements.txt
```

## Webové rozhraní

Jednostránková Flask aplikace bez externích JS frameworků - vanilla JS, vlastní CSS a vizuální motiv „zelené DPS". Stránka 4× za sekundu dotazuje `GET /detection_status` a poskytuje:

- živý MJPEG feed s detekčním překryvem (kruh, štítek, naměřený průměr v mm),
- ovládání pásu (start, stop, frekvence kroků),
- interaktivní svislou vizualizaci pásu zobrazující každou matici ve frontě s jejím postupem k servům,
- statistiky v reálném čase (M8 / M10 / M12 / celkem) pro oba režimy,
- resetovací tlačítka pro počítadla třídění a počítání.

Klíčové Flask routy:

| Metoda | Routa | Účel |
|---|---|---|
| `GET` | `/` | Vykreslení UI |
| `GET` | `/video_feed` | `multipart/x-mixed-replace` MJPEG stream |
| `POST` | `/switch_mode` | Přepnutí mezi `trideni` a `pocitani` |
| `GET` | `/detection_status` | JSON snímek stavu pro dotazování (obsah podle režimu) |
| `POST` | `/spustit`, `/zastavit`, `/motor_speed` | Ovládání pásu (`START`, `STOP`, `SPEED N`) |
| `POST` | `/reset_stats`, `/reset_counting` | Vynulování počítadel |
