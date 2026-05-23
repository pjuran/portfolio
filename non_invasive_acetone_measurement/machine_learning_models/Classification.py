"""
Classification.py
===================
XGBoost klasifikátor pro záchranářskou triage na základě výstupu senzorů.
"""

# IMPORTY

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
import matplotlib.gridspec as gridspec
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, label_binarize
from sklearn.metrics import (
    accuracy_score, f1_score, classification_report, ConfusionMatrixDisplay,
    roc_curve, auc, precision_recall_curve, average_precision_score
)
from imblearn.over_sampling import SMOTE
from sklearn.calibration import calibration_curve, CalibratedClassifierCV
from sklearn.utils.class_weight import compute_sample_weight

# KONFIGURACE

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '1_1_results')
os.makedirs(RESULTS_DIR, exist_ok=True)
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dataset', 'Synthetic_dataset.csv')

# Mapování tříd
STATE_MAPPING    = {'Norma': 0, 'Hypoglykémie': 1, 'Hyperglykémie': 2, 'Opilost': 3}
STATE_REVERSE    = {v: k for k, v in STATE_MAPPING.items()}
TARGET_NAMES     = ['Norma', 'Hypoglykémie', 'Hyperglykémie', 'Opilost']
TARGET_NAMES_NUM = ['0 (Norma)', '1 (Hypoglykémie)', '2 (Hyperglykémie)', '3 (Opilost)']
CLASS_COLORS     = ['#2196F3', '#F44336', '#FF9800', '#4CAF50']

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
    """
    Uloží vygenerovaný graf na disk a uzavře figure.
    - fig: Objekt matplotlib grafu
    - filename: Název výstupního souboru
    """
    path = os.path.join(RESULTS_DIR, filename)
    fig.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"Uloženo: 1_results/{filename}")


# 1. NAČTENÍ A PŘÍPRAVA DAT
# ==========================================
print("\nNačítám a připravuji data")

df = pd.read_csv(CSV_PATH)

# Cílová proměnné
podminky_state = [
    (df['glucose'] < 3.3),    # 1. Hypoglykémie 
    (df['glucose'] > 10.0),   # 2. Hyperglykémie těžká
    (df['ethanol_ppm'] >= 50),  # 3. Opilost – glukóza v normě
]
df['state'] = np.select(podminky_state, ['Hypoglykémie', 'Hyperglykémie', 'Opilost'], default='Norma')
df['state_encoded'] = df['state'].map(STATE_MAPPING)

# BMI kategorie jako doplňková featura
podminky_bmi  = [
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
               'Obezita 1. stupně': 3, 'Obezita 2. stupně': 4, 'Obezita 3. stupně': 5, 'Neznámé': -1}
df['bmi_state'] = np.select(podminky_bmi, bmi_labels, default='Neznámé')
df['bmi_state_encoded'] = df['bmi_state'].map(bmi_mapping)

# Features a cíl 
df['has_diabetes'] = (df['disease'] > 0).astype(int)

DROP_COLS = ['id', 'timestamp', 'glucose', 'acetone_ppm', 'ethanol_ppm',
             'state', 'state_encoded', 'bmi_state', 'disease']
X = df.drop(columns=DROP_COLS)
X['has_diabetes'] = df['has_diabetes'].values
y = df['state_encoded']
num_classes = y.nunique()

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
X['young_no_insulin']    = (X['age'] < 30).astype(int) * (1 - X['insulin'])
X['age_ethanol']         = X['age'] * X['ethanol_Rs_R0'] / 100
X['diff_per_age']        = X['acetone_diff_mV'] / (X['age'] + 1)


# GRAFY

print("\nGeneruji grafy")

# Rozložení tříd
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

counts = y.value_counts().sort_index()
labels = [STATE_REVERSE[i] for i in counts.index]

wedges, texts, autotexts = axes[0].pie(
    counts.values, labels=labels, autopct='%1.1f%%',
    colors=CLASS_COLORS, startangle=90,
    wedgeprops={'edgecolor': 'white', 'linewidth': 1.5}
)
for at in autotexts:
    at.set_fontsize(10)
axes[0].set_title('Procentuální zastoupení')

bars = axes[1].bar(labels, counts.values, color=CLASS_COLORS, edgecolor='white', linewidth=1.2)
axes[1].set_title('Absolutní počty vzorků')
axes[1].set_ylabel('Počet vzorků')
axes[1].set_xlabel('Třída')
for bar, val in zip(bars, counts.values):
    axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30,
                 f'{val}', ha='center', va='bottom', fontweight='bold')

plt.tight_layout()
save(fig, '01_rozlozeni_trid.png')

# Korelační matice 
num_feats = X.select_dtypes(include=[np.number])
corr = num_feats.corr()

fig, ax = plt.subplots(figsize=(14, 11))
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='RdYlGn',
            center=0, vmin=-1, vmax=1, ax=ax,
            linewidths=0.3, annot_kws={'size': 7},
            cbar_kws={'shrink': 0.8, 'label': 'Pearsonův korelační koeficient'})
#ax.set_title('Korelační matice vstupních příznaků\n(dolní trojúhelník)', fontweight='bold')
ax.tick_params(axis='x', rotation=45, labelsize=8)
ax.tick_params(axis='y', rotation=0,  labelsize=8)
plt.tight_layout()
save(fig, '02_korelacni_matice.png')

# Distribuce senzorů

sensor_cols = ['acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV', 'ethanol_Rs_R0']
sensor_labels = ['Aceton Baseline [mV]', 'Aceton Diff [mV]', 'Aceton Peak [mV]', 'Ethanol Rs/R0 [-]']

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

df_plot = df.copy()
df_plot['Třída'] = df_plot['state_encoded'].map(STATE_REVERSE)

for ax, col, lbl in zip(axes.flat, sensor_cols, sensor_labels):
    for cls_id, color in zip(range(4), CLASS_COLORS):
        subset = df_plot[df_plot['state_encoded'] == cls_id][col].dropna()
        if len(subset) > 1:
            subset.plot.kde(ax=ax, color=color, linewidth=2,
                            label=TARGET_NAMES[cls_id], bw_method=0.3)
    ax.set_title(lbl)
    ax.set_xlabel(lbl)
    ax.set_ylabel('Hustota pravděpodobnosti')
    ax.legend(fontsize=9)
    ax.set_xlim(left=df_plot[col].quantile(0.01))

plt.tight_layout()
save(fig, '03_distribuce_senzoru.png')

# ČIŠTĚNÍ, NORMALIZACE

print("\nČistím data a normalizuji")

min_class_count = y.value_counts().min()
if min_class_count >= 2:
    X_train_full, X_test, y_train_full, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y)
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_full, y_train_full, test_size=0.25, random_state=42, stratify=y_train_full)
else:
    X_train_full, X_test, y_train_full, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42)
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_full, y_train_full, test_size=0.25, random_state=42)

train_means = X_train.mean()
X_train = X_train.fillna(train_means)
X_val   = X_val.fillna(train_means)
X_test  = X_test.fillna(train_means)

# SMOTE se aplikuje před škálováním 
counts_before = pd.Series(y_train).value_counts().sort_index()

n_majority = counts_before[0]
smote_targets = {
    0: n_majority,
    1: int(n_majority * 0.65), 
    2: int(n_majority * 0.60), 
    3: int(n_majority * 0.40),
}
smote_targets = {k: max(v, counts_before[k]) for k, v in smote_targets.items()}

k_neighbors = max(1, min(5, counts_before.min() - 1))
smote = SMOTE(sampling_strategy=smote_targets, random_state=42, k_neighbors=k_neighbors)
# SMOTE na nescalovaných datech
X_train_bal_raw, y_train_bal = smote.fit_resample(X_train, y_train)

# Scaler se fituje na vyváženém datasetu
scaler = StandardScaler()
X_train_bal = scaler.fit_transform(X_train_bal_raw)
X_val_scaled  = scaler.transform(X_val)
X_test_scaled = scaler.transform(X_test)
X_train_scaled = scaler.transform(X_train)  # jen pro eval set

counts_after = pd.Series(y_train_bal).value_counts().sort_index()

CLASS_WEIGHTS = {0: 1.0, 1: 1.8, 2: 2.5, 3: 1.2}
sample_weight_train = compute_sample_weight(class_weight=CLASS_WEIGHTS, y=y_train_bal)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

x_labels = [STATE_REVERSE[i] for i in counts_before.index]
b1 = axes[0].bar(x_labels, counts_before.values, color=CLASS_COLORS, edgecolor='white', linewidth=1.2)
axes[0].set_title('PŘED (originální)')
axes[0].set_ylabel('Počet vzorků')
for bar, val in zip(b1, counts_before.values):
    axes[0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                 str(val), ha='center', va='bottom', fontweight='bold')

x_labels2 = [STATE_REVERSE[i] for i in counts_after.index]
b2 = axes[1].bar(x_labels2, counts_after.values, color=CLASS_COLORS, edgecolor='white', linewidth=1.2)
axes[1].set_title('PO mírném SMOTE (+ váhy v loss funkci)')
axes[1].set_ylabel('Počet vzorků')
for bar, val, cls_id in zip(b2, counts_after.values, counts_after.index):
    axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                 f'{val}\n(×{CLASS_WEIGHTS[cls_id]})',
                 ha='center', va='bottom', fontweight='bold', fontsize=9)

plt.tight_layout()
save(fig, '13_class_weight_balance.png')

# TRÉNINK XGBOOST 

print("\nTrénuji XGBoost s nejlepšími parametry z Optuny")

best_params = {
    'objective': 'multi:softprob',
    'num_class': num_classes,
    'max_depth': 9,
    'learning_rate': 0.02941429187811373,
    'n_estimators': 762,
    'subsample': 0.9442734741217061,
    'colsample_bytree': 0.6381509424315764,
    'min_child_weight': 8,
    'gamma': 3.657114364923018,
    'reg_alpha': 2.9018546110025554,
    'reg_lambda': 6.555612922885208,
    'random_state': 42,
    'eval_metric': ['mlogloss', 'merror']
}

mlflow.set_experiment('1_Klasifikace')

with mlflow.start_run():
    mlflow.log_params({k: v for k, v in best_params.items() if k != 'eval_metric'})
    mlflow.log_params({f'class_weight_{STATE_REVERSE[k]}': v for k, v in CLASS_WEIGHTS.items()})

    model = xgb.XGBClassifier(**best_params)
    eval_set = [(X_train_bal, y_train_bal), (X_test_scaled, y_test)]

    model.fit(
        X_train_bal, y_train_bal,
        sample_weight=sample_weight_train,
        eval_set=eval_set,
        verbose=False
    )

    # Kalibrace pravděpodobností
    from sklearn.model_selection import StratifiedKFold
    cal_X = scaler.transform(X_train.fillna(train_means))
    cal_y = y_train.values
    calibrated_model = CalibratedClassifierCV(model, cv=StratifiedKFold(n_splits=5), method='isotonic')
    calibrated_model.fit(cal_X, cal_y)

    # Threshold optimization
    from sklearn.metrics import f1_score as _f1, precision_score as _prec, recall_score as _rec
    RECALL_PRIORITY_CLASSES = {1, 2}   
    MIN_PRECISION_HYPO  = 0.65
    MIN_PRECISION_HYPER = 0.45       

    y_val_proba = calibrated_model.predict_proba(X_val_scaled)
    thresholds_opt = np.full(num_classes, 0.5)
    for cls_id in range(num_classes):
        true_bin = (y_val == cls_id).astype(int)
        if cls_id in RECALL_PRIORITY_CLASSES:
            min_prec = MIN_PRECISION_HYPO if cls_id == 1 else MIN_PRECISION_HYPER
            best_t, best_rec = 0.5, 0.0
            for t in np.arange(0.10, 0.85, 0.01):
                preds_bin = (y_val_proba[:, cls_id] >= t).astype(int)
                rec  = _rec(true_bin,  preds_bin, zero_division=0)
                prec = _prec(true_bin, preds_bin, zero_division=0)
                if prec >= min_prec and rec > best_rec:
                    best_rec, best_t = rec, t
            thresholds_opt[cls_id] = best_t
        else:
            best_t, best_f1 = 0.5, 0.0
            for t in np.arange(0.10, 0.85, 0.01):
                preds_bin = (y_val_proba[:, cls_id] >= t).astype(int)
                f = _f1(true_bin, preds_bin, zero_division=0)
                if f > best_f1:
                    best_f1, best_t = f, t
            thresholds_opt[cls_id] = best_t

    # Finální evaluace na TEST setu (s prahy z val setu)
    y_pred_proba = calibrated_model.predict_proba(X_test_scaled)

    # Uložení modelu
    joblib.dump(calibrated_model, os.path.join(RESULTS_DIR, 'model.pkl'))
    joblib.dump(scaler,           os.path.join(RESULTS_DIR, 'scaler.pkl'))
    joblib.dump(thresholds_opt,   os.path.join(RESULTS_DIR, 'thresholds.pkl'))

    adjusted_proba = y_pred_proba - thresholds_opt
    y_pred = np.argmax(adjusted_proba, axis=1)

    # Kompletní metriky
    from sklearn.metrics import (
        matthews_corrcoef, cohen_kappa_score, log_loss,
        roc_auc_score, average_precision_score, confusion_matrix
    )
    from sklearn.preprocessing import label_binarize as _lb
    y_test_bin_mlflow = _lb(y_test, classes=[0, 1, 2, 3])

    acc            = accuracy_score(y_test, y_pred)
    f1_macro_final = f1_score(y_test, y_pred, average='macro')
    f1_weighted    = f1_score(y_test, y_pred, average='weighted')
    f1_micro       = f1_score(y_test, y_pred, average='micro')
    mcc            = matthews_corrcoef(y_test, y_pred)
    kappa          = cohen_kappa_score(y_test, y_pred)
    logloss_val    = log_loss(y_test, y_pred_proba, labels=[0, 1, 2, 3])

    # AUC-ROC a AUPRC
    per_class_auc = {}
    per_class_ap  = {}
    for i, cls_name in enumerate(TARGET_NAMES):
        try:
            per_class_auc[cls_name] = roc_auc_score(y_test_bin_mlflow[:, i], y_pred_proba[:, i])
        except ValueError:
            per_class_auc[cls_name] = 0.0
        per_class_ap[cls_name] = average_precision_score(y_test_bin_mlflow[:, i], y_pred_proba[:, i])

    # Macro / Weighted AUC
    try:
        macro_auc    = roc_auc_score(y_test_bin_mlflow, y_pred_proba, average='macro', multi_class='ovr')
        weighted_auc = roc_auc_score(y_test_bin_mlflow, y_pred_proba, average='weighted', multi_class='ovr')
    except ValueError:
        macro_auc = weighted_auc = 0.0

    # specificity = TN / (TN + FP)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2, 3])
    specificity = {}
    for i, cls_name in enumerate(TARGET_NAMES):
        tp = cm[i, i]
        fn = cm[i, :].sum() - tp
        fp = cm[:, i].sum() - tp
        tn = cm.sum() - tp - fn - fp
        specificity[cls_name] = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    # MLflow logging
    mlflow.log_metric('accuracy', acc)
    mlflow.log_metric('f1_macro', f1_macro_final)
    mlflow.log_metric('f1_weighted', f1_weighted)
    mlflow.log_metric('f1_micro', f1_micro)
    mlflow.log_metric('mcc', mcc)
    mlflow.log_metric('cohen_kappa', kappa)
    mlflow.log_metric('log_loss', logloss_val)
    mlflow.log_metric('auc_macro', macro_auc)
    mlflow.log_metric('auc_weighted', weighted_auc)
    for cls_name in TARGET_NAMES:
        safe = cls_name.replace(' ', '_')
        mlflow.log_metric(f'auc_{safe}', per_class_auc[cls_name])
        mlflow.log_metric(f'ap_{safe}', per_class_ap[cls_name])
        mlflow.log_metric(f'specificity_{safe}', specificity[cls_name])

    mlflow.log_dict({TARGET_NAMES[i]: float(thresholds_opt[i]) for i in range(num_classes)},
                    'optimal_thresholds.json')

    report_dict = classification_report(
        y_test, y_pred,
        labels=[0, 1, 2, 3], target_names=TARGET_NAMES,
        zero_division=0, output_dict=True
    )
    mlflow.log_dict(report_dict, 'classification_report.json')

    # Export kompletní metriky do JSON
    all_metrics = {
        'accuracy': acc, 'f1_macro': f1_macro_final, 'f1_weighted': f1_weighted,
        'f1_micro': f1_micro, 'mcc': mcc, 'cohen_kappa': kappa, 'log_loss': logloss_val,
        'auc_macro': macro_auc, 'auc_weighted': weighted_auc,
        'per_class_auc': per_class_auc, 'per_class_ap': per_class_ap,
        'per_class_specificity': specificity,
    }
    import json as _json
    with open(os.path.join(RESULTS_DIR, 'all_metrics.json'), 'w', encoding='utf-8') as _f:
        _json.dump(all_metrics, _f, indent=2, ensure_ascii=False, default=float)

    mlflow.xgboost.log_model(
        model, 'xgboost_triage_model',
        pip_requirements=['xgboost', 'scikit-learn', 'pandas', 'numpy', 'imbalanced-learn']
    )
    print(f"     Accuracy:      {acc * 100:.2f} %")
    print(f"     F1 Makro:      {f1_macro_final:.4f}")
    print(f"     F1 Weighted:   {f1_weighted:.4f}")
    print(f"     MCC:           {mcc:.4f}")
    print(f"     Cohen Kappa:   {kappa:.4f}")
    print(f"     Log Loss:      {logloss_val:.4f}")
    print(f"     AUC Makro:     {macro_auc:.4f}")
    print(f"     AUC Weighted:  {weighted_auc:.4f}")
    print(f"\n     Per-class AUC-ROC:")
    for cls_name in TARGET_NAMES:
        print(f"       {cls_name:20s}  AUC={per_class_auc[cls_name]:.4f}  AP={per_class_ap[cls_name]:.4f}  Spec={specificity[cls_name]:.4f}")
    print("\n  Detailní report (testovací data – nevyvážená, reálná):")
    print(classification_report(y_test, y_pred, labels=[0, 1, 2, 3],
                                target_names=TARGET_NAMES, zero_division=0))

# VÝSTUPNÍ GRAFY – MODEL

print("\nGeneruji grafy výkonnosti modelu")

# Learning curve 
results = model.evals_result()
epochs  = len(results['validation_0']['mlogloss'])
x_axis  = range(epochs)

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(x_axis, results['validation_0']['mlogloss'], color='#1565C0', linewidth=2,
        label='Trénovací data (vážená)')
ax.plot(x_axis, results['validation_1']['mlogloss'], color='#E53935', linewidth=2,
        linestyle='--', label='Testovací data (reálná)')

ax.set_xlabel('Počet stromů (iterace)')
ax.set_ylabel('Log Loss')
ax.legend()
best_epoch = int(np.argmin(results['validation_1']['mlogloss']))
ax.axvline(best_epoch, color='gray', linestyle=':', alpha=0.8,
           label=f'Nejlepší iterace: {best_epoch}')
ax.legend()
save(fig, '04_learning_curve_logloss.png')

# Konfuzni matice
fig, axes = plt.subplots(1, 2, figsize=(16, 6))

disp_abs = ConfusionMatrixDisplay.from_predictions(
    y_test, y_pred, labels=[0, 1, 2, 3],
    display_labels=TARGET_NAMES,
    cmap='Blues', normalize=None, ax=axes[0]
)
axes[0].set_title('Absolutní počty')
axes[0].set_xlabel('Predikovaná třída')
axes[0].set_ylabel('Skutečná třída')

disp_norm = ConfusionMatrixDisplay.from_predictions(
    y_test, y_pred, labels=[0, 1, 2, 3],
    display_labels=TARGET_NAMES,
    cmap='Blues', normalize='true', ax=axes[1]
)
axes[1].set_title('Normovaná (recall per třída)')
axes[1].set_xlabel('Predikovaná třída')
axes[1].set_ylabel('Skutečná třída')

plt.tight_layout()
save(fig, '06_confusion_matrix.png')

report_df = pd.DataFrame(report_dict).T
class_report = report_df.loc[TARGET_NAMES, ['precision', 'recall', 'f1-score']]
class_report.index = TARGET_NAMES

# Classification report
fig, ax = plt.subplots(figsize=(8, 5))
sns.heatmap(class_report.astype(float), annot=True, fmt='.3f', cmap='RdYlGn',
            vmin=0, vmax=1, ax=ax, linewidths=0.5,
            cbar_kws={'label': 'Skóre (0–1)'})

ax.set_xlabel('Metrika')
ax.set_ylabel('Třída')
ax.tick_params(axis='x', rotation=0)
ax.tick_params(axis='y', rotation=0)

support_text = '  '.join([f"{cls}: n={int(report_dict[cls]['support'])}"
                           for cls in TARGET_NAMES])
fig.text(0.5, -0.04, f'Počty testovacích vzorků:  {support_text}',
         ha='center', fontsize=9, color='gray')

plt.tight_layout()
save(fig, '07_classification_report.png')

importances = model.feature_importances_
feat_imp = pd.Series(importances, index=X.columns).sort_values(ascending=True)

group_colors = []
for feat in feat_imp.index:
    if feat in ['acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV']:
        group_colors.append('#1565C0')
    elif feat in ['ethanol_Rs_R0']:
        group_colors.append('#6A1B9A')
    elif feat in ['temperature', 'humidity', 'pressure', 'flow_slm']:
        group_colors.append('#2E7D32')
    elif feat in ['age', 'weight', 'height', 'bmi', 'bmi_state_encoded', 'gender']:
        group_colors.append('#E65100')
    else:
        group_colors.append('#546E7A')

# Feature importance

fig, ax = plt.subplots(figsize=(10, 9))
bars = ax.barh(feat_imp.index, feat_imp.values, color=group_colors, edgecolor='white')

ax.set_xlabel('Skóre důležitosti (F-score)')

from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor='#1565C0', label='Senzor acetonu'),
    Patch(facecolor='#6A1B9A', label='Senzor ethanolu'),
    Patch(facecolor='#2E7D32', label='Fyzikální param. dechu'),
    Patch(facecolor='#E65100', label='Biometrie'),
    Patch(facecolor='#546E7A', label='Životní styl / ostatní'),
]
ax.legend(handles=legend_elements, loc='lower right', fontsize=9)
plt.tight_layout()
save(fig, '08_feature_importance_xgb.png')

y_test_bin = label_binarize(y_test, classes=[0, 1, 2, 3])

fig, ax = plt.subplots(figsize=(8, 7))
for i, (cls_name, color) in enumerate(zip(TARGET_NAMES, CLASS_COLORS)):
    fpr, tpr, _ = roc_curve(y_test_bin[:, i], y_pred_proba[:, i])
    roc_auc = auc(fpr, tpr)
    ax.plot(fpr, tpr, color=color, linewidth=2,
            label=f'{cls_name}  (AUC = {roc_auc:.3f})')

ax.plot([0, 1], [0, 1], 'k--', linewidth=1, alpha=0.6, label='Náhodný klasifikátor')

ax.set_xlabel('False Positive Rate (1 – Specificita)')
ax.set_ylabel('True Positive Rate (Sensitivita / Recall)')
ax.legend(loc='lower right')
ax.set_xlim([0.0, 1.0])
ax.set_ylim([0.0, 1.02])
save(fig, '11_roc_ovr.png')

fig, ax = plt.subplots(figsize=(8, 7))
for i, (cls_name, color) in enumerate(zip(TARGET_NAMES, CLASS_COLORS)):
    precision, recall, _ = precision_recall_curve(y_test_bin[:, i], y_pred_proba[:, i])
    ap = average_precision_score(y_test_bin[:, i], y_pred_proba[:, i])
    ax.plot(recall, precision, color=color, linewidth=2,
            label=f'{cls_name}  (AP = {ap:.3f})')

ax.set_xlabel('Recall (Citlivost)')
ax.set_ylabel('Precision (Přesnost)')
ax.legend(loc='upper right')
ax.set_xlim([0.0, 1.0])
ax.set_ylim([0.0, 1.05])
save(fig, '12_pr_curve.png')

fig, ax = plt.subplots(figsize=(8, 7))
for i, (cls_name, color) in enumerate(zip(TARGET_NAMES, CLASS_COLORS)):
    fraction_of_positives, mean_predicted = calibration_curve(
        y_test_bin[:, i], y_pred_proba[:, i], n_bins=10, strategy='uniform'
    )
    ax.plot(mean_predicted, fraction_of_positives, marker='o', linewidth=2,
            color=color, label=cls_name)

ax.plot([0, 1], [0, 1], 'k--', linewidth=1, alpha=0.6, label='Perfektní kalibrace')

ax.set_xlabel('Průměrná predikovaná pravděpodobnost')
ax.set_ylabel('Skutečná frekvence pozitivních')
ax.legend(loc='upper left')
save(fig, '14_calibration_curve.png')
