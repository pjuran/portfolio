# Autonomní robotické vozidlo

Robotické vozidlo postavené na mikropočítači ESP32 se dvěma provozními režimy - manuální dálkové ovládání a autonomní sledování čáry s regulátorem - doplněná o multisenzorovou telemetrii v reálném čase, živý video stream z ESP32-CAM, detekci ArUco značek a dispečerský panel v Pythonu. Tento projekt byl vytvořen v rámci soutěže na univerzitě (RoboLab) - na postavení robota bylo pouze 48 hodin, poté musel být funkční a spolehlivý.

---

## Přehled

Tento projekt realizuje kompletní robotický systém, který lze ovládat dálkově přes Wi-Fi nebo nechat autonomně projíždět trasu. Mikrokontrolér ESP32 řídí motory, sběr dat ze senzorů a bezdrátovou komunikaci, zatímco doprovodná aplikace v Pythonu na PC poskytuje bohaté grafické rozhraní s živým videem, telemetrickým překrytím a funkcemi počítačového vidění.

## Hlavní vlastnosti

| Vlastnost | Popis |
|---|---|
| Dvojí režim | Manuální (klávesnice WASD) a autonomní (sledování čáry) |
| Živé video | TCP video stream z ESP32-CAM se zobrazením v reálném čase |
| Detekce ArUco | Rozpoznávání fiduciálních značek pomocí OpenCV pro identifikaci orientačních bodů |
| 6-DOF IMU | MPU-6050 — akcelerometr a gyroskop pro data o orientaci a pohybu |
| Dvojí senzory | Ultrazvukový (HY-SRF05, až 450 cm) + laserový (VL53L0X, přesnost v mm) |
| 5kanálové IR pole | Senzor pro sledování čáry v autonomním režimu |
| UDP telemetrie | Obousměrná komunikace na 10 Hz (příkazy ↔ data ze senzorů) |
| Dispečerský panel GUI | Dashboard v Pythonu / OpenCV s odečty ze senzorů v reálném čase a přepínáním režimu |

## Architektura systému

Systém se skládá ze tří komunikujících uzlů propojených přes lokální Wi-Fi Access Point hostovaný ESP32:

- ESP32 (robot) — řídí motorové ovladače, čte všechny senzory (IMU MPU-6050, laser VL53L0X, ultrazvuk HY-SRF05, 5kanálové IR pole) a komunikuje přes UDP na 10 Hz. Přijímá příkazy pro rychlost motorů z PC a v každém cyklu odesílá kompletní telemetrický paket.
- ESP32-CAM — odesílá JPEG snímky přes TCP spojení do PC. PC přijímá každý snímek jako sekvenci bajtů s předponou délky, dekóduje ho a zobrazuje v reálném čase.
- PC (Python) — hostí dispečerský panel postavený nad OpenCV. Vykresluje živý obraz, překrývá detekce ArUco značek, zobrazuje parsovaná telemetrická data (vzdálenosti, IMU, IR senzory čáry) a zpracovává vstup z klávesnice v manuálním režimu nebo spouští autonomní režim.

## Telemetrický protokol

PC → robot (UDP, příkazy pro motory):
```
L:<speed>,R:<speed>     (např. "L:200,R:200")
```

Robot → PC (UDP, data ze senzorů na 10 Hz):
```
S:U<cm>,L<mm>,Ax<raw>,Ay<raw>,Az<raw>,T<°C>,Gx<raw>,Gy<raw>,Gz<raw>,IR:<5bits>
```

## Struktura projektu

```
autonomous_robot_vehicle/
├── main.ino      # Software ESP32 - motory, senzory, Wi-Fi AP, UDP
└── main.py       # Dispečerský panel v Pythonu — GUI, video, ArUco
```

## Galerie

![Robot — boční pohled](images/img1.jpeg)

![Robot — pohled shora](images/img2.jpeg)

![Dispečerský panel](images/img3.PNG)

## Technologický stack

- Embedded: C++ (Arduino framework), ESP32, ESP32-CAM
- PC aplikace: Python, OpenCV, NumPy
- Komunikace: Wi-Fi AP, UDP, TCP
- Senzory: MPU-6050, VL53L0X, HY-SRF05, 5kanálové IR
- Počítačové vidění: detekce ArUco značek (cv2.aruco)
