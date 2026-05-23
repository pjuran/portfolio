import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import joblib
import pandas as pd
import numpy as np
import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta

from Database import CDatabase
from Email import CEmail

DB_HOST = ""
DB_PORT = ""
DB_USER = ""
DB_PASS = ""
DB_NAME = ""

db = CDatabase(DB_HOST, DB_PORT, DB_USER, DB_PASS, DB_NAME)
email = CEmail(database=db)

# KONFIGURACE JWT (AUTH)
SECRET_KEY = ""
ALGORITHM = ""
ACCESS_TOKEN_EXPIRE_MINUTES = ""
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# KONFIGURACE ML MODELŮ
models = {}

CLASS_LABELS = ["Normální", "Hypoglykémie", "Hyperglykémie", "Intoxikace"]
CLASS_STATUS  = ["normal",   "warning",      "danger",        "danger"]

# Sloupce načítané z tabulky measurement
# Pořadí musí přesně odpovídat pořadí sloupců v DB tabulce measurement
# (ověřeno přes \d measurement v psql)
MEASUREMENT_FULL_COLS = [
    "id", "timestamp", "temperature", "humidity", "pressure", "flow_slm",
    "age", "weight", "height", "disease", "insulin", "lastmeal", "foodtype",
    "diet", "sports", "smoking", "glucose", "fasting", "gender", "stress",
    "bmi", "acetone_ppm", "ethanol_ppm", "acetone_baseline_mV",
    "acetone_diff_mV", "acetone_peak_mV", "ethanol_Rs_R0"
]

# FEATURE ENGINEERING

def _bmi_state(bmi: float) -> int:
    """
    Zakóduje hodnotu BMI do kategoriální třídy.
    - bmi: Vypočtená hodnota BMI
    - vrací int: Kategorie (0 = podváha, 1 = normální, 2 = nadváha, 3-5 = obezita různých stupňů)
    """
    if bmi < 18.5:  return 0
    if bmi <= 24.9: return 1
    if bmi < 29.9:  return 2
    if bmi < 34.9:  return 3
    if bmi < 39.9:  return 4
    return 5


def build_triage_regression_df(row: dict) -> pd.DataFrame:
    """
    Vytvoří feature set pro Triage (Klasifikace - Model 1) a Regresi glukózy (Model 2).
    - row: dict s daty ze senzoru a dotazníku
    - vrací pd.DataFrame: Dataframe o 1 řádku obsahující všechny potřebné features
    """

    # Extrakce a konverze základních hodnot (ošetření None pomocí "or 0")
    age      = float(row.get('age', 0) or 0)
    weight   = float(row.get('weight', 0) or 0)
    height   = float(row.get('height', 0) or 0)
    bmi      = float(row.get('bmi', 0) or 0)
    disease  = int(row.get('disease', 0) or 0)
    insulin  = int(row.get('insulin', 0) or 0)
    lastmeal = int(row.get('lastmeal', 0) or 0)
    foodtype = int(row.get('foodtype', 0) or 0)
    diet     = int(row.get('diet', 0) or 0)
    sports   = int(row.get('sports', 0) or 0)
    smoking  = int(row.get('smoking', 0) or 0)
    fasting  = int(row.get('fasting', 0) or 0)
    gender   = int(row.get('gender', 0) or 0)
    stress   = float(row.get('stress', 0) or 0)

    # Environmentální a senzorová data s fallback hodnotami
    temp     = float(row.get('temperature') or 33.7)
    humidity = float(row.get('humidity')    or 92.0)
    pressure = float(row.get('pressure')    or 990.0)
    flow_slm = float(row.get('flow_slm', 0) or 0)
    peak_mV  = float(row.get('acetone_peak_mV', 0) or 0)

    # Čtení raw dat z DB. Pokud chybí, dopočítají se z peak_mV (fallback logika z Qt).
    diff_mV     = float(row.get('acetone_diff_mV') or 0)
    baseline_mV = float(row.get('acetone_baseline_mV') or 0)
    if diff_mV == 0 and baseline_mV == 0:
        abs_peak    = abs(peak_mV)
        diff_mV     = max(-0.8919 * abs_peak + 294.75, 1.0)
        baseline_mV = -0.1457 * abs_peak - 281.06
    ethanol_Rs_R0 = float(row.get('ethanol_Rs_R0') or row.get('ethanol_ratio') or 1.0)

    # Kódování BMI
    bmi_enc = _bmi_state(bmi)

    # Výpočet syntetických features (musí přesně odpovídat tréninkovému skriptu)
    acetone_ratio       = diff_mV / (abs(baseline_mV) + 1e-3)
    log_acetone_diff    = np.log1p(max(diff_mV, 0))
    log_acetone_peak    = np.log1p(abs(peak_mV))
    ethanol_conductance = 1.0 / (ethanol_Rs_R0 + 1e-3)
    acetone_x_ethanol   = peak_mV * ethanol_conductance
    insulin_fasting     = insulin * fasting
    sports_lastmeal     = sports * lastmeal
    age_bmi             = age * bmi / 100
    has_diabetes        = 1 if disease > 0 else 0
    young_no_insulin    = 1 if (age < 30 and insulin == 0) else 0
    age_ethanol         = age * ethanol_Rs_R0 / 100.0
    diff_per_age        = diff_mV / (age + 1)

    # Sestavení finálního DataFramu
    return pd.DataFrame([{
        'age': age, 'weight': weight, 'height': height, 'bmi': bmi,
        'disease': disease, 'insulin': insulin, 'lastmeal': lastmeal,
        'foodtype': foodtype, 'diet': diet, 'sports': sports,
        'smoking': smoking, 'fasting': fasting, 'gender': gender, 'stress': stress,
        'temperature': temp, 'humidity': humidity, 'pressure': pressure,
        'flow_slm': flow_slm,
        'acetone_baseline_mV': baseline_mV,
        'acetone_diff_mV':     diff_mV,
        'acetone_peak_mV':     peak_mV,
        'ethanol_Rs_R0':       ethanol_Rs_R0,
        'bmi_state_encoded':   bmi_enc,
        'acetone_ratio':       acetone_ratio,
        'log_acetone_diff':    log_acetone_diff,
        'log_acetone_peak':    log_acetone_peak,
        'ethanol_conductance': ethanol_conductance,
        'acetone_x_ethanol':   acetone_x_ethanol,
        'insulin_fasting':     insulin_fasting,
        'sports_lastmeal':     sports_lastmeal,
        'age_bmi':             age_bmi,
        'has_diabetes':        has_diabetes,
        'young_no_insulin':    young_no_insulin,
        'age_ethanol':         age_ethanol,
        'diff_per_age':        diff_per_age
    }])


def build_anomaly_df(row: dict) -> pd.DataFrame:
    """
    Vytvoří feature set pro Isolation Forest (Detekce anomálií - Model 3).
    - row: dict s daty
    - vrací pd.DataFrame: Dataframe připravený pro Isolation Forest
    """

    # Extrakce a dopočet acetonových features (podobně jako v triage)
    peak_mV     = float(row.get('acetone_peak_mV', 0) or 0)
    diff_mV     = float(row.get('acetone_diff_mV') or 0)
    baseline_mV = float(row.get('acetone_baseline_mV') or 0)
    if diff_mV == 0 and baseline_mV == 0:
        abs_peak    = abs(peak_mV)
        diff_mV     = max(-0.8919 * abs_peak + 294.75, 1.0)
        baseline_mV = -0.1457 * abs_peak - 281.06
    return pd.DataFrame([{
        'age':    float(row.get('age', 0) or 0),
        'weight': float(row.get('weight', 0) or 0),
        'height': float(row.get('height', 0) or 0),
        'bmi':    float(row.get('bmi', 0) or 0),
        'insulin':   int(row.get('insulin', 0) or 0),
        'lastmeal':  int(row.get('lastmeal', 0) or 0),
        'foodtype':  int(row.get('foodtype', 0) or 0),
        'diet':      int(row.get('diet', 0) or 0),
        'sports':    int(row.get('sports', 0) or 0),
        'smoking':   int(row.get('smoking', 0) or 0),
        'fasting':   int(row.get('fasting', 0) or 0),
        'gender':    int(row.get('gender', 0) or 0),
        'stress':    float(row.get('stress', 0) or 0),
        'temperature': float(row.get('temperature', 0) or 0),
        'humidity':    float(row.get('humidity', 0) or 0),
        'pressure':    float(row.get('pressure', 0) or 0),
        'flow_slm':    float(row.get('flow_slm', 0) or 0),
        'acetone_baseline_mV': baseline_mV,
        'acetone_diff_mV':     diff_mV,
        'acetone_peak_mV':     peak_mV,
        'ethanol_Rs_R0':       float(row.get('ethanol_Rs_R0', 1.0) or 1.0),
    }])


def build_cluster_df(row: dict) -> pd.DataFrame:
    """
    Vytvoří feature set pro K-Means (Shluková analýza - Model 4).
    - row: dict s daty
    - vrací pd.DataFrame: Dataframe s features pro clustering
    """

    # Získání raw dat
    peak_mV     = float(row.get('acetone_peak_mV', 0) or 0)
    diff_mV     = float(row.get('acetone_diff_mV') or 0)
    baseline_mV = float(row.get('acetone_baseline_mV') or 0)
    if diff_mV == 0 and baseline_mV == 0:
        abs_peak    = abs(peak_mV)
        diff_mV     = max(-0.8919 * abs_peak + 294.75, 1.0)
        baseline_mV = -0.1457 * abs_peak - 281.06

    ethanol_Rs_R0 = float(row.get('ethanol_Rs_R0', 1.0) or row.get('ethanol_ratio', 1.0) or 1.0)
    bmi           = float(row.get('bmi', 0) or 0)
    stress        = float(row.get('stress', 0) or 0)
    age           = float(row.get('age', 0) or 0)
    weight        = float(row.get('weight', 0) or 0)

    # Imputace chybějících hodnot pomocí průměrů z tréninkového setu
    means = models.get('cluster_means')
    if means is not None:
        if age           <= 0: age           = float(means.get('age',                 age))
        if weight        <= 0: weight        = float(means.get('weight',              weight))
        if stress        <= 0: stress        = float(means.get('stress',              stress))
        if bmi           <= 0: bmi           = float(means.get('bmi',                 bmi))
        if baseline_mV   == 0: baseline_mV   = float(means.get('acetone_baseline_mV', baseline_mV))
        if diff_mV       == 0: diff_mV       = float(means.get('acetone_diff_mV',     diff_mV))
        if peak_mV       == 0: peak_mV       = float(means.get('acetone_peak_mV',     peak_mV))
        if ethanol_Rs_R0 <= 0: ethanol_Rs_R0 = float(means.get('ethanol_Rs_R0',       ethanol_Rs_R0))

    # Tvorba odvozených features specifických pro shlukování
    log_ethanol_Rs_R0 = np.log1p(ethanol_Rs_R0)
    metabolic_load    = bmi * stress              # T2 profil
    ketosis_indicator = np.log1p(max(diff_mV, 0)) # T1 profil

    return pd.DataFrame([{
        'age':                 age,
        'weight':              weight,
        'stress':              stress,
        'acetone_baseline_mV': baseline_mV,
        'acetone_diff_mV':     diff_mV,
        'acetone_peak_mV':     peak_mV,
        'log_ethanol_Rs_R0':   log_ethanol_Rs_R0,
        'metabolic_load':      metabolic_load,
        'ketosis_indicator':   ketosis_indicator,
    }])


def run_all_models(row: dict) -> dict:
    """
    Spustí postupně validaci pravidel a všechny 4 ML modely na zadaných datech.
    - row: dict s daty ze senzoru
    - vrací dict: Kompletní výsledky klasifikace, regrese, detekce anomálií a shlukování
    """

    # Inicializace výstupního slovníku s defaultními hodnotami
    result = {
        'classification_label': 'N/A', 'classification_status': 'info',
        'confidence': 0.0, 'probabilities': [],
        'glucose_prediction': None,
        'is_anomaly': False, 'anomaly_score': 0.0,
        'cluster': -1
    }

    # Získání nezbytných senzorových dat pro pravidlovou kontrolu anomálií
    peak_mV     = float(row.get('acetone_peak_mV', 0) or 0)
    baseline_mV = float(row.get('acetone_baseline_mV', 0) or 0)
    diff_mV     = float(row.get('acetone_diff_mV', 0) or 0)
    ethanol_r   = float(row.get('ethanol_Rs_R0') or row.get('ethanol_ratio') or 0)
    ethanol_ppm = float(row.get('ethanol_ppm', 0) or 0)
    flow        = float(row.get('flow_slm', 0) or 0)
    temp        = float(row.get('temperature', 0) or 0)
    humi        = float(row.get('humidity', 0) or 0)
    press       = float(row.get('pressure', 0) or 0)

    anomaly_reasons = []

    # Aceton senzor – kompletní výpadek
    if peak_mV == 0.0 and baseline_mV == 0.0 and diff_mV == 0.0:
        anomaly_reasons.append('acetone_sensor_dead')

    # Ethanol senzor – výpadek (nuly)
    if ethanol_r == 0.0 and ethanol_ppm == 0.0:
        anomaly_reasons.append('ethanol_sensor_dead')

    # Ethanol senzor – mimo rozsah (saturace)
    if ethanol_ppm > 2000 or (0 < ethanol_r < 0.12):
        anomaly_reasons.append('ethanol_out_of_range')

    # Průtokoměr – výpadek
    if flow < 5.0 or flow > 200.0:
        anomaly_reasons.append('flow_sensor_dead')

    # Environmentální senzory – výpadek
    if temp == 0.0 or humi == 0.0 or press == 0.0:
        anomaly_reasons.append('env_sensor_dead_1')

    # Environmentální senzory – chyba 2
    if temp < 10.0 or humi < 5.0 or press < 100.0:
        anomaly_reasons.append('env_sensor_dead_2')

    # Environmentální senzory – chyba 3
    if temp > 40.0 or humi > 100.0 or press > 1300.0:
        anomaly_reasons.append('env_sensor_dead_3')

    # Pokud pravidla odhalí kritickou chybu, označíme jako anomálii
    if anomaly_reasons:
        result['is_anomaly'] = True
        result['anomaly_score'] = -1.0  # extrémní score -> jasná anomálie
        result['classification_label'] = 'N/A'
        print(f"[Sanity] Pravidlová anomálie: {', '.join(anomaly_reasons)}")
        return result

    # Klasifikační model
    try:
        df = build_triage_regression_df(row)
        feat_cols = models['triage_scaler'].feature_names_in_
        X_sc = models['triage_scaler'].transform(df.reindex(columns=feat_cols, fill_value=0))
        probs = models['triage'].predict_proba(X_sc)[0]

        # Úprava prahů pravděpodobnosti pro konkrétní třídy
        thresh = models.get('triage_thresh', np.full(len(probs), 0.5))
        adjusted = probs - thresh
        idx = int(adjusted.argmax())
        result['classification_label'] = CLASS_LABELS[idx] if idx < len(CLASS_LABELS) else 'N/A'
        result['classification_status'] = CLASS_STATUS[idx] if idx < len(CLASS_STATUS) else 'info'
        result['confidence'] = round(float(probs[idx]) * 100, 1)
        result['probabilities'] = probs.tolist()
    except Exception as e:
        print(f"Klasifikace: {e}") # Debug
        result['classification_label'] = 'Chyba modelu'

    # Regresní model
    GLUCOSE_COLS = [
        'temperature', 'humidity', 'pressure', 'flow_slm',
        'age', 'weight', 'height', 'disease', 'insulin', 'lastmeal', 'foodtype',
        'diet', 'sports', 'smoking', 'fasting', 'gender', 'stress', 'bmi',
        'acetone_baseline_mV', 'acetone_diff_mV', 'acetone_peak_mV',
        'ethanol_Rs_R0', 'bmi_state_encoded',
        'acetone_ratio', 'log_acetone_diff', 'log_acetone_peak',
        'ethanol_conductance', 'acetone_x_ethanol',
        'insulin_fasting', 'sports_lastmeal', 'age_bmi',
    ]
    try:
        df = build_triage_regression_df(row)
        X_arr = df.reindex(columns=GLUCOSE_COLS, fill_value=0).values
        result['glucose_prediction'] = round(float(models['glucose'].predict(X_arr)[0]), 2)
    except Exception as e:
        print(f"Regrese: {e}") # Debug

    # Detekce anomálií
    try:
        df = build_anomaly_df(row)
        feat_cols = models['anomaly_scaler'].feature_names_in_
        X_sc = models['anomaly_scaler'].transform(df.reindex(columns=feat_cols, fill_value=0))
        result['is_anomaly'] = bool(models['anomaly'].predict(X_sc)[0] == -1)
        result['anomaly_score'] = round(float(models['anomaly'].decision_function(X_sc)[0]), 4)
    except Exception as e:
        print(f"Detekce anomálií: {e}") # Debug

    # Shluková analýza
    try:
        df = build_cluster_df(row)
        feat_cols = models['cluster_scaler'].feature_names_in_
        X_sc = models['cluster_scaler'].transform(df.reindex(columns=feat_cols, fill_value=0))

        # K-Means vždy vrací nejbližší shluk (žádný práh).
        cluster_id = int(models['cluster'].predict(X_sc)[0])

        # Mapování ID shluku na textovou reprezentaci
        result['cluster'] = models.get('cluster_map', {}).get(cluster_id, "Neznámý profil")

    except Exception as e:
        print(f"Shluková analýza: {e}") # Debug
        result['cluster'] = "Chyba"

    return result

# Lifespan aplikace
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Zajišťuje správu prostředků při startu a ukončení FastAPI serveru.
    - Otevře DB připojení.
    - Načte do paměti všechny naklonované modely z disku.
    - Spustí asynchronní TCP server pro Qt klienty na portu 12345.
    - app: Instance FastAPI
    """

    db.connect_to_database()

    # Cesta ke složce s natrénovanými modely
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Machine learning'))
    try:
        models['triage']         = joblib.load(f"{base}/1_results/model.pkl")
        models['triage_scaler']  = joblib.load(f"{base}/1_results/scaler.pkl")
        models['triage_thresh']  = joblib.load(f"{base}/1_results/thresholds.pkl")
        models['glucose']        = joblib.load(f"{base}/2_results/model_regressor.pkl")
        models['anomaly']        = joblib.load(f"{base}/3_results/model_isolation_forest.pkl")
        models['anomaly_scaler'] = joblib.load(f"{base}/3_results/scaler_isolation_forest.pkl")
        models['cluster']        = joblib.load(f"{base}/4_results/kmeans_model.pkl")
        models['cluster_scaler'] = joblib.load(f"{base}/4_results/scaler.pkl")
        models['cluster_map']    = joblib.load(f"{base}/4_results/cluster_map.pkl")

        try:
            models['cluster_means'] = joblib.load(f"{base}/4_results/train_means_clust.pkl")
        except FileNotFoundError as e:
            print(f"rain_means_clust.pkl chybí: {e}") # Debug
        print("Všechny modely načteny.") # Debug
    except Exception as e:
        print(f"Chyba: {e}") # Debug

    # Spuštění TCP serveru na pozadí
    server = await asyncio.start_server(handle_qt_client, '0.0.0.0', 12345, reuse_port=True)
    print('Naslouchám na portu 12345') # Debug

    # Zde běží samotná FastAPI aplikace
    yield

    # Úklid při ukončení
    server.close()
    await server.wait_closed()
    db.close_db_connection()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"],
)

# TCP SPOJENÍ

async def handle_qt_client(reader, writer):
    """
    Obsluhuje příchozí data z Qt klienta přes TCP socket.
    - Dekóduje JSON payload.
    - Zapisuje data o měření a stavech baterie do PostgreSQL.
    - Odesílá notifikační e-mail v případě úspěšného uložení.
    - reader: asyncio.StreamReader pro čtení dat ze sítě
    - writer: asyncio.StreamWriter pro zápis odpovědi
    """

    addr = writer.get_extra_info('peername')
    print(f"Připojení: {addr}") # Debug
    while True:
        try:
            data = await reader.read(8192)
            if not data:
                break
            try:
                payload = json.loads(data.decode('utf-8'))
                print(f"JSON přijat: {len(payload)} klíčů") # Debug
                
                # Příprava sloupců a dat pro tabulku measurement
                cols_to_insert = [c for c in MEASUREMENT_FULL_COLS if c not in ('id', 'timestamp')]
                
                from datetime import datetime
                vals = [datetime.now()]
                
                # Vytáhnu data buď z vnořeného questionnaire nebo přímo z payloadu
                ques = payload.get('questionnaire', {})
                
                # Mapování přijatých hodnot na databázové sloupce
                for col in cols_to_insert:
                    if col in ques:
                        val = ques.get(col)
                    elif col == 'acetone_peak_mV':
                        val = payload.get('acetone_peak')
                    elif col == 'acetone_baseline_mV':
                        val = payload.get('acetone_baseline')
                    elif col == 'acetone_diff_mV':
                        val = payload.get('acetone_diff')
                    elif col == 'flow_slm':
                        val = payload.get('flow')
                    elif col == 'ethanol_Rs_R0':
                        val = payload.get('ethanol_ratio')
                    else:
                        val = payload.get(col, None)
                    vals.append(val)

                cols_name = "timestamp, " + ", ".join(cols_to_insert)
                placeholders = ", ".join(["%s"] * len(vals))
                
                # Vložení záznamu a získání unikátního ID pro vázané tabulky
                query = f"INSERT INTO measurement ({cols_name}) VALUES ({placeholders}) RETURNING id"
                
                # Zápis do measurement a získání vygenerovaného id
                measurement_id = db.send_record_to_db(query, tuple(vals))

                # Pokud se záznam vytvořil, ukládám data o senzorech a posílám email
                if measurement_id:
                    # Uložení senzorových detailů
                    battery   = payload.get('battery', {})
                    primary   = payload.get('primary_measurement', {})
                    secondary = payload.get('secondary_measurement', {})

                    sensor_tuple = (
                        measurement_id,
                        int(battery.get('percentage', 0)),
                        float(battery.get('temperature_1', 0.0)),
                        float(battery.get('temperature_2', 0.0)),
                        float(primary.get('bus_voltage_V', 0.0)),
                        float(primary.get('current_mA', 0.0)),
                        float(primary.get('power_mW', 0.0)),
                        float(secondary.get('CH1_bus_voltage_V', 0.0)),
                        float(secondary.get('CH1_current_mA', 0.0)),
                        float(secondary.get('CH1_power_mW', 0.0)),
                        float(secondary.get('CH2_bus_voltage_V', 0.0)),
                        float(secondary.get('CH2_current_mA', 0.0)),
                        float(secondary.get('CH2_power_mW', 0.0)),
                        float(secondary.get('CH3_bus_voltage_V', 0.0)),
                        float(secondary.get('CH3_current_mA', 0.0)),
                        float(secondary.get('CH3_power_mW', 0.0)),
                    )

                    db.send_record_to_db(
                        """INSERT INTO sensor_details (
                            measurement_id,
                            battery_percentage, battery_temp1, battery_temp2,
                            primary_bus_voltage, primary_current, primary_power,
                            ch1_bus_voltage, ch1_current, ch1_power,
                            ch2_bus_voltage, ch2_current, ch2_power,
                            ch3_bus_voltage, ch3_current, ch3_power
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        sensor_tuple
                    )
                    print(f"sensor_details uloženy pro measurement_id={measurement_id}")

                    # Odesílání emailové notifikace (využívá instanci třídy CEmail)
                    try:
                        ques = payload.get('questionnaire', {})
                        measurement_tuple_for_email = (
                            measurement_id,
                            float(payload.get('temperature', 0.0)),
                            float(payload.get('humidity', 0.0)),
                            float(payload.get('pressure', 0.0)),
                            float(payload.get('flow', 0.0)),
                            int(ques.get('age', 0)),
                            float(ques.get('weight', 0.0)),
                            float(ques.get('height', 0.0)),
                            int(ques.get('disease', 0)),
                            int(ques.get('insulin', 0)),
                            int(ques.get('lastmeal', 0)),
                            int(ques.get('foodtype', 0)),
                            int(ques.get('diet', 0)),
                            int(ques.get('sports', 0)),
                            int(ques.get('smoking', 0)),
                            float(ques.get('glucose', 0.0)),
                            int(ques.get('fasting', 0)),
                            int(ques.get('gender', 0)),
                            float(ques.get('stress', 0.0)),
                            float(ques.get('bmi', 0.0)),
                            float(ques.get('acetone_ppm', 0.0)),
                            float(ques.get('ethanol_ppm', 0.0)),
                            float(payload.get('acetone_baseline', 0.0)),
                            float(payload.get('acetone_diff', 0.0)),
                            float(payload.get('acetone_peak', 0.0)),
                            float(payload.get('ethanol_ratio', 0.0)),
                        )
                        email.send_email(measurement_tuple_for_email)
                    except Exception as mail_err:
                        print(f"Email se nepodařilo odeslat: {mail_err}") # Debug
                else:
                    print("Chyba: Zápis do databáze selhal, přeskočeno ukládání senzorů a odesílání e-mailu.") # Debug

                # Potvrzení klientovi o přijetí dat
                writer.write(b"OK\n")
                await writer.drain()

            except json.JSONDecodeError:
                print(f"Neparsovatelná data, délka {len(data)}")
        except (ConnectionResetError, Exception) as e:
            print(f"Chyba: {e}")
            break

    # Úklid spojení
    writer.close()
    await writer.wait_closed()

# AUTH

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class LoginRequest(BaseModel):
    email: str
    password: str

def authenticate_user(email: str, password: str):
    """
    Ověří přihlašovací údaje uživatele vůči databázi.
    - email: Přihlašovací email
    - password: Heslo v plain-textu (ověřuje se proti bcrypt hashi)
    - vrací dictionary uživatele při úspěchu, jinak False
    """

    row = db.fetch_record_from_db(
        "SELECT id, email, password_hash FROM users WHERE email = %s", (email,)
    )
    if not row:
        return False
    uid, db_email, pw_hash = row
    if not pwd_context.verify(password, pw_hash):
        return False
    return {"id": uid, "email": db_email, "role": "doctor", "name": db_email.split('@')[0]}

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    """
    Vytvoří JWT token.
    - data: Data pro payload (subject, role, atd.)
    - expires_delta: Doba exspirace
    - vrací str: Zapsaný a podepsaný JWT token
    """

    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/api/auth/login", response_model=Token)
async def login(req: LoginRequest):
    """
    API endpoint pro přihlášení (Generuje JWT).
    - req: LoginRequest objekt (email, password)
    - vrací Token: JWT token model
    """

    user = authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Nesprávný email nebo heslo",
                            headers={"WWW-Authenticate": "Bearer"})
    token = create_access_token(
        {"sub": user["email"], "role": user["role"]},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": token, "token_type": "bearer", "user": user}

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Validátor tokenu, slouží jako middleware v FastAPI závislostech.
    - token: JWT token přijatý z headeru
    - vrací dict: Informace o aktuálním uživateli
    """

    exc = HTTPException(status_code=401, detail="Neplatné přihlášení",
                        headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise exc
    except JWTError:
        raise exc
    row = db.fetch_record_from_db("SELECT id, email FROM users WHERE email = %s", (email,))
    if not row:
        raise exc
    return {"id": row[0], "email": row[1], "role": "doctor"}


# DASHBOARD ENDPOINTY

def _fetch_measurements(limit: int) -> list[dict]:
    """
    Pomocná funkce k vytažení posledních N záznamů jako list slovníků.
    - limit: Počet řádků
    - vrací list[dict]: Seznam řádků s názvy sloupců jako klíči
    """

    db.m_cursor.execute(
        f"SELECT {', '.join(MEASUREMENT_FULL_COLS)} FROM measurement ORDER BY timestamp DESC LIMIT %s",
        (limit,)
    )
    return [dict(zip(MEASUREMENT_FULL_COLS, r)) for r in db.m_cursor.fetchall()]


@app.get("/api/kpi")
async def get_kpi(current_user: dict = Depends(get_current_user)):
    """
    Získá KPI údaje posledního měření pro hlavní panel dashboardu.
    - current_user: Zajišťuje autorizaci
    - vrací dict: Agregovaná data pro KPI vizualizaci
    """

    rows = _fetch_measurements(1)
    if not rows:
        return {
            "glucose":        {"value": "N/A", "unit": "mmol/l", "trend": "up", "trendValue": "", "status": "info"},
            "classification": {"value": "Žádná data v DB", "status": "info"},
            "confidence":     {"value": 0, "unit": "%", "trend": "up", "trendValue": "", "status": "info"}
        }
    row = rows[0]
    ml = run_all_models(row)
    glucose_val = ml['glucose_prediction'] if ml['glucose_prediction'] is not None \
                  else round(float(row.get('glucose') or 0), 1)
    return {
        "glucose":        {"value": glucose_val, "unit": "mmol/l", "trend": "up", "trendValue": "", "status": "normal"},
        "classification": {"value": ml['classification_label'], "status": ml['classification_status']},
        "confidence":     {"value": ml['confidence'], "unit": "%", "trend": "up", "trendValue": "", "status": "info"}
    }


@app.get("/api/glucose-time-series")
async def get_glucose_time_series(current_user: dict = Depends(get_current_user)):
    """
    Poskytuje data pro graf historie glukózy (Posledních 20 záznamů).
    - current_user: Zajišťuje autorizaci
    - vrací list[dict]: Čas, reálná a predikovaná hodnota glukózy
    """

    rows = _fetch_measurements(20)
    result = []

    # Obrácení pole pro správné zobrazení časové osy
    for row in reversed(rows):
        ml = run_all_models(row)
        result.append({
            "time":      row['timestamp'].strftime("%H:%M") if row['timestamp'] else "",
            "real":      round(float(row['glucose']), 2) if row.get('glucose') else None,
            "predicted": ml['glucose_prediction']
        })
    return result


@app.get("/api/sensor-data")
async def get_sensor_data(current_user: dict = Depends(get_current_user)):
    """
    Poskytuje data pro grafování senzorových metrik (Posledních 30 záznamů).
    - current_user: Zajišťuje autorizaci
    - vrací list[dict]: Surová senzorová a environmentální data s časovým razítkem
    """

    db.m_cursor.execute("""
        SELECT timestamp, acetone_peak_mV, humidity, temperature, flow_slm
        FROM measurement ORDER BY timestamp DESC LIMIT 30
    """)
    rows = db.m_cursor.fetchall()
    return [
        {
            "time":        r[0].strftime("%H:%M") if r[0] else str(i),
            "tgs1820":     round(float(r[1] or 0), 1),
            "humidity":    round(float(r[2] or 0), 1),
            "temperature": round(float(r[3] or 0), 1),
            "flow":        round(float(r[4] or 0), 2),
        }
        for i, r in enumerate(reversed(rows))
    ]


@app.get("/api/feature-importance")
async def get_feature_importance(current_user: dict = Depends(get_current_user)):
    """
    Vytáhne aktuální Feature Importances ze stromového modelu Triage (Model 1).
    - current_user: Zajišťuje autorizaci
    - vrací list[dict]: Název feature a její síla
    """

    try:
        # Přístup k nativnímu estimatoru pod CalibratedClassifierCV
        base_est = models['triage'].calibrated_classifiers_[0].estimator
        names = models['triage'].feature_names_in_
        imps  = base_est.feature_importances_
        # Seřazení a limit na Top 10
        pairs = sorted(zip(names, imps), key=lambda x: x[1], reverse=True)[:10]
        return [{"name": n, "importance": round(float(v), 4)} for n, v in pairs]
    except Exception as e:
        print(f"[feature-importance] {e}")
        return []


@app.get("/api/history")
async def get_history(current_user: dict = Depends(get_current_user)):
    """
    Zkompletuje plnohodnotnou historii posledních 50 záznamů.
    - current_user: Zajišťuje autorizaci
    - vrací list[dict]: Detailní historie pro tabulkové zobrazení v UI
    """

    rows = _fetch_measurements(50)
    result = []
    for row in rows:
        ml = run_all_models(row)
        result.append({
            "id":               str(row['id']),
            "time":             row['timestamp'].strftime("%Y-%m-%d %H:%M:%S") if row['timestamp'] else "",
            "patientId":        f"M-{row['id']}",
            "acetone_baseline": round(float(row.get('acetone_baseline_mV') or 0), 1),
            "acetone_diff":     round(float(row.get('acetone_diff_mV') or 0), 1),
            "acetone_peak":     round(float(row.get('acetone_peak_mV') or 0), 1),
            "ethanol_ratio":    round(float(row.get('ethanol_Rs_R0') or 0), 3),
            "flow":             round(float(row.get('flow_slm') or 0), 2),
            "age":              int(row.get('age') or 0),
            "weight":           round(float(row.get('weight') or 0), 1),
            "height":           round(float(row.get('height') or 0), 1),
            "acetone_ppm":      round(float(row.get('acetone_ppm') or 0), 2),
            "ethanol_ppm":      round(float(row.get('ethanol_ppm') or 0), 2),
            "temperature":      round(float(row.get('temperature') or 0), 1),
            "humidity":         round(float(row.get('humidity') or 0), 1),
            "glucose_real":     round(float(row.get('glucose') or 0), 2),
            "glucose_pred":     ml['glucose_prediction'],
            "prediction":       ml['classification_label'],
            "status":           ml['classification_status'],
            "confidence":       ml['confidence'],
            "is_anomaly":       ml['is_anomaly'],
            "anomaly_score":    ml['anomaly_score'],
            "cluster":          ml['cluster'],
            "disease":          int(row.get('disease') or 0),
            "tgs1820_peak":     round(float(row.get('acetone_peak_mV') or 0), 1),
        })
    return result

# PREDICT ENDPOINTY

@app.post("/api/predict/classification")
async def predict_classification(data: dict, current_user: dict = Depends(get_current_user)):
    """ Manuální inference klasifikátoru ze zaslaných dat. """
    ml = run_all_models(data)
    return {"label": ml['classification_label'], "probabilities": ml['probabilities'], "confidence": ml['confidence']}

@app.post("/api/predict/regression")
async def predict_regression(data: dict, current_user: dict = Depends(get_current_user)):
    """ Manuální inference predikce glukózy ze zaslaných dat. """
    ml = run_all_models(data)
    return {"glucose_prediction": ml['glucose_prediction']}

@app.post("/api/predict/anomaly")
async def predict_anomaly(data: dict, current_user: dict = Depends(get_current_user)):
    """ Manuální inference detekce anomálií ze zaslaných dat. """
    ml = run_all_models(data)
    return {"is_anomaly": ml['is_anomaly'], "anomaly_score": ml['anomaly_score']}

@app.post("/api/predict/cluster")
async def predict_cluster(data: dict, current_user: dict = Depends(get_current_user)):
    """ Manuální inference shlukové analýzy ze zaslaných dat. """
    ml = run_all_models(data)
    return {"cluster": ml['cluster']}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("Server:app", host="0.0.0.0", port=8000, reload=True)