"""
Anomaly_detection_Optuna.py
==========================
Automatická optimalizace hyperparametrů Isolation Forest pomocí Optuna.
"""

import os
import json
import warnings
import joblib
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import mlflow
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import optuna
from optuna.samplers import TPESampler

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '3_results')
os.makedirs(RESULTS_DIR, exist_ok=True)
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

N_TRIALS    = 60
RANDOM_SEED = 42
SILHOUETTE_SAMPLE = 5000

plt.rcParams.update({
    'figure.dpi':        150,
    'savefig.dpi':       300,
    'savefig.bbox':      'tight',
    'font.family':       'DejaVu Sans',
    'font.size':         11,
    'axes.titlesize':    13,
    'axes.labelsize':    11,
    'legend.fontsize':   10,
    'xtick.labelsize':   10,
    'ytick.labelsize':   10,
    'axes.spines.top':   False,
    'axes.spines.right': False,
    'axes.grid':         True,
    'grid.alpha':        0.35,
    'grid.linestyle':    '--',
})

def save(fig, filename):
    """
    Uloží vygenerovaný graf na disk a uzavře figure.
    - fig: Objekt grafu (matplotlib.figure.Figure)
    - filename: Název výstupního souboru (str)
    """
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 3_results/{filename}")

# NAČTENÍ A PŘÍPRAVA DAT

print("\nNačítám a připravuji data")

df = pd.read_csv(CSV_PATH)

# Odstranění cílových a identifikačních sloupců
DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm', 'disease']
X = df.drop(columns=DROP_COLS).copy()
X_filled = X.fillna(X.mean())

# Škálování dat
scaler   = StandardScaler()
X_scaled = scaler.fit_transform(X_filled)

# Subvzorek pro silhouette score (výpočetní optimalizace)
rng = np.random.default_rng(RANDOM_SEED)
sil_idx = rng.choice(len(X_scaled), min(SILHOUETTE_SAMPLE, len(X_scaled)), replace=False)
X_sil   = X_scaled[sil_idx]

# OPTUNA - DEFINICE OBJECTIVE

def objective(trial: optuna.Trial) -> float:
    """
    Účelová funkce pro Optunu. Trénuje model a vrací záporné Silhouette Score.
    - trial: Aktuální zkušební krok Optuny
    - vrací float: Záporné Silhouette Score (pro minimalizaci v Optuně)
    """

    contamination = trial.suggest_float('contamination', 0.005, 0.10)
    n_estimators  = trial.suggest_int('n_estimators', 100, 600)
    max_samples   = trial.suggest_categorical('max_samples', [64, 128, 256, 512, 'auto'])
    max_features  = trial.suggest_float('max_features', 0.5, 1.0)

    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        max_samples=max_samples,
        max_features=max_features,
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )
    model.fit(X_scaled)
    labels_sil = model.predict(X_sil)   # 1 nebo -1

    # Ošetření případu, kdy model označí vše jako jednu třídu
    if len(np.unique(labels_sil)) < 2:
        return 0.0   # penalizace - model neoznačil žádnou anomálii (nebo vše)

    score = silhouette_score(X_sil, labels_sil, metric='euclidean', sample_size=None)
    return -float(score)   # minimalizujeme zápornou hodnotu -> maximalizujeme silhouette

# SPUŠTĚNÍ OPTIMALIZACE

optuna.logging.set_verbosity(optuna.logging.WARNING)

db_path = os.path.join(RESULTS_DIR, 'optuna_if_study.db')
study   = optuna.create_study(
    study_name  = 'isolation_forest_glucose',
    direction   = 'minimize',
    sampler     = TPESampler(seed=RANDOM_SEED),
    storage     = f'sqlite:///{db_path}',
    load_if_exists=True,
)

def print_callback(study, trial):
    """
    Callback pro průběžný výpis výsledků do konzole.
    - study: Aktuální Optuna study
    - trial: Aktuální trial
    """

    if (trial.number + 1) % 10 == 0 or trial.number == 0:
        best_sil = -study.best_value

study.optimize(objective, n_trials=N_TRIALS, callbacks=[print_callback])

best_trial = study.best_trial
best_sil   = -best_trial.value

for k, v in best_trial.params.items():
    print(f"       {k}: {v}")

# TRÉNINK FINÁLNÍHO MODELU

print("\nTrénuji finální model s nejlepšími parametry")

best_params = {
    'random_state': RANDOM_SEED,
    'n_jobs':       -1,
    **best_trial.params,
}

# Uložení nejlepších parametrů
params_path = os.path.join(RESULTS_DIR, 'best_params_if_optuna.json')
with open(params_path, 'w', encoding='utf-8') as f:
    json.dump(best_trial.params, f, indent=2, ensure_ascii=False)

mlflow.set_experiment('3_IsolationForest_Optuna')

with mlflow.start_run():
    mlflow.log_params({k: v for k, v in best_params.items()
                       if k not in ('random_state', 'n_jobs')})
    mlflow.log_param('n_optuna_trials', N_TRIALS)
    mlflow.log_metric('best_silhouette', round(best_sil, 4))

    # Trénink s nejlepšími parametry
    iso_forest = IsolationForest(**best_params)
    iso_forest.fit(X_scaled)

    joblib.dump(iso_forest, os.path.join(RESULTS_DIR, 'model_isolation_forest_optuna.pkl'))

    predictions    = iso_forest.predict(X_scaled)
    anomaly_scores = iso_forest.decision_function(X_scaled)

    df['anomaly_score'] = anomaly_scores
    df['is_anomaly']    = predictions == -1

    num_anomalies = df['is_anomaly'].sum()
    pct_anomalies = num_anomalies / len(df) * 100
    threshold     = anomaly_scores[df['is_anomaly']].max()

    mlflow.log_metric('n_anomalies',   int(num_anomalies))
    mlflow.log_metric('pct_anomalies', round(pct_anomalies, 2))

# VIZUALIZACE VÝSLEDKŮ OPTIMALIZACE

print("\nGeneruji grafy")

# Průběh Silhouette Score v průběhu optimalizace 
trials_df = study.trials_dataframe()
trials_df = trials_df[trials_df['state'] == 'COMPLETE'].copy()
trials_df['silhouette']   = -trials_df['value']
trials_df['best_so_far']  = trials_df['silhouette'].cummax()

fig, ax = plt.subplots(figsize=(12, 5))
ax.scatter(trials_df['number'], trials_df['silhouette'],
           alpha=0.45, s=15, color='#1565C0', label='Silhouette trialu')
ax.plot(trials_df['number'], trials_df['best_so_far'],
        color='#E53935', linewidth=2, label='Nejlepší dosud')
ax.axhline(trials_df['best_so_far'].iloc[-1], color='gray', linestyle=':', linewidth=1.2)
ax.set_xlabel('Číslo trialu')
ax.set_ylabel('Silhouette Score')
ax.legend()
save(fig, '08_optuna_pruběh.png')

# Důležitost hyperparametrů
try:
    importances = optuna.importance.get_param_importances(study)
    imp_series  = pd.Series(importances).sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(imp_series.index, imp_series.values, color='#1565C0', edgecolor='white', alpha=0.85)
    ax.set_xlabel('Relativní důležitost hyperparametru')
    save(fig, '09_optuna_param_importance.png')
except Exception:
    print("  ⚠  Graf 09 přeskočen – nedostatek dat pro analýzu důležitosti.")

# PCA projekce finálního (Optuna) modelu
pca   = PCA(n_components=2, random_state=RANDOM_SEED)
X_pca = pca.fit_transform(X_scaled)
var_explained = pca.explained_variance_ratio_ * 100

fig, ax = plt.subplots(figsize=(11, 8))
ax.scatter(X_pca[predictions == 1, 0],  X_pca[predictions == 1, 1],
           c='#90A4AE', alpha=0.35, s=12, label=f'Normální ({(predictions==1).sum():,})')
ax.scatter(X_pca[predictions == -1, 0], X_pca[predictions == -1, 1],
           c='#E53935', alpha=0.85, s=35, edgecolors='#B71C1C', linewidths=0.5,
           label=f'Anomálie ({num_anomalies:,})')
ax.set_xlabel(f'PCA 1 ({var_explained[0]:.1f} % variance)')
ax.set_ylabel(f'PCA 2 ({var_explained[1]:.1f} % variance)')
ax.legend(fontsize=10)
plt.tight_layout()
save(fig, '10_optuna_pca_anomalie.png')

