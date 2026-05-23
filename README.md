# Patrik Juráň — Portfolio projektů

Jsem student magisterského navazujícího oboru Automatické řízení a informatika v průmyslu 4.0 a zaměřuji se na umělou inteligenci, zpracování dat a embedded systémy. Tento repozitář s názvem portfolio shromažďuje projekty, které jsem vytvořil během svých studentských let a ve svém volném čase. Projekty se pohybují od nízkoúrovňového softwaru pro mikrokontroléry až po kompletní diagnostickou platformu s natrénovaným modely strojového učení.

Každý projekt je samostatný: README v jeho složce popisuje, co dělá a jaký hardware/stack používá.

## Projekty

| # | Projekt | O co jde? | Stack |
|---|---------|----------|-------|
| 1 | [Neinvazivní měření acetonu](non_invasive_acetone_measurement/) | Diplomová práce. Kompletní platforma pro screening diabetu z dechového acetonu: embedded systém s Raspberry Pico 2 W, desktopová aplikace v Qt/QML, FastAPI backend, ML pipeline (klasifikace, regrese, detekce anomálií, shlukování) a Streamlit dashboard. | C++, Python, Qt 6, FastAPI, PostgreSQL, XGBoost, Isolation Forest, K-Means, Streamlit |
| 2 | [Monitor kvality ovzduší](air_quality_monitor/) | Bakalářská práce. Embedded systém s mikropočítačem ESP32 měří 15 veličin (plyny, prachové částice, teplota, vlhkost, atmosférický tlak) na operačnímu systému reálného času (RTOS) FreeRTOS a odesílá data do MySQL databáze přes PHP skript. | C++, FreeRTOS, ESP32, PHP, MySQL |
| 3 | [Autonomní robotické vozidlo](autonomous_robot_vehicle/) | Týmový projekt (soutěž RoboLab): Robot s ESP32 s manuálním a autonomním režimem (sledování čáry), video z ESP32-CAM, detekce ArUco a GUI. | C++, ESP32, Python, OpenCV, UDP/TCP |
| 4 | [Automatický pásový dopravník](automatic_conveyor_belt/) | Týmový projekt (v rámci předmětu na univerzitě): Raspberry Pi 5 třídí a počítá šestihranné matice M8/M10/M12 na dopravníku. Kamera Basler, počítačové vidění (OpenCV), řízení motoru a serv přes Arduino DUE, webové rozhraní ve Flasku. | Python, OpenCV, Flask, Arduino C++, Raspberry Pi |
| 5 | [Automatická dvířka kurníku](automatic_chicken_coop_door/) | Automatické ovládání dvířek s Arduinem reagující na světlo, krokový motor, senzor osvětlení BH1750 a IR bezpečnostní blokování. | C++, Arduino |
| 6 | [Datová analýza](data_analysis/) | Čtyři samostatné analýzy: PID ladění pomocí genetického algoritmu (MATLAB/Simulink), PCA na Iris a Wine, klasifikace sentimentu (NLP), explorativní analýza Titanicu. | MATLAB, Python, Jupyter, scikit-learn |
| 7 | [Strojové a počítačové vidění](machine_and_computer_vision/) | Čtyři OpenCV notebooky: kalibrace a projekce kamery, detekce vad konektorů, detekce obličeje/očí/úsměvu pomocí Haar kaskád, detekce vad štítků. | Python, OpenCV, Jupyter |
| 8 | [MATLAB univerzitní archiv](matlab_university_archive/) | Studijní materiály z teorie řízení (adaptivní, prediktivní a samonastavující se regulátory) a zpracování signálů (DFT, FFT, konvoluce, prosakování spektra). | MATLAB, Simulink |

## Kontakt

Patrik Juráň | [LinkedIn](https://www.linkedin.com/in/patrik-juráň-a852a836a/) | juranpatrik@outlook.com
