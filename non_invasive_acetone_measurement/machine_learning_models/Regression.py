"""
Regression.py
======================
XGBoost regresor pro spojitou predikci hladiny glukózy (mmol/l) z výstupu senzorů.
"""

import os
import warnings
import joblib
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import xgboost as xgb
import mlflow
import mlflow.xgboost
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Patch

from sklearn.model_selection import train_test_split, KFold, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '2_results')
os.makedirs(RESULTS_DIR, exist_ok=True)

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

# Pásma glukózy pro vizualizace
GLUCOSE_BANDS = [
    (0.0,  3.3,  '#F44336', 'Hypoglykémie (< 3.3)'),
    (3.3,  6.3,  '#4CAF50', 'Norma (3.3–6.3)'),
    (6.3, 10.0,  '#FF9800', 'Lehká hyperglykémie (6.3–10.0)'),
    (10.0, 30.0, '#B71C1C', 'Těžká hyperglykémie (> 10.0)'),
]

# Styl grafů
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
    """Uloží obrázek a zavře figure."""
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 2_results/{filename}")

# NAČTENÍ A PŘÍPRAVA DAT

print("\nNačítám a připravuji data...")

df = pd.read_csv(CSV_PATH)

# BMI kategorie jako doplňková featura
podminky_bmi = [
    df['bmi'] < 18.5,
    (df['bmi'] >= 18.5) & (df['bmi'] <= 24.9),
    (df['bmi'] >= 25.0) & (df['bmi'] < 29.9),
    (df['bmi'] >= 30.0) & (df['bmi'] < 34.9),
    (df['bmi'] >= 35.0) & (df['bmi'] < 39.9),
    df['bmi'] >= 40.0,
]
bmi_labels = ['Podváha', 'Normální váha', 'Nadváha',
              'Obezita 1. stupně', 'Obezita 2. stupně', 'Obezita 3. stupně']
bmi_mapping = {'Podváha': 0, 'Normální váha': 1, 'Nadváha': 2,
               'Obezita 1. stupně': 3, 'Obezita 2. stupně': 4,
               'Obezita 3. stupně': 5, 'Neznámé': -1}
df['bmi_state'] = np.select(podminky_bmi, bmi_labels, default='Neznámé')
df['bmi_state_encoded'] = df['bmi_state'].map(bmi_mapping)

# Features a cíl
DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm', 'bmi_state']
X = df.drop(columns=DROP_COLS)
y = df['glucose']

# Feature Engineering
X = X.copy()
X['acetone_ratio']       = X['acetone_diff_mV'] / (X['acetone_baseline_mV'].abs() + 1e-3)
X['log_acetone_diff']    = np.log1p(X['acetone_diff_mV'].clip(lower=0))
X['log_acetone_peak']    = np.log1p(X['acetone_peak_mV'].abs())
X['ethanol_conductance'] = 1.0 / (X['ethanol_Rs_R0'] + 1e-3)
X['acetone_x_ethanol']   = X['acetone_peak_mV'] * X['ethanol_conductance']
X['insulin_fasting']     = X['insulin'] * X['fasting']
X['sports_lastmeal']     = X['sports'] * X['lastmeal']
X['age_bmi']             = X['age'] * X['bmi'] / 100

# GRAFY

print("\nGeneruji grafy")

# Graf 01: Distribuce glukózy
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

ax = axes[0]
ax.hist(y, bins=60, color='#1565C0', edgecolor='white', alpha=0.85)
for lo, hi, color, label in GLUCOSE_BANDS:
    ax.axvspan(lo, hi, alpha=0.12, color=color, label=label)
ax.set_title('Histogram glukózy')
ax.set_xlabel('Glukóza [mmol/l]')
ax.set_ylabel('Počet vzorků')
ax.legend(fontsize=8, loc='upper right')

ax = axes[1]
y.plot.kde(ax=ax, color='#1565C0', linewidth=2)
for lo, hi, color, _ in GLUCOSE_BANDS:
    ax.axvspan(lo, hi, alpha=0.12, color=color)
ax.set_title('Hustotní odhad (KDE)')
ax.set_xlabel('Glukóza [mmol/l]')
ax.set_ylabel('Hustota pravděpodobnosti')

plt.tight_layout()
save(fig, '01_distribuce_glukoza.png')

# Korelační matice
num_feats = X.select_dtypes(include=[np.number])
corr = num_feats.corr()

fig, ax = plt.subplots(figsize=(14, 11))
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='RdYlGn',
            center=0, vmin=-1, vmax=1, ax=ax,
            linewidths=0.3, annot_kws={'size': 7},
            cbar_kws={'shrink': 0.8, 'label': 'Pearsonův korelační koeficient'})
ax.tick_params(axis='x', rotation=45, labelsize=8)
ax.tick_params(axis='y', rotation=0,  labelsize=8)
plt.tight_layout()
save(fig, '02_korelacni_matice.png')

# Závislost senzorových výstupů na glukóze (scatter)
sensor_cols   = ['acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV', 'ethanol_Rs_R0']
sensor_labels = ['Aceton Baseline [mV]', 'Aceton Diff [mV]', 'Aceton Peak [mV]', 'Ethanol Rs/R0 [-]']

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

for ax, col, lbl in zip(axes.flat, sensor_cols, sensor_labels):
    ax.scatter(df[col], y, alpha=0.15, s=6, color='#1565C0')
    ax.set_xlabel(lbl)
    ax.set_ylabel('Glukóza [mmol/l]')
    ax.set_title(lbl)
    for lo, hi, color, _ in GLUCOSE_BANDS:
        ax.axhspan(lo, hi, alpha=0.07, color=color)

plt.tight_layout()
save(fig, '03_senzor_vs_glukoza.png')

# ROZDĚLENÍ DAT 

print("\nČistím data a rozděluji")

# Spojitý cíl
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42)

# Zamezení úniku dat – průměry a scaling pouze z trénovací množiny
train_means = X_train.mean()
X_train = X_train.fillna(train_means)
X_test  = X_test.fillna(train_means)

X_train_arr = X_train.values
X_test_arr  = X_test.values

print(f"  Trénovací vzorky: {len(X_train):6d}")
print(f"  Testovací vzorky: {len(X_test):6d}")

# TRÉNINK XGBOOST REGRESORU + MLFLOW

print("\nTrénuji XGBoost")

# Parametry nalezené optimalizací Optuna
best_params = {
    'objective':             'reg:squarederror',
    'n_estimators':          1413,
    'max_depth':             9,
    'learning_rate':         0.005654427010628575,
    'subsample':             0.8347933819387795,
    'colsample_bytree':      0.979884700424836,
    'min_child_weight':      19,
    'gamma':                 0.5288576350185797,
    'reg_alpha':             0.0013995740946235664,
    'reg_lambda':            4.3152304462402435,
    'random_state':          42,
    'eval_metric':           ['rmse', 'mae'],
    'early_stopping_rounds': 50,   # kompatibilní se všemi verzemi XGBoost
}

mlflow.set_experiment('2_Regrese')

with mlflow.start_run():
    mlflow.log_params({k: v for k, v in best_params.items() if k not in ('eval_metric', 'early_stopping_rounds')})

    model = xgb.XGBRegressor(**best_params)
    eval_set = [(X_train_arr, y_train), (X_test_arr, y_test)]

    model.fit(
        X_train_arr, y_train,
        eval_set=eval_set,
        verbose=False
    )

    # Uložení modelu
    joblib.dump(model, os.path.join(RESULTS_DIR, 'model_regressor.pkl'))
    print("Model uložen: 2_results/model_regressor.pkl")

    y_pred = model.predict(X_test_arr)

    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae  = mean_absolute_error(y_test, y_pred)
    r2   = r2_score(y_test, y_pred)

    mlflow.log_metric('rmse', rmse)
    mlflow.log_metric('mae',  mae)
    mlflow.log_metric('r2',   r2)
    mlflow.log_param('best_iteration', model.best_iteration)

    mlflow.xgboost.log_model(
        model, 'xgboost_glucose_regressor',
        pip_requirements=['xgboost', 'scikit-learn', 'pandas', 'numpy']
    )

    print(f"\nFinální metriky (testovací množina):")
    print(f"RMSE  (Root Mean Squared Error): {rmse:.3f} mmol/l")
    print(f"MAE   (Mean Absolute Error):     {mae:.3f} mmol/l")
    print(f"R2    (Koeficient determinace):  {r2:.4f}")
    print(f"Nejlepší iterace (early stop):   {model.best_iteration}")

# Cross-validace (5-fold) pro robustní odhad generalizace.
kf = KFold(n_splits=5, shuffle=True, random_state=42)
X_all = X.fillna(train_means).values
y_all = y.values

cv_n_estimators = model.best_iteration if model.best_iteration else 300
cv_params = {k: v for k, v in best_params.items() if k not in ('eval_metric', 'early_stopping_rounds')}
cv_params['n_estimators'] = cv_n_estimators

print(f"\n Spouštím 5-fold CV (n_estimators={cv_n_estimators})...")
cv_r2_list, cv_mae_list = [], []
for fold, (train_idx, val_idx) in enumerate(kf.split(X_all), 1):
    cv_m = xgb.XGBRegressor(**cv_params)
    cv_m.fit(X_all[train_idx], y_all[train_idx], verbose=False)
    preds = cv_m.predict(X_all[val_idx])
    cv_r2_list.append(r2_score(y_all[val_idx], preds))
    cv_mae_list.append(mean_absolute_error(y_all[val_idx], preds))
    print(f"Fold {fold}/5  R2={cv_r2_list[-1]:.4f}  MAE={cv_mae_list[-1]:.4f}")

cv_r2  = np.array(cv_r2_list)
cv_mae = np.array(cv_mae_list)

# VÝSTUPNÍ GRAFY - MODEL
print("\nGeneruji grafy výkonnosti modelu")

results = model.evals_result()
epochs  = len(results['validation_0']['rmse'])
x_axis  = range(epochs)

# Křivka učení - RMSE
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(x_axis, results['validation_0']['rmse'], color='#1565C0', linewidth=2,
        label='Trénovací data')
ax.plot(x_axis, results['validation_1']['rmse'], color='#E53935', linewidth=2,
        linestyle='--', label='Testovací data')
best_epoch = model.best_iteration
ax.axvline(best_epoch, color='gray', linestyle=':', alpha=0.8,
           label=f'Nejlepší iterace (early stop): {best_epoch}')
ax.set_xlabel('Počet stromů (iterace)')
ax.set_ylabel('RMSE [mmol/l]')
ax.legend()
save(fig, '04_learning_curve_rmse.png')

# Graf 05: Křivka učení - MAE
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(x_axis, results['validation_0']['mae'], color='#2E7D32', linewidth=2,
        label='Trénovací data')
ax.plot(x_axis, results['validation_1']['mae'], color='#E65100', linewidth=2,
        linestyle='--', label='Testovací data')
best_epoch_mae = int(np.argmin(results['validation_1']['mae']))
ax.axvline(best_epoch_mae, color='gray', linestyle=':', alpha=0.8,
           label=f'Nejlepší iterace: {best_epoch_mae}')
ax.set_xlabel('Počet stromů (iterace)')
ax.set_ylabel('MAE [mmol/l]')
ax.legend()
save(fig, '05_learning_curve_mae.png')

# Skutečná vs. Predikovaná glukóza (Scatter Plot)
residuals  = y_test.values - y_pred
max_val    = max(y_test.max(), y_pred.max())
min_val    = min(y_test.min(), y_pred.min())

fig, axes = plt.subplots(1, 2, figsize=(15, 6))

ax = axes[0]
sc = ax.scatter(y_test, y_pred, alpha=0.25, s=8,
                c=np.abs(residuals), cmap='YlOrRd', vmin=0, vmax=2.0)
ax.plot([min_val, max_val], [min_val, max_val], 'r--', lw=2, label='Ideální shoda (y = x)')
for lo, hi, color, label in GLUCOSE_BANDS:
    ax.axvspan(lo, hi, alpha=0.07, color=color)
cbar = plt.colorbar(sc, ax=ax)
cbar.set_label('|Reziduál| [mmol/l]')
ax.set_xlabel('Skutečná glukóza [mmol/l]')
ax.set_ylabel('Predikovaná glukóza [mmol/l]')
ax.legend(fontsize=9)
ax.text(0.05, 0.95,
        f'RMSE = {rmse:.3f} mmol/l\nMAE  = {mae:.3f} mmol/l\nR²   = {r2:.4f}',
        transform=ax.transAxes, fontsize=9, verticalalignment='top',
        bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.8))

ax = axes[1]
ax.scatter(y_pred, residuals, alpha=0.2, s=7, color='#1565C0')
ax.axhline(0, color='red', linestyle='--', linewidth=1.5)
ax.axhline( mae, color='orange', linestyle=':', linewidth=1.2, label=f'+MAE ({mae:.3f})')
ax.axhline(-mae, color='orange', linestyle=':', linewidth=1.2, label=f'−MAE ({mae:.3f})')
ax.set_xlabel('Predikovaná glukóza [mmol/l]')
ax.set_ylabel('Reziduál (skutečná − predikovaná) [mmol/l]')
ax.legend(fontsize=9)

plt.tight_layout()
save(fig, '06_scatter_residuals.png')

# Graf 07: Histogram reziduálů
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

ax = axes[0]
ax.hist(residuals, bins=60, color='#1565C0', edgecolor='white', alpha=0.85)
ax.axvline(0,    color='red',    linestyle='--', linewidth=1.5, label='Nulová chyba')
ax.axvline( mae, color='orange', linestyle=':', linewidth=1.2, label=f'+MAE ({mae:.3f})')
ax.axvline(-mae, color='orange', linestyle=':', linewidth=1.2, label=f'−MAE ({mae:.3f})')
ax.set_xlabel('Reziduál [mmol/l]')
ax.set_ylabel('Počet vzorků')
ax.legend(fontsize=9)

ax = axes[1]
ax.hist(np.abs(residuals), bins=60, color='#E53935', edgecolor='white', alpha=0.85)
ax.axvline(mae,  color='orange', linestyle=':', linewidth=1.5, label=f'MAE = {mae:.3f}')
ax.axvline(rmse, color='purple', linestyle=':', linewidth=1.5, label=f'RMSE = {rmse:.3f}')
pct_05 = (np.abs(residuals) < 0.5).mean() * 100
pct_10 = (np.abs(residuals) < 1.0).mean() * 100
ax.set_xlabel('|Reziduál| [mmol/l]')
ax.set_ylabel('Počet vzorků')
ax.legend(fontsize=9)
ax.text(0.60, 0.95,
        f'< 0.5 mmol/l: {pct_05:.1f} %\n< 1.0 mmol/l: {pct_10:.1f} %',
        transform=ax.transAxes, fontsize=9, verticalalignment='top',
        bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.8))

plt.tight_layout()
save(fig, '07_residual_histogram.png')

# Graf 08: Feature Importance
importances = model.feature_importances_
feat_imp    = pd.Series(importances, index=X.columns).sort_values(ascending=True)

group_colors = []
for feat in feat_imp.index:
    if feat in ['acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV',
                'log_acetone_diff', 'log_acetone_peak', 'acetone_ratio']:
        group_colors.append('#1565C0')
    elif feat in ['ethanol_Rs_R0', 'ethanol_conductance']:
        group_colors.append('#6A1B9A')
    elif feat in ['temperature', 'humidity', 'pressure', 'flow_slm']:
        group_colors.append('#2E7D32')
    elif feat in ['age', 'weight', 'height', 'bmi', 'bmi_state_encoded', 'gender']:
        group_colors.append('#E65100')
    else:
        group_colors.append('#546E7A')

legend_elements = [
    Patch(facecolor='#1565C0', label='Senzor acetonu'),
    Patch(facecolor='#6A1B9A', label='Senzor ethanolu'),
    Patch(facecolor='#2E7D32', label='Fyzikální param. dechu'),
    Patch(facecolor='#E65100', label='Biometrie'),
    Patch(facecolor='#546E7A', label='Životní styl / ostatní'),
]

fig, ax = plt.subplots(figsize=(10, 9))
ax.barh(feat_imp.index, feat_imp.values, color=group_colors, edgecolor='white')
ax.set_xlabel('Skóre důležitosti (F-score)')
ax.legend(handles=legend_elements, loc='lower right', fontsize=9)
plt.tight_layout()
save(fig, '08_feature_importance_xgb.png')

# Graf 09: Chyba predikce podle klinického pásma
df_res = pd.DataFrame({'y_true': y_test.values, 'y_pred': y_pred, 'abs_err': np.abs(residuals)})
df_res['pasmo'] = pd.cut(
    df_res['y_true'],
    bins=[0, 3.3, 6.3, 10.0, 50],
    labels=['Hypoglykémie\n(< 3.3)', 'Norma\n(3.3–6.3)',
            'Lehká hyper\n(6.3–10.0)', 'Těžká hyper\n(> 10.0)']
)
pasmo_colors = ['#F44336', '#4CAF50', '#FF9800', '#B71C1C']

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

ax = axes[0]
pasmo_mae = df_res.groupby('pasmo', observed=True)['abs_err'].mean()
bars = ax.bar(pasmo_mae.index, pasmo_mae.values, color=pasmo_colors, edgecolor='white')
for bar, val in zip(bars, pasmo_mae.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
            f'{val:.3f}', ha='center', va='bottom', fontweight='bold', fontsize=9)
ax.set_ylabel('MAE [mmol/l]')
ax.set_xlabel('Klinické pásmo')

ax = axes[1]
pasmo_data = [df_res[df_res['pasmo'] == p]['abs_err'].values
              for p in pasmo_mae.index]
bp = ax.boxplot(pasmo_data, patch_artist=True, labels=pasmo_mae.index)
for patch, color in zip(bp['boxes'], pasmo_colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)
ax.set_ylabel('|Reziduál| [mmol/l]')
ax.set_xlabel('Klinické pásmo')

plt.tight_layout()
save(fig, '09_chyba_podle_pasma.png')

# Graf 10: Cross-validace R² a MAE (5-fold)
cv_scores_all = [
    ('R²',  cv_r2,  '#1565C0'),
    ('MAE', cv_mae, '#E53935'),
]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

for ax, (label, scores, color) in zip(axes, cv_scores_all):
    ax.bar(range(1, 6), scores, color=color, edgecolor='white', alpha=0.85)
    ax.axhline(scores.mean(), color='black', linestyle='--', linewidth=1.5,
               label=f'Průměr: {scores.mean():.4f}')
    ax.fill_between(range(0, 7),
                    scores.mean() - scores.std(),
                    scores.mean() + scores.std(),
                    alpha=0.12, color=color)
    ax.set_xlabel('Fold č.')
    ax.set_ylabel(label)
    ax.set_title(f'CV {label} per fold')
    ax.legend(fontsize=9)
    ax.set_xticks(range(1, 6))

plt.tight_layout()
save(fig, '10_cross_validation.png')

