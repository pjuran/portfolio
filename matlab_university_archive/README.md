# MATLAB univerzitní archiv

Archiv univerzitních úloh v MATLABu a Simulinku z předmětů Teorie řízení a Zpracování signálů. Každý modul obsahuje MATLAB skripty (`.m`) a tam, kde je to relevantní, i simulační modely v Simulinku (`.slx`) pro ověření.

---

## Moduly

| # | Modul | Témata | Soubory |
|---|-------|--------|---------|
| 1 | [Teorie řízení](control_engineering/) | Identifikace systému, PID regulátory, adaptivní řízení | 12 skriptů + 3 modely v Simulinku |
| 2 | [Zpracování signálů](signal_processing/) | Fourierova analýza, konvoluce, prosakování spektra | 8 skriptů |

---

## 1. Teorie řízení

Komplexní pokrytí návrhu a identifikace regulačních systémů — od klasického ladění PID přes adaptivní samonastavující se regulátory až po prediktivní řízení. Všechny implementace obsahují simulační ověření v Simulinku.

### Regulátory

| Skript | Typ regulátoru |
|---|---|
| `sim_verification_deterministic_digital_pid_z_n_tuning` | Diskrétní PID s laděním podle Zieglera-Nicholse |
| `sim_verification_self_tuning_digital_pid_ziegler_nichols` | Samonastavující se PID (Ziegler-Nichols) |
| `sim_verification_self_tuning_digital_pid_pole_placement` | Samonastavující se PID (přiřazení pólů) |
| `sim_verification_self_tuning_controller_algebraic_theory` | Samonastavující se regulátor založený na algebraické teorii |
| `sim_verification_marsik_adaptive_controller` | Adaptivní regulátor podle Maršíka |
| `predictive_controller_design` | Prediktivní regulátor |

### Identifikace systému

| Skript | Technika |
|---|---|
| `analysis_of_linear_continuous_dynamic_system` | Analýza přenosové funkce |
| `parameterization_of_step_response` | Parametrizace přechodové odezvy |
| `parameterization_of_a_dynamic_model_using_batch_and_recursive_least_squares` | Běžná a rekurzivní metoda nejmenších čtverců |
| `excitation_of_linear_dynamic_system_by_prbs_generator` | Buzení PRBS a identifikace systému |
| `calculation_of_impulse_response_using_correlation_analysis` | Impulzní odezva z korelační analýzy |
| `statistical_evaluation_of_input_and_output_variables_of_linear_dynamic_system` | Statistická analýza vstupů a výstupů |

---

## 2. Zpracování signálů

Základní pojmy digitálního zpracování signálů implementované v MATLABu — syntéza signálů, Fourierova analýza, konvoluce a spektrální analýza s vlivem oken.

### Témata

| Skript | Téma |
|---|---|
| `signal_generation` | Syntéza standardních signálů (sinus, obdélník, pila, impulz) |
| `signal_characteristics` | Analýza v časové oblasti — energie, výkon, RMS, autokorelace |
| `fourier_series` | Rozvoj do Fourierovy řady a rekonstrukce z harmonických složek |
| `discrete_fourier_transform` | Výpočet DFT a frekvenční reprezentace |
| `convolution_vol1` | Lineární konvoluce — teorie a příklady |
| `convolution_vol2` | Cyklická konvoluce a metoda overlap-add |
| `random_signal` | Statistická analýza náhodných / stochastických signálů |
| `spectrum_leakage` | Prosakování spektra, okénkové funkce a jejich vliv |

---

## Struktura projektu

```
matlab_university_archive/
├── control_engineering/
│   ├── controllers/          # PID, adaptivní a prediktivní regulátory
│   │   ├── *.m               # MATLAB skripty
│   │   └── *.slx             # Modely v Simulinku
│   │   
│   └── identification/       # Techniky identifikace systému
│       ├── *.m
│       └── *.slx
└── signal_processing/
    └── *.m                   # MATLAB skripty pro jednotlivá témata
```

## Technologický stack

- MATLAB — numerické výpočty a skriptování
- Simulink — bloková simulace a ověřování regulátorů
- Control System Toolbox — přenosové funkce, geometrické místo kořenů, Bodeho charakteristiky
- Signal Processing Toolbox — FFT, okna, spektrální analýza
