"""
Anomaly_detection.py
=======================
Detekce anomálií pomocí Isolation Forest.
"""

import os
import warnings
import joblib
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import mlflow
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Patch

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '3_results')
os.makedirs(RESULTS_DIR, exist_ok=True)
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

# Pásma glukózy pro vizualizace (klinické referenční hodnoty)
GLUCOSE_BANDS = [
    (0.0,  3.3,  '#F44336', 'Hypoglykémie (< 3.3)'),
    (3.3,  6.3,  '#4CAF50', 'Norma (3.3–6.3)'),
    (6.3, 10.0,  '#FF9800', 'Lehká hyperglykémie (6.3–10.0)'),
    (10.0, 70.0, '#B71C1C', 'Těžká hyperglykémie (> 10.0)'),
]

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
    - fig: Objekt grafu
    - filename: Název výstupního souboru
    """
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 3_results/{filename}")

# NAČTENÍ A PŘÍPRAVA DAT

print("\nNačítám a připravuji data")
df = pd.read_csv(CSV_PATH)

# Odstranění cílových labelů, model je čistě unsupervised
DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm', 'disease']
X = df.drop(columns=DROP_COLS).copy()
X_filled = X.fillna(X.mean())

scaler   = StandardScaler()
X_scaled = scaler.fit_transform(X_filled)

# ISOLATION FOREST

print("\nTrénuji Isolation Forest")

# Aplikace parametrů z Optuny
IF_PARAMS = {
    'n_estimators':  505,
    'contamination': 0.005013767650445724, 
    'max_samples':   512,
    'max_features':  0.7632187279123986,
    'random_state':  42,
    'n_jobs':        -1,
}

mlflow.set_experiment('3_IsolationForest')

with mlflow.start_run():
    mlflow.log_params(IF_PARAMS)

    # Trénink IF modelu
    iso_forest = IsolationForest(**IF_PARAMS)
    iso_forest.fit(X_scaled)

    joblib.dump(iso_forest, os.path.join(RESULTS_DIR, 'model_isolation_forest.pkl'))
    joblib.dump(scaler,     os.path.join(RESULTS_DIR, 'scaler_isolation_forest.pkl'))

    # Inference na celém datasetu
    predictions    = iso_forest.predict(X_scaled)
    anomaly_scores = iso_forest.decision_function(X_scaled)

    df['anomaly_score'] = anomaly_scores
    df['is_anomaly']    = predictions == -1

    # Agregace výsledků
    num_anomalies  = df['is_anomaly'].sum()
    pct_anomalies  = num_anomalies / len(df) * 100
    score_mean_all = anomaly_scores.mean()
    score_mean_anom = anomaly_scores[df['is_anomaly']].mean()

    mlflow.log_metric('n_anomalies',       int(num_anomalies))
    mlflow.log_metric('pct_anomalies',     round(pct_anomalies, 2))
    mlflow.log_metric('mean_score_all',    round(float(score_mean_all), 4))
    mlflow.log_metric('mean_score_anom',   round(float(score_mean_anom), 4))

# VÝSTUPNÍ GRAFY

print("\nGeneruji grafy")

# PCA pro vizualizaci ve 2D prostoru
pca   = PCA(n_components=2, random_state=42)
X_pca = pca.fit_transform(X_scaled)
var_explained = pca.explained_variance_ratio_ * 100

fig, ax = plt.subplots(figsize=(11, 8))
ax.scatter(X_pca[predictions == 1, 0], X_pca[predictions == 1, 1],
           c='#90A4AE', alpha=0.35, s=12, label=f'Normální ({(predictions==1).sum():,})')
ax.scatter(X_pca[predictions == -1, 0], X_pca[predictions == -1, 1],
           c='#E53935', alpha=0.85, s=35, edgecolors='#B71C1C', linewidths=0.5,
           label=f'Anomálie ({num_anomalies:,})')
ax.set_xlabel(f'PCA 1 ({var_explained[0]:.1f} % variance)')
ax.set_ylabel(f'PCA 2 ({var_explained[1]:.1f} % variance)')
ax.legend(fontsize=10)
plt.tight_layout()
save(fig, '01_pca_anomalie.png')

# Histogram anomaly score – rozdělení skóre přes celý dataset
threshold = anomaly_scores[predictions == -1].max()

fig, ax = plt.subplots(figsize=(11, 5))
ax.hist(anomaly_scores[predictions == 1],  bins=80, color='#90A4AE', alpha=0.75,
        label='Normální vzorky', edgecolor='white')
ax.hist(anomaly_scores[predictions == -1], bins=40, color='#E53935', alpha=0.85,
        label='Anomálie', edgecolor='white')
ax.axvline(threshold, color='black', linestyle='--', linewidth=1.5,
           label=f'Práh detekce ({threshold:.4f})')
ax.set_xlabel('Anomaly score (decision function)')
ax.set_ylabel('Počet vzorků')
ax.legend(fontsize=9)
plt.tight_layout()
save(fig, '02_histogram_score.png')

# Anomaly score vs. glukóza (scatter)
fig, ax = plt.subplots(figsize=(12, 6))
sc_norm = ax.scatter(df.loc[~df['is_anomaly'], 'glucose'],
                     df.loc[~df['is_anomaly'], 'anomaly_score'],
                     c='#90A4AE', alpha=0.25, s=8, label='Normální')
sc_anom = ax.scatter(df.loc[df['is_anomaly'], 'glucose'],
                     df.loc[df['is_anomaly'], 'anomaly_score'],
                     c='#E53935', alpha=0.8, s=25, edgecolors='#B71C1C', linewidths=0.4,
                     label='Anomálie')
for lo, hi, color, _ in GLUCOSE_BANDS:
    ax.axvspan(lo, hi, alpha=0.06, color=color)
ax.axhline(threshold, color='black', linestyle='--', linewidth=1.2,
           label=f'Práh detekce ({threshold:.4f})')
ax.set_xlabel('Glukóza [mmol/l]')
ax.set_ylabel('Anomaly score')
ax.legend(fontsize=9)
plt.tight_layout()
save(fig, '03_score_vs_glukoza.png')

# Podíl anomálií podle klinického pásma glukózy
pasmo_labels = ['Hypo\n(< 3.3)', 'Norma\n(3.3–6.3)', 'Lehká hyper\n(6.3–10.0)', 'Těžká hyper\n(> 10.0)']
pasmo_colors = ['#F44336', '#4CAF50', '#FF9800', '#B71C1C']
bins_p = [0, 3.3, 6.3, 10.0, 70]

df['pasmo'] = pd.cut(df['glucose'], bins=bins_p, labels=pasmo_labels)
pasmo_total = df.groupby('pasmo', observed=True).size()
pasmo_anom  = df[df['is_anomaly']].groupby('pasmo', observed=True).size().reindex(pasmo_total.index, fill_value=0)
pasmo_pct   = (pasmo_anom / pasmo_total * 100).fillna(0)

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

ax = axes[0]
bars = ax.bar(pasmo_labels, pasmo_anom.values, color=pasmo_colors, edgecolor='white')
for bar, val in zip(bars, pasmo_anom.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
            str(val), ha='center', va='bottom', fontsize=9, fontweight='bold')
ax.set_ylabel('Počet anomálií')
ax.set_xlabel('Klinické pásmo glukózy')

ax = axes[1]
bars2 = ax.bar(pasmo_labels, pasmo_pct.values, color=pasmo_colors, edgecolor='white')
for bar, val in zip(bars2, pasmo_pct.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
            f'{val:.1f} %', ha='center', va='bottom', fontsize=9, fontweight='bold')
ax.set_ylabel('Podíl anomálií v pásmu [%]')
ax.set_xlabel('Klinické pásmo glukózy')

plt.tight_layout()
save(fig, '04_anomalie_podle_pasma.png')

# Podíl anomálií podle typu onemocnění (disease)
disease_labels = {0: 'Zdravý', 1: 'T1D', 2: 'T2D'}
disease_colors = ['#4CAF50', '#1565C0', '#E65100']

disease_total = df.groupby('disease').size()
disease_anom  = df[df['is_anomaly']].groupby('disease').size().reindex(disease_total.index, fill_value=0)
disease_pct   = (disease_anom / disease_total * 100).fillna(0)
d_labels      = [disease_labels.get(i, str(i)) for i in disease_total.index]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

ax = axes[0]
bars = ax.bar(d_labels, disease_anom.values, color=disease_colors, edgecolor='white')
for bar, val in zip(bars, disease_anom.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
            str(val), ha='center', va='bottom', fontsize=9, fontweight='bold')
ax.set_ylabel('Počet anomálií')
ax.set_xlabel('Typ onemocnění')

ax = axes[1]
bars2 = ax.bar(d_labels, disease_pct.values, color=disease_colors, edgecolor='white')
for bar, val in zip(bars2, disease_pct.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
            f'{val:.1f} %', ha='center', va='bottom', fontsize=9, fontweight='bold')
ax.set_ylabel('Podíl anomálií ve skupině [%]')
ax.set_xlabel('Typ onemocnění')

plt.tight_layout()
save(fig, '05_anomalie_podle_disease.png')

# Boxplot anomaly score podle klinického pásma
fig, ax = plt.subplots(figsize=(12, 6))
pasmo_score_data = [df[df['pasmo'] == p]['anomaly_score'].values for p in pasmo_labels]
bp = ax.boxplot(pasmo_score_data, patch_artist=True, labels=pasmo_labels)
for patch, color in zip(bp['boxes'], pasmo_colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)
ax.axhline(threshold, color='black', linestyle='--', linewidth=1.2,
           label=f'Práh detekce ({threshold:.4f})')
ax.set_ylabel('Anomaly score')
ax.set_xlabel('Klinické pásmo glukózy')
ax.legend(fontsize=9)
plt.tight_layout()
save(fig, '06_score_boxplot_pasma.png')

# Korelační heatmapa anomaly score s vybranými příznaky
corr_cols = ['anomaly_score', 'age', 'bmi', 'glucose', 'insulin',
             'acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV',
             'ethanol_Rs_R0', 'flow_slm', 'temperature', 'humidity', 'stress']
corr_df  = df[corr_cols].corr()[['anomaly_score']].drop('anomaly_score').sort_values('anomaly_score')

fig, ax = plt.subplots(figsize=(6, 8))
colors_bar = ['#E53935' if v < 0 else '#1565C0' for v in corr_df['anomaly_score']]
ax.barh(corr_df.index, corr_df['anomaly_score'], color=colors_bar, edgecolor='white', alpha=0.85)
ax.axvline(0, color='black', linewidth=0.8)
ax.set_xlabel('Pearsonův korelační koeficient s anomaly score')
plt.tight_layout()
save(fig, '07_korelace_se_score.png')
