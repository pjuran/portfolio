"""
Syntetic_dataset.py
"""

import numpy as np
import pandas as pd


def generate_synthetic_data(n_samples=50000, start_date="2025-01-12", random_seed=42):
    """
    Generuje syntetický dataset simulující měření acetonu v dechu a související biometrická data
    u zdravých jedinců a pacientů s diabetem 1. a 2. typu. Respektuje fyziologické, klinické
    a fyzikální korelace.

    Cílové rozložení tříd
        0 = Norma:         ~40%   (glukóza 3.3–10.0 mmol/L)
        1 = Hypoglykémie:  ~25%   (glukóza < 3.3 mmol/L)
        2 = Hyperglykémie: ~25%   (glukóza > 10.0 mmol/L)
        3 = Opilost:       ~10%   (ethanol >= 50 ppm, glukóza v normě)

    - n_samples: Počet generovaných řádků (výchozí: 50 000)
    - start_date: Počáteční datum pro timestamp generátor
    - random_seed: Seed pro reprodukovatelnost pseudonáhodných dat
    - vrací pd.DataFrame: Tabulka obsahující vygenerované sloupce (vč. environmentálních,
                     biometrických a senzorových dat a cílových proměnných)
    """
    np.random.seed(random_seed)

    # Inicializace DataFrame a časové značky
    df = pd.DataFrame({'id': np.arange(1, n_samples + 1)})
    start = pd.to_datetime(start_date)
    df['timestamp'] = start + pd.to_timedelta(np.random.rand(n_samples) * 365, unit='D')

    # Demografie a nemoc
    # 0 = Zdravý (40%), 1 = T1D (30%), 2 = T2D (30%)
    df['disease'] = np.random.choice([0, 1, 2], p=[0.4, 0.3, 0.3], size=n_samples)
    mask_0 = df['disease'] == 0
    mask_1 = df['disease'] == 1
    mask_2 = df['disease'] == 2

    # Pohlaví: 0 = Muž, 1 = Žena
    df['gender'] = np.random.choice([0, 1], size=n_samples)
    mask_m = df['gender'] == 0

    # Věk
    age = np.zeros(n_samples)
    age[mask_0] = np.random.normal(40, 15, mask_0.sum())
    t1d_peaks = np.random.choice([15, 45], p=[0.6, 0.4], size=mask_1.sum())
    age[mask_1] = np.random.normal(t1d_peaks, 5)
    age[mask_2] = np.random.normal(55, 10, mask_2.sum())
    mask_other = df['disease'] > 2
    age[mask_other] = np.random.normal(50, 15, mask_other.sum())
    df['age'] = np.clip(np.round(age), 5, 90).astype(int)

    # Výška (cm)
    height = np.zeros(n_samples)
    height[mask_m]  = np.random.normal(178, 7, mask_m.sum())
    height[~mask_m] = np.random.normal(165, 6, (~mask_m).sum())
    child_mask = df['age'] < 18
    height[child_mask] = np.clip(height[child_mask] * (df['age'][child_mask] / 18) + 20, 100, 180)
    df['height'] = np.round(height, 1)

    # BMI
    target_bmi = np.zeros(n_samples)
    target_bmi[mask_0] = np.random.normal(23.5, 3, mask_0.sum())
    target_bmi[mask_1] = np.random.normal(28.2, 2.5, mask_1.sum())
    target_bmi[mask_2] = np.random.normal(32.8, 5, mask_2.sum())
    target_bmi[mask_other] = np.random.normal(26.0, 4, mask_other.sum())
    morbid_mask = (df['disease'] == 2) & (np.random.rand(n_samples) < 0.1)
    target_bmi[morbid_mask] = np.random.normal(42, 5, morbid_mask.sum())
    target_bmi = np.clip(target_bmi, 15, 60)
    df['weight'] = np.round(target_bmi * ((df['height'] / 100) ** 2), 1)
    df['bmi']    = np.round(df['weight'] / ((df['height'] / 100) ** 2), 2)

    # Životní styl, strava a stres
    df['diet']     = np.random.choice([0, 1, 2, 3], p=[0.8, 0.05, 0.1, 0.05], size=n_samples)
    df['fasting']  = np.random.choice([0, 1], p=[0.85, 0.15], size=n_samples)
    df['lastmeal'] = np.random.choice([0, 1, 2, 3], p=[0.1, 0.2, 0.4, 0.3], size=n_samples)
    df['sports']   = np.random.choice([0, 1, 2, 3, 4], p=[0.2, 0.3, 0.3, 0.15, 0.05], size=n_samples)
    df['stress']   = np.round(np.random.beta(2, 5, size=n_samples) * 10).astype(int)
    df['smoking']  = np.random.choice([0, 1], p=[0.8, 0.2], size=n_samples)
    df['foodtype'] = np.random.choice([0, 1, 2, 3, 4], p=[0.3, 0.15, 0.4, 0.1, 0.05], size=n_samples)

    # Metabolické jádro (aceton, glukóza, inzulin)
    glucose     = np.zeros(n_samples)
    insulin     = np.zeros(n_samples)
    acetone_ppm = np.zeros(n_samples)

    # Základní distribuce glukózy [mmol/L]
    glucose[mask_0] = np.random.normal(5.0, 0.55, mask_0.sum())  
    glucose[mask_1] = np.random.normal(5.6, 1.4, mask_1.sum())  
    glucose[mask_2] = np.random.normal(5.4, 1.2, mask_2.sum())

    insulin[mask_0] = np.random.normal(10, 5,  mask_0.sum())
    insulin[mask_1] = np.random.normal(15, 10, mask_1.sum())
    insulin[mask_2] = np.random.normal(30, 15, mask_2.sum())

    acetone_ppm[mask_0] = np.random.lognormal(mean=np.log(0.8), sigma=0.4, size=mask_0.sum())
    acetone_ppm[mask_1] = np.random.lognormal(mean=np.log(6.0), sigma=1.0, size=mask_1.sum())
    acetone_ppm[mask_2] = np.random.lognormal(mean=np.log(1.9), sigma=0.6, size=mask_2.sum())

    glucose[mask_other]     = np.random.normal(5.6, 0.8, mask_other.sum())
    insulin[mask_other]     = np.random.normal(15,  8,  mask_other.sum())
    acetone_ppm[mask_other] = np.random.lognormal(mean=np.log(1.2), sigma=0.5, size=mask_other.sum())

    # Hypoglykemická skupina (~20 %)
    # Fyziologická motivace:
    #   - T1D pacienti: předávkování inzulinem (příliš vysoká dávka, vynechané jídlo)
    #   - Zdraví jedinci: extrémní hladovění, nadměrný sport bez doplnění sacharidů
    n_hypo_target = int(n_samples * 0.29)
    idx_t1d   = np.where(mask_1)[0]
    idx_zdrav = np.where(mask_0)[0]
    n_hypo_t1d   = min(int(n_hypo_target * 0.60), len(idx_t1d))
    n_hypo_zdrav = n_hypo_target - n_hypo_t1d

    hypo_from_t1d   = np.random.choice(idx_t1d,   size=n_hypo_t1d,   replace=False)
    hypo_from_zdrav = np.random.choice(idx_zdrav,  size=n_hypo_zdrav, replace=False)
    hypo_idx = np.concatenate([hypo_from_t1d, hypo_from_zdrav])

    glucose[hypo_idx] = np.random.uniform(1.5, 3.3, len(hypo_idx))  # [mmol/L]

    # Inzulin: u T1D hypo je inzulin vysoký (předávkování), u zdravých nízký (hladovění)
    insulin[hypo_from_t1d]   = np.random.normal(80, 20,  len(hypo_from_t1d))
    insulin[hypo_from_zdrav] = np.random.normal(3,  1.5, len(hypo_from_zdrav))

    # Aceton při hypoglykémii - nízký 
    acetone_ppm[hypo_idx] = np.random.lognormal(mean=np.log(0.5), sigma=0.3, size=len(hypo_idx))

    hypo_mask = np.zeros(n_samples, dtype=bool)
    hypo_mask[hypo_idx] = True

    # Hyperglykemická skupina (~20 %)
    # Lehká hyperglykémie (~30 % hyper třídy):
    # Středně těžká hyperglykémie (~40 %):
    # Těžká DKA (~30 %):

    n_hyper_target = int(n_samples * 0.25)
    idx_t1d_avail = np.where(mask_1 & ~hypo_mask)[0]
    idx_t2d_avail = np.where(mask_2 & ~hypo_mask)[0]
    n_hyper_t1d = min(int(n_hyper_target * 0.55), len(idx_t1d_avail))
    n_hyper_t2d = min(n_hyper_target - n_hyper_t1d, len(idx_t2d_avail))

    hyper_from_t1d = np.random.choice(idx_t1d_avail, size=n_hyper_t1d, replace=False)
    hyper_from_t2d = np.random.choice(idx_t2d_avail, size=n_hyper_t2d, replace=False)
    hyper_idx = np.concatenate([hyper_from_t1d, hyper_from_t2d])

    # Rozdělení do tří podskupin (lehká / středně / těžká) — pro každý typ pacienta
    def _split_severity(idx_array, p_mild=0.30, p_moderate=0.40):
        """Pomocná funkce: Náhodně rozdělí pole indexů do 3 vahových segmentů."""
        n = len(idx_array)
        n_mild     = int(n * p_mild)
        n_moderate = int(n * p_moderate)
        shuffled = np.random.permutation(idx_array)
        return shuffled[:n_mild], shuffled[n_mild:n_mild+n_moderate], shuffled[n_mild+n_moderate:]

    t1d_mild, t1d_mod, t1d_severe = _split_severity(hyper_from_t1d)
    t2d_mild, t2d_mod, t2d_severe = _split_severity(hyper_from_t2d)

    # Glukóza [mmol/L]
    
    # Lehká: 10–14 mmol/L
    glucose[t1d_mild]   = np.random.uniform(10.0, 14.0, len(t1d_mild))
    glucose[t2d_mild]   = np.random.uniform(10.0, 14.0, len(t2d_mild))
    # Středně těžká: 14–22 mmol/L
    glucose[t1d_mod]    = np.random.uniform(14.0, 22.0, len(t1d_mod))
    glucose[t2d_mod]    = np.random.uniform(14.0, 22.0, len(t2d_mod))
    # Těžká DKA: 22–30 mmol/L (T1D) / 22–25 mmol/L (T2D)
    glucose[t1d_severe] = np.random.uniform(22.0, 30.0, len(t1d_severe))
    glucose[t2d_severe] = np.random.uniform(22.0, 25.0, len(t2d_severe))

    # Inzulin
    insulin[t1d_mild]   = np.random.normal(50, 10, len(t1d_mild))   # bere inzulín
    insulin[t2d_mild]   = np.random.normal(45, 10, len(t2d_mild))   # bere inzulín
    insulin[t1d_mod]    = np.random.normal(15, 8,  len(t1d_mod))    # částečný nedostatek
    insulin[t2d_mod]    = np.random.normal(20, 10, len(t2d_mod))
    insulin[t1d_severe] = np.random.normal(2,  1.5, len(t1d_severe)) # klasická DKA
    insulin[t2d_severe] = np.random.normal(8,  5,   len(t2d_severe))

    # Aceton (ppm)
    # Lehká
    acetone_ppm[t1d_mild]   = np.random.lognormal(mean=np.log(8),   sigma=0.6, size=len(t1d_mild))
    acetone_ppm[t2d_mild]   = np.random.lognormal(mean=np.log(6),   sigma=0.5, size=len(t2d_mild))
    # Středně
    acetone_ppm[t1d_mod]    = np.random.lognormal(mean=np.log(30),  sigma=0.9, size=len(t1d_mod))
    acetone_ppm[t2d_mod]    = np.random.lognormal(mean=np.log(12),  sigma=0.8, size=len(t2d_mod))
    # Těžká DKA
    acetone_ppm[t1d_severe] = np.random.lognormal(mean=np.log(120), sigma=1.0, size=len(t1d_severe))
    acetone_ppm[t2d_severe] = np.random.lognormal(mean=np.log(25),  sigma=0.8, size=len(t2d_severe))

    hyper_mask = np.zeros(n_samples, dtype=bool)
    hyper_mask[hyper_idx] = True

    # Komplexní klinické stavy 
    available = ~hypo_mask & ~hyper_mask

    # Hyperinzulinemický hypoglykemický clamp [mmol/L]
    clamp_mask = (df['disease'].isin([1, 2])) & (np.random.rand(n_samples) < 0.04) & available
    insulin[clamp_mask]     = np.random.normal(100, 20, clamp_mask.sum())
    glucose[clamp_mask]     = np.random.normal(2.5, 0.55, clamp_mask.sum())   # ~2.5 mmol/L
    acetone_ppm[clamp_mask] = np.clip(glucose[clamp_mask] / 5.5, 0.1, 1.0)    # Přepočteno pro mmol/L

    # Euglykemická DKA [mmol/L]
    eugly_dka_mask = (df['disease'].isin([1, 2])) & (np.random.rand(n_samples) < 0.03) & (~clamp_mask) & available
    glucose[eugly_dka_mask]     = np.random.normal(8.3, 1.7, eugly_dka_mask.sum())
    acetone_ppm[eugly_dka_mask] = np.random.lognormal(mean=np.log(15), sigma=0.8, size=eugly_dka_mask.sum())

    # Klasická DKA u T1D [mmol/L]
    dka_mask = (df['disease'] == 1) & (np.random.rand(n_samples) < 0.05) & (~clamp_mask) & (~eugly_dka_mask) & available
    glucose[dka_mask]     = np.random.normal(22.2, 5.5, dka_mask.sum())
    acetone_ppm[dka_mask] = np.random.lognormal(mean=np.log(150), sigma=1.5, size=dka_mask.sum())

    # Modifikátory životního stylu na aceton
    bmi_factor  = np.clip(np.exp(-0.05 * (df['bmi'] - 25)), 0.2, 1.5)
    sports_mask = (df['sports'] >= 2)

    # Nízkosacharidové/keto diety
    keto_mask   = (df['diet'].isin([1, 2, 3])) & (~clamp_mask) & (~hypo_mask) & (~hyper_mask)
    keto_kids   = keto_mask & (df['age'] < 18)
    keto_adults = keto_mask & (df['age'] >= 18)
    acetone_ppm[keto_adults] = np.random.uniform(4,   40,  keto_adults.sum()) * bmi_factor[keto_adults]
    acetone_ppm[keto_kids]   = np.random.uniform(40, 360,  keto_kids.sum())   * bmi_factor[keto_kids]

    # Vliv přísného hladovění (fasting)
    fasting_mask = (df['fasting'] == 1) & (~clamp_mask) & (~keto_mask) & (~hypo_mask) & (~hyper_mask)
    acetone_ppm[fasting_mask] += np.random.uniform(10, 160, fasting_mask.sum()) * bmi_factor[fasting_mask]

    # Najedení 
    lastmeal_mask = (df['lastmeal'].isin([0, 1])) & (~dka_mask) & (~eugly_dka_mask) & (~hypo_mask) & (~hyper_mask)
    acetone_ppm[lastmeal_mask] = np.random.normal(1.0, 0.3, lastmeal_mask.sum())

    acetone_ppm[sports_mask] *= 2.0

    # Stres zvyšuje glukózu (adrenalin/kortizol) i aceton (zrychlený metabolismus tuků)
    glucose     += df['stress'].values * 0.11
    acetone_ppm += df['stress'].values * np.where(df['disease'] == 0, 2, 8)

    # Finální oříznutí cílových hodnot
    df['glucose'] = np.clip(np.round(glucose, 1), 1.1, 70.0)

    # Inzulin: binární (léčba inzulinem Ano/Ne)
    is_insulin_dependent = (df['disease'] == 1) | ((df['disease'] == 2) & (insulin > 40)) | (df['disease'] == 3)
    is_insulin_dependent = is_insulin_dependent | (hypo_mask & mask_1)
    df['insulin'] = np.where(is_insulin_dependent, 1, 0)

    df['acetone_ppm'] = np.clip(np.round(acetone_ppm, 3), 0.1, 1250.0)

    # Ethanol
    ethanol_ppm = np.zeros(n_samples)
    ethanol_ppm[mask_0]    = np.random.normal(0.40, 0.15, mask_0.sum())
    diabetic_mask = df['disease'].isin([1, 2])
    ethanol_ppm[diabetic_mask] = np.random.normal(2.65, 0.8, diabetic_mask.sum())

    exog_mask = (np.random.rand(n_samples) < 0.20) & (df['age'].values >= 18)
    ethanol_ppm[exog_mask] += np.random.lognormal(mean=np.log(400), sigma=0.9, size=exog_mask.sum())
    df['ethanol_ppm'] = np.clip(np.round(ethanol_ppm, 3), 0.05, 5000.0)

    # Fyzikální dynamika dechu
    maneuver = np.random.choice([0, 1], p=[0.5, 0.5], size=n_samples)

    flow = np.zeros(n_samples)
    flow[maneuver == 0] = np.random.normal(6, 1.5, (maneuver == 0).sum())
    gender_mult = np.where(df['gender'] == 0, 1.2, 1.0)
    height_mult = df['height'] / 170.0
    flow[maneuver == 1] = np.random.normal(180, 40, (maneuver == 1).sum()) * gender_mult[maneuver == 1] * height_mult[maneuver == 1]
    flow[(maneuver == 1) & sports_mask] = np.random.normal(140, 30, ((maneuver == 1) & sports_mask).sum())
    df['flow_slm'] = np.clip(np.round(flow, 1), 3.0, 350.0)

    temp = np.random.normal(33, 0.8, n_samples)
    temp[sports_mask] += np.random.normal(1.5, 0.4, sports_mask.sum())
    df['temperature'] = np.clip(np.round(temp, 1), 31.0, 36.5)

    df['humidity'] = np.clip(np.round(np.random.normal(92, 5, n_samples), 1), 80, 100)

    pressure = np.random.normal(990.0, 8.0, n_samples)
    df['pressure'] = np.clip(np.round(pressure, 2), 950.0, 1030.0)

    # Odezva Senzorů
    # Etanol: Rs/R0
    ethanol_Rs_R0  = 60.84 * (df['ethanol_ppm'] ** -0.719)
    ethanol_Rs_R0 += (df['humidity'] - 92) * -0.02 + np.random.normal(0, 0.5, n_samples)
    df['ethanol_Rs_R0'] = np.clip(np.round(ethanol_Rs_R0, 3), 0.1, None)

    # Napětí senzoru
    baseline_noise = np.random.normal(0, 8, n_samples)
    acetone_baseline_mV = (
        -295.0
        + (df['temperature'] - 33) * 4.5
        + (df['humidity'] - 92) * 1.5
        - (df['flow_slm'] - 6) * 0.2
        + baseline_noise
    )
    df['acetone_baseline_mV'] = np.round(acetone_baseline_mV, 2)

    # Diferenční napětí
    raw_diff    = 38.49 * (df['acetone_ppm'] ** 0.381)
    flow_penalty = np.clip(1.0 - (df['flow_slm'] - 6) / 1000.0, 0.6, 1.0)
    hum_penalty  = np.clip(1.0 - (df['humidity'] - 92) / 100.0, 0.8, 1.2)
    actual_diff  = raw_diff * flow_penalty * hum_penalty * np.random.normal(1.0, 0.04, n_samples)
    df['acetone_diff_mV'] = np.round(actual_diff, 2)

    # Peak
    df['acetone_peak_mV'] = np.round(df['acetone_baseline_mV'] + df['acetone_diff_mV'], 2)

    # Finální extrakce předepsaných sloupců
    cols = ['id', 'timestamp', 'temperature', 'humidity', 'pressure', 'flow_slm',
            'age', 'weight', 'height', 'disease', 'insulin', 'lastmeal', 'foodtype',
            'diet', 'sports', 'smoking', 'glucose', 'fasting', 'gender', 'stress',
            'bmi', 'acetone_ppm', 'ethanol_ppm',
            'acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV', 'ethanol_Rs_R0']

    return df[cols]


if __name__ == "__main__":
    import os
    print("Spouštím generátor syntetických dat.\n")
    df_result = generate_synthetic_data(50000)

    os.makedirs(os.path.dirname(os.path.abspath(__file__)), exist_ok=True)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Synthetic_dataset.csv")

    df_result.to_csv(out_path, index=False)

    print(f"Byl vytvořen dataset: {out_path}")
    print(f"Počet záznamů: {len(df_result)}")
    print(f"Sloupce sady: {list(df_result.columns)}\n")

    print(df_result.groupby('disease')[['age', 'bmi', 'glucose', 'acetone_ppm']].mean().round(2))

    hypo_m  = df_result['glucose'] < 3.3
    hyper_m = df_result['glucose'] > 10.0
    opil_m  = (df_result['ethanol_ppm'] >= 50) & ~hypo_m & ~hyper_m
    norma_m = ~hypo_m & ~hyper_m & ~opil_m
    n = len(df_result)

    print("\nRozložení tříd)")
    print(f"0 (Norma):         {norma_m.sum():5d} ({norma_m.sum()/n*100:.1f}%)  → cíl ~40%")
    print(f"1 (Hypoglykémie):  {hypo_m.sum():5d} ({hypo_m.sum()/n*100:.1f}%)  → cíl ~25%")
    print(f"2 (Hyperglykémie): {hyper_m.sum():5d} ({hyper_m.sum()/n*100:.1f}%)  → cíl ~25%")
    print(f"3 (Opilost):       {opil_m.sum():5d} ({opil_m.sum()/n*100:.1f}%)  → cíl ~10%")

    print("\nExtrémní stavy T1D (Glukóza > 16.6 mmol/L):")
    dka_df = df_result[(df_result['disease'] == 1) & (df_result['glucose'] > 16.6)]
    print(f"Nalezeno případů: {len(dka_df)}. Průměrný aceton: {dka_df['acetone_ppm'].mean():.2f} ppm")

    print("\n(Glukóza < 3.3 mmol/L):")
    h_df = df_result[df_result['glucose'] < 3.3]
    print(f"Nalezeno případů: {len(h_df)}. Průměrná glukóza: {h_df['glucose'].mean():.2f} mmol/L")
    print(f"T1D podíl: {(h_df['disease']==1).sum()} / {len(h_df)}")

    print("\n(Ethanol >= 50 ppm, glukóza v normě 3.3–10.0 mmol/L):")
    o_df = df_result[(df_result['ethanol_ppm'] >= 50) & (df_result['glucose'].between(3.3, 10.0))]
    print(f"Nalezeno případů: {len(o_df)}. Průměrný ethanol: {o_df['ethanol_ppm'].mean():.1f} ppm")