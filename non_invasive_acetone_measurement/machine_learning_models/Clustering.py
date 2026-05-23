"""
Clustering.py
======================
Algoritmus K-Means pro identifikaci skrytého rizika
"""

import pandas as pd
import numpy as np
import os
import json
import joblib
import mlflow
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '4_1_results')
os.makedirs(RESULTS_DIR, exist_ok=True)

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

N_CLUSTERS  = 3
RANDOM_SEED = 42

FEATURES_RAW = [
    'age', 'weight', 'stress',
    'acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV',
    'ethanol_Rs_R0',   
    'bmi',              
]

plt.rcParams.update({
    'figure.dpi':        150,
    'savefig.dpi':       300,
    'savefig.bbox':      'tight',
    'font.family':       'DejaVu Sans',
    'font.size':         11,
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
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 4_1_results/{filename}")

# PŘÍPRAVA DAT

print("Načítám data pro K-Means shlukování")
df = pd.read_csv(CSV_PATH)

# VYVÁŽENÍ DATASETU (UNDERSAMPLE)

from sklearn.utils import resample

df_sick    = df[df['disease'] > 0]
df_healthy = df[df['disease'] == 0]

n_healthy  = len(df_healthy)
n_target   = min(len(df_sick), n_healthy * 2)

df_sick_down  = resample(df_sick, n_samples=n_target, random_state=RANDOM_SEED)
df_balanced   = pd.concat([df_sick_down, df_healthy]).reset_index(drop=True)

X_raw = df_balanced[FEATURES_RAW].copy()
train_means_clust = X_raw.mean()
X_raw = X_raw.fillna(train_means_clust)

joblib.dump(train_means_clust, os.path.join(RESULTS_DIR, 'train_means_clust.pkl'))
print(f"Uloženo: 4_results/train_means_clust.pkl")

# Feature engineering
X_raw['log_ethanol_Rs_R0'] = np.log1p(X_raw['ethanol_Rs_R0'])
X_raw['metabolic_load']    = X_raw['bmi'] * X_raw['stress']                     # T2 profil
X_raw['ketosis_indicator'] = np.log1p(X_raw['acetone_diff_mV'].clip(lower=0))   # T1 profil

X_raw = X_raw.drop(columns=['ethanol_Rs_R0', 'bmi'])

FEATURES = list(X_raw.columns)

# NORMALIZACE

print("\nNormalizuji data (StandardScaler)...")
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_raw)

# K-MEANS SHLUKOVÁNÍ + MLFLOW

print(f"\nSpouštím K-Means (K={N_CLUSTERS}) a MLflow trackování...")
mlflow.set_experiment('4_Clustering')

with mlflow.start_run():
    mlflow.log_param('n_clusters',       N_CLUSTERS)
    mlflow.log_param('n_features',       len(FEATURES))
    mlflow.log_param('n_init',           10)
    mlflow.log_param('random_seed',      RANDOM_SEED)
    mlflow.log_param('undersample',      True)
    mlflow.log_param('n_train_samples',  len(df_balanced))

    kmeans = KMeans(n_clusters=N_CLUSTERS, random_state=RANDOM_SEED, n_init=10)
    kmeans.fit(X_scaled)

    X_full_raw    = df[FEATURES_RAW].copy().fillna(train_means_clust)
    X_full_raw['log_ethanol_Rs_R0'] = np.log1p(X_full_raw['ethanol_Rs_R0'])
    X_full_raw['metabolic_load']    = X_full_raw['bmi'] * X_full_raw['stress']
    X_full_raw['ketosis_indicator'] = np.log1p(X_full_raw['acetone_diff_mV'].clip(lower=0))
    X_full_raw = X_full_raw.drop(columns=['ethanol_Rs_R0', 'bmi'])
    X_full_scaled = scaler.transform(X_full_raw)

    df['cluster'] = kmeans.predict(X_full_scaled)
    df['log_ethanol_Rs_R0'] = X_full_raw['log_ethanol_Rs_R0'].values
    df['metabolic_load']    = X_full_raw['metabolic_load'].values
    df['ketosis_indicator'] = X_full_raw['ketosis_indicator'].values

    joblib.dump(kmeans,  os.path.join(RESULTS_DIR, 'kmeans_model.pkl'))
    joblib.dump(scaler,  os.path.join(RESULTS_DIR, 'scaler.pkl'))

    # DYNAMICKÉ MAPOVÁNÍ SHLUKŮ PODLE ACETONOVÉHO PROFILU

    cluster_means = df.groupby('cluster')[FEATURES].mean()
    
    t1_cluster_id = cluster_means['ketosis_indicator'].idxmax()
    t2_cluster_id = cluster_means['metabolic_load'].idxmax()
    
    if t1_cluster_id == t2_cluster_id:
        t2_cluster_id = cluster_means['metabolic_load'].drop(t1_cluster_id).idxmax()
        
    healthy_cluster_id = [i for i in range(N_CLUSTERS) if i not in [t1_cluster_id, t2_cluster_id]][0]

    # Externí validace přes glukózu (ne pro identifikaci)
    cluster_glucose_mean = df.groupby('cluster')['glucose'].mean()

    cluster_map = {
        int(t1_cluster_id): 'Riziko T1',
        int(t2_cluster_id): 'Riziko T2',
        int(healthy_cluster_id): 'Zdravý'
    }
    joblib.dump(cluster_map, os.path.join(RESULTS_DIR, 'cluster_map.pkl'))

    def map_risk(c_id):
        return cluster_map.get(c_id, 'Neznámý')

    df['predicted_risk'] = df['cluster'].apply(map_risk)

    sil = silhouette_score(X_full_scaled, df['cluster'], sample_size=min(5000, len(X_full_scaled)), random_state=RANDOM_SEED)
    dbi = davies_bouldin_score(X_full_scaled, df['cluster'])
    chi = calinski_harabasz_score(X_full_scaled, df['cluster'])

    mlflow.log_metric('silhouette_score',     sil)
    mlflow.log_metric('davies_bouldin_index', dbi)
    mlflow.log_metric('calinski_harabasz',    chi)

    print(f"\n  Metriky shlukovaní:")
    print(f"    Silhouette Score:        {sil:.4f}  (vyšší = lépe oddělené shluky)")
    print(f"    Davies-Bouldin Index:    {dbi:.4f}  (nižší = lepší)")
    print(f"    Calinski-Harabasz:       {chi:.2f}  (vyšší = lepší)")
    print(f"\n  Validace přes glukózu (externí):")
    print(f"    Zdravý shluk:    {cluster_glucose_mean[healthy_cluster_id]:.2f} mmol/l")
    print(f"    Riziko T1 shluk: {cluster_glucose_mean[t1_cluster_id]:.2f} mmol/l")
    print(f"    Riziko T2 shluk: {cluster_glucose_mean[t2_cluster_id]:.2f} mmol/l")


hidden_risk_t1 = df[(df['disease'] == 0) & (df['predicted_risk'] == 'Riziko T1')].copy()
hidden_risk_t2 = df[(df['disease'] == 0) & (df['predicted_risk'] == 'Riziko T2')].copy()

# Skóre pro T1
t1_centroid = kmeans.cluster_centers_[t1_cluster_id]
dist_all_t1 = np.linalg.norm(X_full_scaled - t1_centroid, axis=1)
max_dist_t1 = np.percentile(dist_all_t1, 95)
hidden_risk_t1['risk_score'] = ((max_dist_t1 - np.linalg.norm(X_full_scaled[hidden_risk_t1.index] - t1_centroid, axis=1)) / max_dist_t1 * 100).clip(0, 100).round(1)

# Skóre pro T2
t2_centroid = kmeans.cluster_centers_[t2_cluster_id]
dist_all_t2 = np.linalg.norm(X_full_scaled - t2_centroid, axis=1)
max_dist_t2 = np.percentile(dist_all_t2, 95)
hidden_risk_t2['risk_score'] = ((max_dist_t2 - np.linalg.norm(X_full_scaled[hidden_risk_t2.index] - t2_centroid, axis=1)) / max_dist_t2 * 100).clip(0, 100).round(1)

def risk_level(score):
    if score >= 75: return 'Vysoké'
    elif score >= 40: return 'Střední'
    else: return 'Nízké'

hidden_risk_t1['risk_level'] = hidden_risk_t1['risk_score'].apply(risk_level)
hidden_risk_t2['risk_level'] = hidden_risk_t2['risk_score'].apply(risk_level)

hidden_risk = pd.concat([hidden_risk_t1, hidden_risk_t2])

print(f"  Celkem pacientů:                     {len(df):6d}")
print(f"  Diagnostikovaných (T1+T2):           {(df['disease']>0).sum():6d}")
print(f"  Zdravých dle průkazu (disease=0):    {(df['disease']==0).sum():6d}")
print(f"  Potenciálně nediag. DM1:             {len(hidden_risk_t1):6d}")
print(f"  Potenciálně nediag. DM2:             {len(hidden_risk_t2):6d}")


df['hidden_risk_flag'] = ((df['disease'] == 0) & (df['predicted_risk'] != 'Zdravý')).astype(int)
output_csv = os.path.join(RESULTS_DIR, 'clustering_results.csv')
df.to_csv(output_csv, index=False)

# VIZUALIZACE

print("\nGeneruji vizualizace...")

# Graf 00: Elbow Method + metriky pro K=2..8
from sklearn.metrics import silhouette_samples

K_RANGE = range(2, 9)
sil_scores_k, dbi_scores_k, chi_scores_k, inertias_k = [], [], [], []

for k in K_RANGE:
    km_tmp = KMeans(n_clusters=k, random_state=RANDOM_SEED, n_init=10)
    labels_tmp = km_tmp.fit_predict(X_full_scaled)
    inertias_k.append(km_tmp.inertia_)
    sil_scores_k.append(silhouette_score(X_full_scaled, labels_tmp,
                                          sample_size=min(5000, len(X_full_scaled)),
                                          random_state=RANDOM_SEED))
    dbi_scores_k.append(davies_bouldin_score(X_full_scaled, labels_tmp))
    chi_scores_k.append(calinski_harabasz_score(X_full_scaled, labels_tmp))

fig, axes = plt.subplots(2, 2, figsize=(13, 9))

# Elbow
ax = axes[0, 0]
ax.plot(list(K_RANGE), inertias_k, 'o-', color='#1565C0', linewidth=2, markersize=6)
ax.axvline(N_CLUSTERS, color='#E53935', linestyle='--', linewidth=1.5, label=f'Zvolen\u00e9 K={N_CLUSTERS}')
ax.set_xlabel('Po\u010det shluk\u016f K')
ax.set_ylabel('WCSS (Inertia)')
ax.legend()

# Silhouette
ax = axes[0, 1]
ax.plot(list(K_RANGE), sil_scores_k, 'o-', color='#2E7D32', linewidth=2, markersize=6)
ax.axvline(N_CLUSTERS, color='#E53935', linestyle='--', linewidth=1.5, label=f'Zvolen\u00e9 K={N_CLUSTERS}')
ax.set_xlabel('Po\u010det shluk\u016f K')
ax.set_ylabel('Silhouette Score')
ax.legend()

# Davies-Bouldin
ax = axes[1, 0]
ax.plot(list(K_RANGE), dbi_scores_k, 'o-', color='#E65100', linewidth=2, markersize=6)
ax.axvline(N_CLUSTERS, color='#E53935', linestyle='--', linewidth=1.5, label=f'Zvolen\u00e9 K={N_CLUSTERS}')
ax.set_xlabel('Po\u010det shluk\u016f K')
ax.set_ylabel('Davies-Bouldin Index')
ax.legend()

# Calinski-Harabasz
ax = axes[1, 1]
ax.plot(list(K_RANGE), chi_scores_k, 'o-', color='#6A1B9A', linewidth=2, markersize=6)
ax.axvline(N_CLUSTERS, color='#E53935', linestyle='--', linewidth=1.5, label=f'Zvolen\u00e9 K={N_CLUSTERS}')
ax.set_xlabel('Po\u010det shluk\u016f K')
ax.set_ylabel('Calinski-Harabasz Index')
ax.legend()

plt.tight_layout()
save(fig, '00_elbow_metriky_K.png')

# Silhouette per-cluster
RISK_PALETTE   = {'Zdravý': '#2E7D32', 'Riziko T1': '#F9A825', 'Riziko T2': '#C62828'}
STATUS_PALETTE = {'Zdravý': '#2E7D32', 'Nemocný': '#C62828'}

sil_samples = silhouette_samples(X_full_scaled, df['cluster'])
df['silhouette'] = sil_samples

fig, ax = plt.subplots(figsize=(10, 6))
y_lower = 0
for i, (label, color) in enumerate(RISK_PALETTE.items()):
    cluster_id = [k for k, v in cluster_map.items() if v == label]
    if not cluster_id:
        continue
    cluster_id = cluster_id[0]
    cluster_sil = sil_samples[df['cluster'] == cluster_id]
    cluster_sil.sort()
    size = len(cluster_sil)
    y_upper = y_lower + size
    ax.fill_betweenx(np.arange(y_lower, y_upper), 0, cluster_sil,
                     facecolor=color, edgecolor=color, alpha=0.7)
    ax.text(-0.05, y_lower + 0.5 * size, label, fontsize=9, va='center')
    y_lower = y_upper + 10
ax.axvline(sil, color='#E53935', linestyle='--', linewidth=1.5,
           label=f'Pr\u016fm\u011br Silhouette: {sil:.4f}')
ax.set_xlabel('Silhouette Score')
ax.set_ylabel('Vzorky (se\u0159azeny per cluster)')
ax.legend()
save(fig, '00b_silhouette_per_cluster.png')

# Cluster profil heatmap
cluster_profile = df.groupby('predicted_risk')[FEATURES].mean()
cluster_profile_scaled = (cluster_profile - cluster_profile.mean()) / cluster_profile.std()

fig, ax = plt.subplots(figsize=(12, 5))
sns.heatmap(cluster_profile_scaled, annot=True, fmt='.2f', cmap='RdYlGn_r',
            center=0, ax=ax, linewidths=0.5, cbar_kws={'label': 'z-score'})
ax.set_xlabel('P\u0159\u00edznak')
ax.set_ylabel('Profil shluku')
ax.tick_params(axis='x', rotation=45)
save(fig, '00c_cluster_profil_heatmap.png')

# Export 
import json as _json
all_metrics = {
    'n_clusters': N_CLUSTERS,
    'silhouette_score': sil,
    'davies_bouldin_index': dbi,
    'calinski_harabasz': chi,
    'hidden_risk_t1': len(hidden_risk_t1),
    'hidden_risk_t2': len(hidden_risk_t2),
    'hidden_risk_total': len(hidden_risk),
    'cluster_sizes': df['predicted_risk'].value_counts().to_dict(),
    'elbow_inertias': {str(k): float(v) for k, v in zip(K_RANGE, inertias_k)},
    'silhouette_per_k': {str(k): float(v) for k, v in zip(K_RANGE, sil_scores_k)},
    'dbi_per_k': {str(k): float(v) for k, v in zip(K_RANGE, dbi_scores_k)},
    'per_cluster_silhouette': {
        cluster_map.get(c, str(c)): float(sil_samples[df['cluster'] == c].mean())
        for c in range(N_CLUSTERS)
    },
}
with open(os.path.join(RESULTS_DIR, 'all_metrics.json'), 'w', encoding='utf-8') as _f:
    _json.dump(all_metrics, _f, indent=2, ensure_ascii=False, default=float)
print(f"  \u2714  V\u0161echny metriky ulo\u017eeny: 4_results/all_metrics.json")

pca = PCA(n_components=2, random_state=RANDOM_SEED)
X_pca = pca.fit_transform(X_full_scaled)
df['PCA1'] = X_pca[:, 0]
df['PCA2'] = X_pca[:, 1]
explained = pca.explained_variance_ratio_ * 100

joblib.dump({
    'components': pca.components_,
    'explained_variance': pca.explained_variance_,
    'explained_variance_ratio': pca.explained_variance_ratio_,
    'mean': pca.mean_,
}, os.path.join(RESULTS_DIR, 'pca_params.pkl'))
print(f"PCA parametry uloženy: 4_results/pca_params.pkl")

df['real_status'] = np.where(df['disease'] == 0, 'Zdravý', 'Nemocný')

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

ax = axes[0]
for label, color in RISK_PALETTE.items():
    mask = df['predicted_risk'] == label
    ax.scatter(df.loc[mask, 'PCA1'], df.loc[mask, 'PCA2'],
               alpha=0.45, s=10, color=color, label=label)
ax.set_xlabel(f'PCA1 ({explained[0]:.1f} % variability)')
ax.set_ylabel(f'PCA2 ({explained[1]:.1f} % variability)')
ax.legend(title='Predikovaný profil', framealpha=0.85)

ax = axes[1]
for label, color in STATUS_PALETTE.items():
    mask = df['real_status'] == label
    ax.scatter(df.loc[mask, 'PCA1'], df.loc[mask, 'PCA2'],
               alpha=0.45, s=10, color=color, label=label)
ax.set_xlabel(f'PCA1 ({explained[0]:.1f} % variability)')
ax.set_ylabel(f'PCA2 ({explained[1]:.1f} % variability)')
ax.legend(title='Zdravotní stav', framealpha=0.85)

plt.tight_layout()
save(fig, '01_pca_kmeans_vs_skutecnost.png')

fig, ax = plt.subplots(figsize=(9, 7))

ax.scatter(df['PCA1'], df['PCA2'], alpha=0.12, s=8, color='#9E9E9E', label='Ostatní pacienti')
mask_sick = df['disease'] == 1
ax.scatter(df.loc[mask_sick, 'PCA1'], df.loc[mask_sick, 'PCA2'], alpha=0.35, s=10, color='#C62828', label='Diagnostikovaní nemocní')

if len(hidden_risk) > 0:
    ax.scatter(df.loc[hidden_risk.index, 'PCA1'], df.loc[hidden_risk.index, 'PCA2'],
               alpha=0.85, s=30, color='#F57F17', edgecolors='#E65100', linewidth=0.5,
               label=f'Potenciálně nediagnostikovaní (n={len(hidden_risk)})')

ax.set_xlabel(f'PCA1 ({explained[0]:.1f} % variability)')
ax.set_ylabel(f'PCA2 ({explained[1]:.1f} % variability)')
ax.legend(title='Skupina pacientů', framealpha=0.9)
save(fig, '02_pca_skryti_diabetici.png')

fig, ax = plt.subplots(figsize=(11, 6))

healthy_confirmed = df[(df['disease'] == 0) & (df['predicted_risk'] == 'Zdravý')]['glucose']
sick_confirmed    = df[df['disease'] == 1]['glucose']

sns.kdeplot(healthy_confirmed, ax=ax, fill=True, alpha=0.35, color='#2E7D32', label=f'Zdravý (průkaz, n={len(healthy_confirmed)})')
if len(hidden_risk) > 0:
    sns.kdeplot(hidden_risk['glucose'], ax=ax, fill=True, alpha=0.45, color='#F57F17', label=f'Potenciálně nediagnostikovaní (n={len(hidden_risk)})')
sns.kdeplot(sick_confirmed, ax=ax, fill=True, alpha=0.35, color='#C62828', label=f'Diagnostikovaní nemocní (n={len(sick_confirmed)})')

ax.axvspan(0.0,  3.3, alpha=0.06, color='#1565C0', label='Hypoglykémie (< 3.3 mmol/l)')
ax.axvspan(3.3,  6.3, alpha=0.06, color='#2E7D32')
ax.axvspan(6.3, 30.0, alpha=0.06, color='#C62828', label='Hyperglykémie (> 6.3 mmol/l)')
ax.axvline(3.3, color='#1565C0', linestyle=':', linewidth=1.2)
ax.axvline(6.3, color='#C62828', linestyle=':', linewidth=1.2)

ax.set_xlabel('Glukóza [mmol/l]')
ax.set_ylabel('Hustota pravděpodobnosti')
ax.legend(framealpha=0.9)
save(fig, '03_distribuce_glukozy.png')

if len(hidden_risk) > 0:
    fig, ax = plt.subplots(figsize=(10, 5))
    level_colors = {'Vysoké': '#C62828', 'Střední': '#F57F17', 'Nízké': '#F9A825'}
    for level, color in level_colors.items():
        group = hidden_risk[hidden_risk['risk_level'] == level]['risk_score']
        if len(group) > 0:
            ax.hist(group, bins=20, alpha=0.7, color=color, label=f'{level} (n={len(group)})',
                    edgecolor='white', linewidth=0.4)
    ax.set_xlabel('Skóre rizika (0–100)')
    ax.set_ylabel('Počet pacientů')
    ax.legend(title='Stupeň rizika', framealpha=0.9)
    save(fig, '04_skore_rizika.png')
