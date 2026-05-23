# Strojové a počítačové vidění

Soubor projektů z oblasti počítačového vidění a zpracování obrazu — projekce kamery, průmyslová kontrola kvality a detekce obličejů v reálném čase. Každý dílčí projekt používá klasické i moderní techniky OpenCV k řešení konkrétní úlohy vizuálního rozpoznávání.

---

## Projekty

| # | Projekt | Technika | Aplikace |
|---|---------|----------|----------|
| 1 | [Projekce kamery](camera_projection/) | Projekce kamery | Mapování 3D → 2D |
| 2 | [Detekce vad konektorů](connector_defect_detection/) | Šablonové porovnávání, morfologie | Průmyslová kontrola kvality konektorů |
| 3 | [Detekce obličeje a očí](face_and_eye_detection/) | Haar kaskády | Detekce v reálném čase |
| 4 | [Detekce vad etiket](label_defect_detection/) | Analýza kontur, prahování | Kontrola kvality etiket |

---

## 1. Projekce kamery

Výpočet a použití projekční matice kamery pro mapování 3D souřadnic světa na 2D souřadnice obrazu. Notebook se zabývá odhadem vnitřních a vnějších parametrů kamery, korekcí zkreslení a ověřením projekce na kalibračních terčích.

### Soubory

| Soubor | Popis |
|---|---|
| `projection.ipynb` | Projekce kamery |

---

## 2. Detekce vad konektorů

Automatická kontrola kvality elektrických konektorů pomocí zpracování obrazu. Pipeline detekuje chybějící piny, ohnuté kontakty a chybné zarovnání porovnáním testovaného snímku s referenční šablonou. Použité techniky zahrnují adaptivní prahování, morfologické operace a extrakci příznaků na základě kontur.

### Soubory

| Soubor | Popis |
|---|---|
| `connector_detection.ipynb` | Kompletní detekční pipeline — předzpracování → segmentace → klasifikace vad |
| `images/` | Vzorové snímky konektorů (`konektor1.bmp` – `konektor11.bmp`) |

---

## 3. Detekce obličeje a očí

Detekce obličeje, očí a úsměvu v reálném čase pomocí předtrénovaných Haar kaskádních klasifikátorů z OpenCV.

### Použité kaskádové soubory

| Kaskáda | Detekovaný objekt |
|---|---|
| `haarcascade_frontalface_default.xml` | Čelní obličej |
| `haarcascade_eye.xml` | Oči |
| `haarcascade_smile.xml` | Úsměv |

### Soubory

| Soubor | Popis |
|---|---|
| `face_eye_detection.ipynb` | Detekční pipeline se všemi třemi kaskádami |
| `images/image2.jpeg` | Vzorový testovací snímek |

---

## 4. Detekce vad etiket

Automatická vizuální kontrola tištěných etiket pro kontrolu kvality. Pipeline identifikuje tiskové vady jako jsou šmouhy, posuny, chybějící text nebo nesoulad barev pomocí porovnání obrazu, detekce hran a analýzy kontur.

### Soubory

| Soubor | Popis |
|---|---|
| `label_defect_detection.ipynb` | Pipeline kontroly etiket — referenční porovnání → extrakce vad |
| `images/stitky/` | Vzorové snímky etiket (`stitek-0.png` – `stitek-20.png`) |

---

## Technologický stack

- Python — OpenCV, NumPy, matplotlib
- Jupyter Notebooky — interaktivní vývoj a vizualizace
- OpenCV — Haar kaskády, morfologické operace, analýza kontur, projekce kamery
