"""
Regression_Optuna.py
==========================
Automatická optimalizace hyperparametrů XGBoost regresoru (predikce glukózy)
pomocí knihovny Optuna s Bayesovou optimalizací.
"""

import os
import json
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
from matplotlib.patches import Patch

import optuna
from optuna.samplers import TPESampler

from sklearn.model_selection import train_test_split, KFold, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '2_results')
os.makedirs(RESULTS_DIR, exist_ok=True)

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

N_TRIALS      = 80    # počet pokusů Optuny (více = lepší výsledek, ale delší čas)
CV_FOLDS      = 5     # počet foldů pro cross-validaci uvnitř každého trialu
EARLY_STOP    = 50    # early stopping rounds pro XGBoost
RANDOM_SEED   = 42

# Pásma glukózy pro vizualizace
GLUCOSE_BANDS = [
    (0.0,  3.3,  '#F44336', 'Hypoglykémie (< 3.3)'),
    (3.3,  6.3,  '#4CAF50', 'Norma (3.3–6.3)'),
    (6.3, 10.0,  '#FF9800', 'Lehká hyperglykémie (6.3–10.0)'),
    (10.0, 30.0, '#B71C1C', 'Těžká hyperglykémie (> 10.0)'),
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
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 2_results/{filename}")

# NAČTENÍ A PŘÍPRAVA DAT

print("\nNačítám a připravuji data")

df = pd.read_csv(CSV_PATH)

# BMI kategorie
podminky_bmi = [
    df['bmi'] < 18.5,
    (df['bmi'] >= 18.5) & (df['bmi'] <= 24.9),
    (df['bmi'] >= 25.0) & (df['bmi'] < 29.9),
    (df['bmi'] >= 30.0) & (df['bmi'] < 34.9),
    (df['bmi'] >= 35.0) & (df['bmi'] < 39.9),
    df['bmi'] >= 40.0,
]
bmi_labels  = ['Podváha', 'Normální váha', 'Nadváha',
               'Obezita 1. stupně', 'Obezita 2. stupně', 'Obezita 3. stupně']
bmi_mapping = {'Podváha': 0, 'Normální váha': 1, 'Nadváha': 2,
               'Obezita 1. stupně': 3, 'Obezita 2. stupně': 4,
               'Obezita 3. stupně': 5, 'Neznámé': -1}
df['bmi_state']         = np.select(podminky_bmi, bmi_labels, default='Neznámé')
df['bmi_state_encoded'] = df['bmi_state'].map(bmi_mapping)

DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm', 'bmi_state']
X = df.drop(columns=DROP_COLS).copy()
y = df['glucose']

# Feature Engineering
X['acetone_ratio']       = X['acetone_diff_mV'] / (X['acetone_baseline_mV'].abs() + 1e-3)
X['log_acetone_diff']    = np.log1p(X['acetone_diff_mV'].clip(lower=0))
X['log_acetone_peak']    = np.log1p(X['acetone_peak_mV'].clip(lower=0))
X['ethanol_conductance'] = 1.0 / (X['ethanol_Rs_R0'] + 1e-3)
X['acetone_x_ethanol']   = X['acetone_peak_mV'] * X['ethanol_conductance']
X['insulin_fasting']     = X['insulin'] * X['fasting']
X['sports_lastmeal']     = X['sports'] * X['lastmeal']
X['age_bmi']             = X['age'] * X['bmi'] / 100

print(f"  Příznaky celkem: {X.shape[1]}")

# Rozdělení dat
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RANDOM_SEED)
train_means = X_train.mean()
X_train = X_train.fillna(train_means)
X_test  = X_test.fillna(train_means)

X_train_arr = X_train.values
X_test_arr  = X_test.values
X_all_arr   = X.fillna(train_means).values

print(f"  Trénovací vzorky: {len(X_train):6d}")
print(f"  Testovací vzorky: {len(X_test):6d}")

# OPTUNA – DEFINICE OBJECTIVE
def objective(trial: optuna.Trial) -> float:
    """
    Optuna minimalizuje návratovou hodnotu → minimalizujeme CV RMSE.
    Každý trial navrhne sadu hyperparametrů a ohodnotí je 5-fold CV.
    """
    params = {
        'objective':        'reg:squarederror',
        'eval_metric':      'rmse',
        'random_state':     RANDOM_SEED,
        'verbosity':        0,
        'n_estimators':          trial.suggest_int('n_estimators', 300, 1500),
        'max_depth':             trial.suggest_int('max_depth', 3, 9),
        'learning_rate':         trial.suggest_float('learning_rate', 0.005, 0.15, log=True),
        'subsample':             trial.suggest_float('subsample', 0.5, 1.0),
        'colsample_bytree':      trial.suggest_float('colsample_bytree', 0.4, 1.0),
        'min_child_weight':      trial.suggest_int('min_child_weight', 1, 20),
        'gamma':                 trial.suggest_float('gamma', 0.0, 5.0),
        'reg_alpha':             trial.suggest_float('reg_alpha', 1e-3, 10.0, log=True),
        'reg_lambda':            trial.suggest_float('reg_lambda', 1e-3, 10.0, log=True),
        'early_stopping_rounds': EARLY_STOP,
    }

    kf = KFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    rmse_scores = []

    for fold, (train_idx, val_idx) in enumerate(kf.split(X_all_arr)):
        X_tr, X_val = X_all_arr[train_idx], X_all_arr[val_idx]
        y_tr, y_val = y.iloc[train_idx],    y.iloc[val_idx]

        model = xgb.XGBRegressor(**params)
        model.fit(
            X_tr, y_tr,
            eval_set=[(X_val, y_val)],
            verbose=False,
        )
        y_val_pred = model.predict(X_val)
        rmse_scores.append(np.sqrt(mean_squared_error(y_val, y_val_pred)))

    return float(np.mean(rmse_scores))

# SPUŠTĚNÍ OPTIMALIZACE

# Potlačení Optuna info logů
optuna.logging.set_verbosity(optuna.logging.WARNING)

db_path = os.path.join(RESULTS_DIR, 'optuna_study.db')
storage  = f'sqlite:///{db_path}'

study = optuna.create_study(
    study_name='xgb_glucose_regression',
    direction='minimize',           # minimalizujeme RMSE
    sampler=TPESampler(seed=RANDOM_SEED),
    storage=storage,
    load_if_exists=True,            # pokud DB existuje, navazuje na předchozí run
)

# Callback pro průběžný výpis do konzole
def print_callback(study, trial):
    if (trial.number + 1) % 10 == 0 or trial.number == 0:
        print(f"  Trial {trial.number+1:3d}/{N_TRIALS}  "
              f"CV RMSE = {trial.value:.4f}  "
              f"Nejlepší = {study.best_value:.4f}")

study.optimize(objective, n_trials=N_TRIALS, callbacks=[print_callback])

best_trial = study.best_trial
print(f"\nOptimalizace dokončena.")
print(f"Nejlepší CV RMSE: {best_trial.value:.4f} mmol/l")
print(f"Nejlepší parametry:")
for k, v in best_trial.params.items():
    print(f"       {k}: {v}")

# TRÉNINK FINÁLNÍHO MODELU

print("\nTrénuji finální model s nejlepšími parametry...")

best_params = {
    'objective':             'reg:squarederror',
    'eval_metric':           ['rmse', 'mae'],
    'random_state':          RANDOM_SEED,
    'early_stopping_rounds': EARLY_STOP,
    **best_trial.params,
}

# Uložení nejlepších parametrů do JSON
params_path = os.path.join(RESULTS_DIR, 'best_params_optuna.json')
with open(params_path, 'w', encoding='utf-8') as f:
    json.dump(best_trial.params, f, indent=2, ensure_ascii=False)
print(f"Parametry uloženy: 2_results/best_params_optuna.json")

mlflow.set_experiment('2_Regrese_Optuna')

with mlflow.start_run():
    log_params = {k: v for k, v in best_params.items()
                  if k not in ('eval_metric', 'early_stopping_rounds')}
    mlflow.log_params(log_params)
    mlflow.log_param('n_optuna_trials', N_TRIALS)

    model = xgb.XGBRegressor(**best_params)
    eval_set = [(X_train_arr, y_train), (X_test_arr, y_test)]

    model.fit(X_train_arr, y_train, eval_set=eval_set, verbose=False)

    joblib.dump(model, os.path.join(RESULTS_DIR, 'model_regressor_optuna.pkl'))
    print("Model uložen: 2_results/model_regressor_optuna.pkl")

    y_pred = model.predict(X_test_arr)

    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae  = mean_absolute_error(y_test, y_pred)
    r2   = r2_score(y_test, y_pred)

    mlflow.log_metric('rmse', rmse)
    mlflow.log_metric('mae',  mae)
    mlflow.log_metric('r2',   r2)
    mlflow.log_param('best_iteration', model.best_iteration)

    mlflow.xgboost.log_model(
        model, 'xgboost_glucose_regressor_optuna',
        pip_requirements=['xgboost', 'scikit-learn', 'pandas', 'numpy', 'optuna']
    )

    print(f"\nFinální metriky (testovací množina):")
    print(f"RMSE  (Root Mean Squared Error): {rmse:.3f} mmol/l")
    print(f"MAE   (Mean Absolute Error):     {mae:.3f} mmol/l")
    print(f"R2    (Koeficient determinace):  {r2:.4f}")
    print(f"Nejlepší iterace (early stop):   {model.best_iteration}")

# 5-fold CV na finálním modelu
kf = KFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
cv_params = {k: v for k, v in best_params.items()
             if k not in ('eval_metric', 'early_stopping_rounds')}
cv_model = xgb.XGBRegressor(**cv_params)

cv_r2  = cross_val_score(cv_model, X_all_arr, y, cv=kf, scoring='r2')
cv_mae = -cross_val_score(cv_model, X_all_arr, y, cv=kf, scoring='neg_mean_absolute_error')

print(f"\n5-fold CV R2:  {cv_r2.mean():.4f} ± {cv_r2.std():.4f}")
print(f"5-fold CV MAE: {cv_mae.mean():.4f} ± {cv_mae.std():.4f} mmol/l")

# VIZUALIZACE VÝSLEDKŮ OPTIMALIZACE

print("\nGeneruji grafy optimalizace a výkonnosti modelu...")

# Průběh optimalizace - RMSE per trial
trials_df = study.trials_dataframe()
trials_df = trials_df[trials_df['state'] == 'COMPLETE'].copy()
trials_df['best_so_far'] = trials_df['value'].cummin()

fig, ax = plt.subplots(figsize=(12, 5))
ax.scatter(trials_df['number'], trials_df['value'],
           alpha=0.4, s=15, color='#1565C0', label='CV RMSE trialu')
ax.plot(trials_df['number'], trials_df['best_so_far'],
        color='#E53935', linewidth=2, label='Nejlepší dosud')
ax.axhline(trials_df['best_so_far'].iloc[-1], color='gray', linestyle=':', linewidth=1.2)
ax.set_xlabel('Číslo trialu')
ax.set_ylabel('CV RMSE [mmol/l]')
ax.legend()
save(fig, '13_optuna_pruběh.png')

# Důležitost hyperparametrů (Optuna)
try:
    importances = optuna.importance.get_param_importances(study)
    imp_series  = pd.Series(importances).sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(imp_series.index, imp_series.values, color='#1565C0', edgecolor='white', alpha=0.85)
    ax.set_xlabel('Relativní důležitost hyperparametru')
    save(fig, '14_optuna_param_importance.png')
except Exception:
    print("Graf 14 přeskočen")

# Výkonnost finálního modelu – scatter skutečná vs. predikovaná
residuals = y_test.values - y_pred
max_val   = max(y_test.max(), y_pred.max())
min_val   = min(y_test.min(), y_pred.min())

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
        f'RMSE = {rmse:.3f} mmol/l\nMAE  = {mae:.3f} mmol/l\nR2   = {r2:.4f}',
        transform=ax.transAxes, fontsize=9, verticalalignment='top',
        bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.8))

ax = axes[1]
ax.scatter(y_pred, residuals, alpha=0.2, s=7, color='#1565C0')
ax.axhline(0,    color='red',    linestyle='--', linewidth=1.5)
ax.axhline( mae, color='orange', linestyle=':', linewidth=1.2, label=f'+MAE ({mae:.3f})')
ax.axhline(-mae, color='orange', linestyle=':', linewidth=1.2, label=f'−MAE ({mae:.3f})')
ax.set_xlabel('Predikovaná glukóza [mmol/l]')
ax.set_ylabel('Reziduál (skutečná − predikovaná) [mmol/l]')
ax.legend(fontsize=9)

plt.tight_layout()
save(fig, '15_optuna_scatter_residuals.png')
