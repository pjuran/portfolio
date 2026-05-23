"""
Classification_Optuna.py
===================
Optimalizace hyperparametrů XGBoost pro V4 dataset.
"""

import os
import warnings
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import xgboost as xgb
import optuna
from optuna.samplers import TPESampler

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score
from sklearn.calibration import CalibratedClassifierCV
from sklearn.utils.class_weight import compute_sample_weight
from imblearn.over_sampling import SMOTE

optuna.logging.set_verbosity(optuna.logging.WARNING)

# KONFIGURACE

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')
N_TRIALS   = 80  
RANDOM_SEED = 42

STATE_MAPPING = {'Norma': 0, 'Hypoglykémie': 1, 'Hyperglykémie': 2, 'Opilost': 3}
STATE_REVERSE = {v: k for k, v in STATE_MAPPING.items()}
TARGET_NAMES  = ['Norma', 'Hypoglykémie', 'Hyperglykémie', 'Opilost']

CLASS_WEIGHTS = {0: 1.0, 1: 2.5, 2: 2.5, 3: 1.2} 

# PŘÍPRAVA DAT 

print("\nNačítám a připravuji data...")

df = pd.read_csv(CSV_PATH)

# Definice cílových tříd
podminky_state = [
    (df['glucose'] < 3.3),
    (df['glucose'] > 10.0),
    (df['ethanol_ppm'] >= 273),
]
df['state']         = np.select(podminky_state, ['Hypoglykémie', 'Hyperglykémie', 'Opilost'], default='Norma')
df['state_encoded'] = df['state'].map(STATE_MAPPING)

# BMI encoding
podminky_bmi = [
    df['bmi'] < 18.5,
    (df['bmi'] >= 18.5) & (df['bmi'] <= 24.9),
    (df['bmi'] >= 25.0) & (df['bmi'] < 29.9),
    (df['bmi'] >= 30.0) & (df['bmi'] < 34.9),
    (df['bmi'] >= 35.0) & (df['bmi'] < 39.9),
    df['bmi'] >= 40.0,
]
bmi_labels  = ['Podváha', 'Normální váha', 'Nadváha', 'Obezita 1. stupně', 'Obezita 2. stupně', 'Obezita 3. stupně']
bmi_mapping = {'Podváha': 0, 'Normální váha': 1, 'Nadváha': 2,
               'Obezita 1. stupně': 3, 'Obezita 2. stupně': 4, 'Obezita 3. stupně': 5, 'Neznámé': -1}
df['bmi_state']         = np.select(podminky_bmi, bmi_labels, default='Neznámé')
df['bmi_state_encoded'] = df['bmi_state'].map(bmi_mapping)

# Feature engineering
DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm',
             'state', 'state_encoded', 'bmi_state', 'disease']
X = df.drop(columns=DROP_COLS).copy()
y = df['state_encoded']
num_classes = y.nunique()

# Doplnění odvozených proměnných
X['acetone_ratio']       = X['acetone_diff_mV'] / (X['acetone_baseline_mV'].abs() + 1e-3)
X['log_acetone_diff']    = np.log1p(X['acetone_diff_mV'].clip(lower=0))
X['log_acetone_peak']    = np.log1p(X['acetone_peak_mV'].clip(lower=0))
X['ethanol_conductance'] = 1.0 / (X['ethanol_Rs_R0'] + 1e-3)
X['acetone_x_ethanol']   = X['acetone_peak_mV'] * X['ethanol_conductance']
X['insulin_fasting']     = X['insulin'] * X['fasting']
X['sports_lastmeal']     = X['sports'] * X['lastmeal']
X['age_bmi']             = X['age'] * X['bmi'] / 100

# Split + scale
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y)

train_means    = X_train.mean()
X_train        = X_train.fillna(train_means)
X_test         = X_test.fillna(train_means)

scaler         = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled  = scaler.transform(X_test)

# SMOTE
counts_before  = pd.Series(y_train).value_counts().sort_index()
n_majority     = counts_before[0]
smote_targets  = {
    0: n_majority,
    1: int(n_majority * 0.75),
    2: int(n_majority * 0.60),
    3: int(n_majority * 0.40),
}
smote_targets  = {k: max(v, counts_before[k]) for k, v in smote_targets.items()}
k_neighbors    = max(1, min(5, counts_before.min() - 1))
smote          = SMOTE(sampling_strategy=smote_targets, random_state=RANDOM_SEED, k_neighbors=k_neighbors)
X_train_bal, y_train_bal = smote.fit_resample(X_train_scaled, y_train)
sample_weight_train = compute_sample_weight(class_weight=CLASS_WEIGHTS, y=y_train_bal)

print(f"  Dataset připraven: {X_train_bal.shape[0]} trénovacích vzorků, {X_test_scaled.shape[0]} testovacích")
print(f"  Třídy: { {STATE_REVERSE[k]: counts_before[k] for k in sorted(counts_before.index)} }")

# OPTUNA OBJECTIVE

def objective(trial):
    """
    Funkce provádějící trénink XGBoostu s navrženými parametry a vracející F1 Macro skóre.
    - trial: Aktuální zkušební krok Optuny
    - vrací float: F1 Makro skóre pro maximalizaci
    """
    params = {
        'objective':        'multi:softprob',
        'num_class':         num_classes,
        'random_state':      RANDOM_SEED,
        'eval_metric':      ['mlogloss', 'merror'],
        'verbosity':         0,
        'max_depth':         trial.suggest_int('max_depth', 3, 10),
        'learning_rate':     trial.suggest_float('learning_rate', 0.005, 0.15, log=True),
        'n_estimators':      trial.suggest_int('n_estimators', 300, 1200),
        'subsample':         trial.suggest_float('subsample', 0.5, 1.0),
        'colsample_bytree':  trial.suggest_float('colsample_bytree', 0.4, 1.0),
        'min_child_weight':  trial.suggest_int('min_child_weight', 1, 15),
        'gamma':             trial.suggest_float('gamma', 1e-4, 5.0, log=True),
        'reg_alpha':         trial.suggest_float('reg_alpha', 1e-4, 10.0, log=True),
        'reg_lambda':        trial.suggest_float('reg_lambda', 1e-4, 10.0, log=True),
    }

    model = xgb.XGBClassifier(**params)
    model.fit(
        X_train_bal, y_train_bal,
        sample_weight=sample_weight_train,
        eval_set=[(X_test_scaled, y_test)],
        verbose=False
    )

    # Kalibrace 
    cal_model = CalibratedClassifierCV(model, cv='prefit', method='isotonic')
    cal_model.fit(X_train_bal, y_train_bal)
    y_pred_proba = cal_model.predict_proba(X_test_scaled)

    # Threshold optimization 
    from sklearn.metrics import f1_score as _f1, precision_score as _prec, recall_score as _rec
    RECALL_PRIORITY = {1}
    MIN_PREC = 0.55
    thresholds = np.full(num_classes, 0.5)
    for cls_id in range(num_classes):
        true_bin = (y_test == cls_id).astype(int)
        if cls_id in RECALL_PRIORITY:
            best_t, best_rec = 0.5, 0.0
            for t in np.arange(0.10, 0.85, 0.02):
                pb = (y_pred_proba[:, cls_id] >= t).astype(int)
                if _prec(true_bin, pb, zero_division=0) >= MIN_PREC:
                    rec = _rec(true_bin, pb, zero_division=0)
                    if rec > best_rec:
                        best_rec, best_t = rec, t
        else:
            best_t, best_f1 = 0.5, 0.0
            for t in np.arange(0.10, 0.85, 0.02):
                pb = (y_pred_proba[:, cls_id] >= t).astype(int)
                f  = _f1(true_bin, pb, zero_division=0)
                if f > best_f1:
                    best_f1, best_t = f, t
        thresholds[cls_id] = best_t

    y_pred = np.argmax(y_pred_proba - thresholds, axis=1)
    return f1_score(y_test, y_pred, average='macro')

# SPUŠTĚNÍ OPTIMALIZACE

print(f"\nSpouštím Optuna ({N_TRIALS} trials)...")

study = optuna.create_study(
    direction='maximize',
    sampler=TPESampler(seed=RANDOM_SEED)
)

def print_callback(study, trial):
    """
    Callback pro Optunu vypisující metriky do konzole každých 10 iterací.
    """

    if trial.number % 10 == 0 or trial.number == 0:
        print(f"  Trial {trial.number:3d} | F1 = {trial.value:.4f} | Nejlepší zatím: {study.best_value:.4f}")

study.optimize(objective, n_trials=N_TRIALS, callbacks=[print_callback], show_progress_bar=False)

best = study.best_params
best_f1 = study.best_value

# VÝSTUP

print(f"\nOptimalizace dokončena!")
print(f"Nejlepší F1 Makro: {best_f1:.4f}")
print(f"""
best_params = {{
    'objective': 'multi:softprob',
    'num_class': num_classes,
    'max_depth': {best['max_depth']},
    'learning_rate': {best['learning_rate']},
    'n_estimators': {best['n_estimators']},
    'subsample': {best['subsample']},
    'colsample_bytree': {best['colsample_bytree']},
    'min_child_weight': {best['min_child_weight']},
    'gamma': {best['gamma']},
    'reg_alpha': {best['reg_alpha']},
    'reg_lambda': {best['reg_lambda']},
    'random_state': 42,
    'eval_metric': ['mlogloss', 'merror']
}}
""")
