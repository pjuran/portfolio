# Datová analýza

Soubor projektů z oblasti datové analýzy a strojového učení — optimalizace pomocí genetického algoritmu, analýza hlavních komponent, zpracování přirozeného jazyka a explorativní analýza dat. Každý dílčí projekt demonstruje jinou analytickou techniku použitou na datech

---

## Projekty

| # | Projekt | Technika | Jazyk |
|---|---------|----------|-------|
| 1 | [PID regulátor laděný genetickým algoritmem](genetic_algorithm_pid_controller/) | Genetický algoritmus, ladění PID, Simulink | MATLAB |
| 2 | [PCA analýza](pca_analysis/) | Analýza hlavních komponent | Python (Jupyter) |
| 3 | [Sentiment recenzí](sentiment_analysis_of_reviews/) | NLP, klasifikace textu, hodnocení sentimentu | Python (Jupyter) |
| 4 | [Analýza Titanicu](titanic_analysis/) | Explorativní analýza, pravděpodobnost přežití, pivotní tabulky | Python |

---

## 1. PID regulátor laděný genetickým algoritmem

Optimalizace parametrů PID regulátoru (Kp, Ki, Kd) pro soustavu druhého řádu pomocí vlastního genetického algoritmu napsaného od základu v MATLABu. GA vyvíjí populaci kandidátních konfigurací regulátoru pomocí selekce, křížení a mutace a minimalizuje kritérium kvality v časové oblasti. Výsledky jsou ověřeny vůči Metodě požadovaného modelu (MPM) v simulaci v Simulinku.

GA pipeline sleduje standardní evoluční cyklus: inicializace populace → vyhodnocení fitness → turnajová selekce → jednobodové křížení → bitová mutace → elitismus → opakování až do konvergence.

### Soubory

| Soubor | Popis |
|---|---|
| `genetic_algorithm/GA/ga_main.m` | Vstupní bod GA a hlavní smyčka |
| `genetic_algorithm/GA/ga_fitness.m` | Fitness funkce (cena přechodové odezvy) |
| `genetic_algorithm/GA/ga_crossover.m` | Operátor jednobodového křížení |
| `genetic_algorithm/GA/ga_mutation.m` | Operátor bitové mutace |
| `genetic_algorithm/GA/ga_selection_tournament.m` | Turnajová selekce |
| `genetic_algorithm/GA/ga_elite.m` | Elitismus — zachování nejlepších jedinců |
| `genetic_algorithm/GA/ga_visualize.m` | Vykreslení konvergence a výsledků |
| `MPM.m` | Referenční řešení Metody požadovaného modelu |
| `MPM_porovnani.slx` | Simulink model pro porovnání GA vs. MPM |

![Porovnání přechodové odezvy GA vs. MPM](genetic_algorithm_pid_controller/images/img1.PNG)

---

## 2. PCA analýza

Analýza hlavních komponent (PCA) aplikovaná na dva klasické datasety:

- Iris dataset — redukce dimenze 4 měřených příznaků květin na 2D/3D pro vizualizaci a analýzu separability shluků.
- Wine dataset — PCA na 13 příznaků z chemické analýzy pro identifikaci dominantních směrů rozptylu a vyhodnocení separability tříd.

Obě analýzy jsou v Jupyter Notebookech s knihovnami scikit-learn a matplotlib — obsahují scree ploty, podíly vysvětlené variance a biploty.

### Soubory

| Soubor | Popis |
|---|---|
| `iris.ipynb` | PCA na Iris datasetu |
| `vine.ipynb` | PCA na Wine datasetu |

---

## 3. Sentiment recenzí

Pipeline zpracování přirozeného jazyka pro klasifikaci sentimentu textových recenzí. Notebook pokrývá předzpracování textu (tokenizace, odstranění stop slov, lemmatizace), extrakci příznaků (TF-IDF / Bag of Words) a klasifikaci pomocí modelů strojového učení. Výkonnost je vyhodnocena standardními NLP metrikami.

### Soubory

| Soubor | Popis |
|---|---|
| `nlp.ipynb` | NLP, klasifikace textu, hodnocení sentimentu |

---

## 4. Analýza Titanicu

Explorativní analýza dat o cestujících Titanicu — zkoumá pravděpodobnost přežití v několika demografických dimenzích: pohlaví, třída lístku, věková skupina a cena lístku. Analýza zahrnuje binování věkových skupin, vícerozměrné pivotní tabulky a podrobně okomentované matplotlib vizualizace.

### Vizualizované klíčové zjištění

- Histogram rozdělení věku
- Míra přežití podle pohlaví, třídy a věkové skupiny
- Bodový graf cena lístku vs. přežití
- Kombinovaná pivotní analýza (pohlaví × třída × věková skupina)

### Soubory

| Soubor | Popis |
|---|---|
| `titanic.py` | Kompletní EDA skript s matplotlib subgrafy |
| `titanic.csv` | Dataset cestujících |

---

## Technologický stack

- MATLAB + Simulink (PID regulátor laděný GA)
- Python — pandas, matplotlib, scikit-learn, NLTK/spaCy
- Jupyter Notebooky — interaktivní analýza a vizualizace
