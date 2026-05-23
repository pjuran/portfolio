import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
import plotly.express as px

class BreathDataDashboard:
    """
    Webový dashboard pro vizualizaci dat.
 
    Komunikuje s FastAPI backendem (autentizace + historie měření),
    zobrazuje aktuální stav (KPI), průběh glukózy (regrese),
    klasifikační tabulku, detekci anomálií a shlukovou analýzu
    pro identifikaci skrytých rizik.
    """

    def __init__(self, api_url: str):
        """
        Inicializuje dashboard a nastaví základní parametry stránky.
        :param api_url: Základní URL FastAPI backendu.
        """

        self.api_url = api_url
        # Nastavení stránky musí být první
        st.set_page_config(page_title="Vizualizace dat", layout="wide")

    def render_login(self):
        """
        Vykreslí přihlášení v levém postranním panelu.
 
        Po stisknutí tlačítka odešle email + heslo na /auth/login endpoint.
        Při úspěchu uloží JWT token do session state a obnoví stránku.
        """

        st.sidebar.title("Přihlášení")

        # Vstupní pole — heslo je typ "password" pro skrytí znaků
        email = st.sidebar.text_input("Email")
        password = st.sidebar.text_input("Heslo", type="password")
        
        if st.sidebar.button("Přihlásit"):
            try:
                # Odeslání požadavku na FastAPI login endpoint
                resp = requests.post(f"{self.api_url}/auth/login", json={"email": email, "password": password})
                if resp.status_code == 200:
                    # Uložení tokenu do session state
                    st.session_state['token'] = resp.json().get('access_token')
                    st.rerun()  # Obnova stránky po úspěšném přihlášení
                else:
                    st.sidebar.error("Nesprávný email nebo heslo.")
            except Exception as e:
                # Síťová chyba
                st.sidebar.error(f"Chyba spojení s API: {e}")

    def logout(self):
        """
        Vykreslí tlačítko pro odhlášení.

        Odstraní JWT token ze session state a obnoví stránku,
        čímž se uživatel vrátí na přihlašovací obrazovku.
        """

        if st.sidebar.button("Odhlásit"):
            del st.session_state['token']
            st.rerun()

    @staticmethod
    @st.cache_data(ttl=2)
    def fetch_data(api_url: str, token: str):
        """
        Stáhne historii měření z API a vrátí ji jako DataFrame.

        Výsledek je cachovaný 2 sekundy, aby se neopakovaly dotazy
        při každém rerunu Streamlitu (např. při interakci s widgety).

        :param api_url: URL FastAPI backendu.
        :param token: JWT token pro autorizaci požadavku.
        :return: pd.DataFrame s daty | prázdný DataFrame (žádná data)
                 | "UNAUTHORIZED" (token vypršel) | None (jiná chyba).
        """

        try:
            # Bearer token v hlavičce
            headers = {"Authorization": f"Bearer {token}"}
            response = requests.get(f"{api_url}/history", headers=headers)
            
            # Speciální návratová hodnota pro vypršený/neplatný token
            if response.status_code == 401:
                return "UNAUTHORIZED"
            
            # Vyhodí výjimku pro jiné HTTP chyby (5xx, 4xx)
            response.raise_for_status()
            data = response.json()
            
            # Prázdná databáze — vrátím prázdný DataFrame
            if not data:
                return pd.DataFrame()
                
            df = pd.DataFrame(data)
            # Otočení pořadí
            df = df.iloc[::-1].reset_index(drop=True)
            # Konverze textového data z DB na datetime — kvůli osám grafů
            df['time'] = pd.to_datetime(df['time'], format='%Y-%m-%d %H:%M:%S')
            return df
        except Exception as e:
            st.error(f"Chyba při stahování dat: {e}")
            return None

    def render_kpi(self, df: pd.DataFrame):
        """
        Vykreslí horní lištu se čtyřmi KPI metrikami posledního měření.

        Zobrazené metriky: skutečná glukóza, predikovaná glukóza,
        klasifikace s jistotou modelu, stav anomálie. Pokud je poslední měření
        označeno jako anomálie, zobrazí N/A místo nedůvěryhodných hodnot.

        :param df: DataFrame se VŠEMI měřeními (včetně anomálií).
        """
        st.markdown("---")
        latest = df.iloc[-1]
        is_anomaly = latest['is_anomaly']
        
        # Výpočet počtu anomálií pro informativní text
        anomaly_count = df['is_anomaly'].sum()
        total_count = len(df)
        
        # Čtyři sloupce vedle sebe — Streamlit metric komponenty
        cols = st.columns(4)
        
        # Pokud poslední měření není anomálie, zobrazím predikce a skutečnost
        if not is_anomaly:
            cols[0].metric("Skutečná Glukóza", f"{latest['glucose_real']} mmol/l")
            
            # Delta = rozdíl predikce vs. skutečnost (inverse = červená pro kladnou odchylku)
            delta_val = round(latest['glucose_pred'] - latest['glucose_real'], 2)
            cols[1].metric("Predikovaná Glukóza", f"{latest['glucose_pred']} mmol/l", 
                           delta=delta_val, delta_color="inverse")
            
            cols[2].metric("Klasifikace", latest['prediction'], f"Jistota: {latest['confidence']}%")
        else:
            # Pokud to anomálie je, nezobrazuju matoucí / nerelevantní data
            cols[0].metric("Skutečná Glukóza", "N/A")
            cols[1].metric("Predikovaná Glukóza", "N/A")
            cols[2].metric("Klasifikace", "N/A")

        # Stav anomálie ukážu vždy
        anomaly_text = "Detekována" if is_anomaly else "V normě"
        help_text = f"Anomálie: {anomaly_count} z celkových {total_count} měření"
        cols[3].metric("Poslední Anomálie", anomaly_text, help=help_text)

    def render_regression(self, df: pd.DataFrame):
        """
        Vykreslí časový průběh skutečné vs. predikované hodnoty glukózy.

        Dvě křivky v jednom grafu — zelená pro reálné hodnoty (z glukometru)
        a modrá tečkovaná pro predikce ML modelu. Umožňuje vizuální posouzení
        přesnosti regrese.

        :param df: DataFrame BEZ anomálií (vyčištěná data).
        """

        st.markdown("Regrese glukózy")
        
        # Pokud po vyfiltrování anomálií nezůstane nic, místo prázdného grafu zobrazím warning
        if df.empty:
            st.warning("Žádná validní data k zobrazení (všechny záznamy jsou anomálie).")
            return
            
        fig = go.Figure()
        # Linie skutečných hodnot
        fig.add_trace(go.Scatter(x=df['time'], y=df['glucose_real'], mode='lines+markers',
                                 name='Skutečná glukóza', line=dict(color='#2E7D32', width=2)))
        # Linie predikcí 
        fig.add_trace(go.Scatter(x=df['time'], y=df['glucose_pred'], mode='lines+markers',
                                 name='Predikovaná glukóza', line=dict(color='#1565C0', width=2, dash='dot')))
        fig.update_layout(height=400, margin=dict(l=0, r=0, t=30, b=0),
                          yaxis_title="Glukóza [mmol/l]", xaxis_title="Čas")
        st.plotly_chart(fig, use_container_width=True)

    def render_classification(self, df: pd.DataFrame):
        """
        Vykreslí tabulku s detailními výsledky klasifikace pro každé měření.

        Tabulka obsahuje senzorová data, predikce, parametry a je seřazena
        od nejnovějšího měření. Sloupec klasifikace je barevně zvýrazněn podle
        kategorie (Hypoglykémie / Hyperglykémie / Intoxikace / Norma).

        :param df: DataFrame BEZ anomálií.
        """
        st.markdown("Klasifikace")
        
        # Ošetření prázdných dat
        if df.empty:
            st.info("Tabulka klasifikací je prázdná.")
            return

        # Výběr relevantních sloupců a vytvoření kopie  
        df_class = df[['time', 'patientId', 'prediction', 'confidence',
                       'glucose_real', 'glucose_pred',
                       'acetone_baseline', 'acetone_diff', 'acetone_peak', 'acetone_ppm',
                       'ethanol_ratio', 'ethanol_ppm',
                       'flow',
                       'age', 'weight', 'height']].copy()
        # Nejnovější záznamy nahoř
        df_class = df_class.sort_values(by='time', ascending=False)
        
        # Přejmenování sloupců na uživatelsky srozumitelné názvy s jednotkami
        df_class.rename(columns={
            'time':              'Čas',
            'patientId':         'ID Pacienta',
            'prediction':        'Klasifikace',
            'confidence':        'Jistota [%]',
            'glucose_real':      'Glukóza skut. [mmol/l]',
            'glucose_pred':      'Glukóza pred. [mmol/l]',
            'acetone_baseline':  'Aceton baseline [mV]',
            'acetone_diff':      'Aceton diff [mV]',
            'acetone_peak':      'Aceton peak [mV]',
            'acetone_ppm':       'Aceton [ppm]',
            'ethanol_ratio':     'Ethanol Rs/R0',
            'ethanol_ppm':       'Ethanol [ppm]',
            'flow':              'Flow [l/min]',
            'age':               'Věk',
            'weight':            'Váha [kg]',
            'height':            'Výška [cm]',
        }, inplace=True)
        
        def color_status(val):
            """Vrátí inline CSS styl pro buňku podle textové kategorie."""
            # Mapování klasifikace - barva pozadí
            color = {'Hypoglykémie': '#ffcdd2', 'Hyperglykémie': '#ffe0b2', 
                     'Intoxikace': '#e1bee7', 'Normální': '#c8e6c9'}.get(val, 'white')
            return f'background-color: {color}; color: black'

        # .style.map aplikuje funkci buňka po buňce pouze na sloupec Klasifikace
        st.dataframe(df_class.style.map(color_status, subset=['Klasifikace']),
                     use_container_width=True, hide_index=True, height=350)

    def render_anomaly(self, df: pd.DataFrame):
        """
        Vykreslí bodový graf anomaly_score v čase s barevným označením anomálií.

        Šedé body = normální měření, červené = anomálie. Horizontální čára na y=0
        označuje rozhodovací práh modelu (Isolation Forest apod.).

        :param df: DataFrame se VŠEMI měřeními (smysl má vidět i anomálie).
        """

        st.markdown("Detekce anomálií")
        fig = px.scatter(df, x='time', y='anomaly_score', color='is_anomaly',
                         color_discrete_map={False: '#90A4AE', True: '#E53935'},
                         hover_data=['patientId', 'glucose_real'])
        
        # Práh - vizuální oddělovač mezi "v normě" a "anomálie"
        fig.add_hline(y=0, line_dash="dash", line_color="black", annotation_text="Práh anomálie")
        fig.update_layout(height=350, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, use_container_width=True)

    def render_clustering(self, df: pd.DataFrame):
        """
        Vykreslí shlukovou analýzu pacientů a identifikuje skrytá rizika.

        Zobrazí scatter aceton_peak vs. predikovaná glukóza, kde barva = cluster
        ('Zdravý', 'Riziko T1', 'Riziko T2'). Pod grafem porovná deklarovanou
        diagnózu pacienta s automatickou klasifikací - pokud někdo tvrdí, že je
        zdravý, ale algoritmus ho zařadil do rizikové skupiny, je upozorněn.

        :param df: DataFrame BEZ anomálií (clustering nemá smysl dělat na šumu).
        """

        st.markdown("---")
        st.markdown("Identifikace skrytého rizika")

        if df.empty:
            st.info("Nedostatek validních dat pro shlukovou analýzu.")
            return

        if pd.api.types.is_numeric_dtype(df['cluster']):
            df['profil'] = df['cluster'].astype(str)
        else:
            df['profil'] = df['cluster']

        # Vykreslení grafu
        fig = px.scatter(df, x='tgs1820_peak', y='glucose_pred', color='profil',
                         color_discrete_map={"Riziko T1": "#EF5350", "Riziko T2": "#C62828", "Zdravý": "#2E7D32"},
                         hover_data=['patientId', 'prediction'],
                         labels={'tgs1820_peak': 'Aceton Peak [mV]', 'glucose_pred': 'Predikovaná Glukóza [mmol/l]'})
        
        # Větší markery s tmavým okrajem pro lepší čitelnost
        fig.update_traces(marker=dict(size=10, line=dict(width=1, color='DarkSlateGrey')))
        fig.update_layout(height=400, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, use_container_width=True)

        # Logika pro odhalení "skrytých diabetiků"
        if 'disease' in df.columns:
            # Klíčové filtrování: pacient se prohlásil za zdravého (disease=0),
            # ale clustering ho zařadil do rizikové skupiny
            hidden_risk = df[(df['disease'] == 0) & (df['profil'] != 'Zdravý')]

            if not hidden_risk.empty:
                # Varování + tabulka konkrétních pacientů ke kontrole
                st.error(f"Pozor: Detekováno {len(hidden_risk)} osob, kteří byli zařazeni do rizikového shluku")
                st.markdown("""
                *Tito pacienti v dotazníku uvedli, že jsou zdraví, ale byly zařazeni algoritmem do rizikového shluku.*
                """)
                
                df_show = hidden_risk[['time', 'patientId', 'tgs1820_peak', 'glucose_pred', 'profil']].copy()
                df_show.rename(columns={'time': 'Čas', 'patientId': 'ID Pacienta', 
                                        'tgs1820_peak': 'Aceton Peak [mV]', 
                                        'glucose_pred': 'Predikovaná Glukóza', 
                                        'profil': 'Detekovaný Profil'}, inplace=True)
                
                st.dataframe(df_show, use_container_width=True, hide_index=True)
            else:
                # Nikdo neskrývá nemoc - pozitivní zpráva
                st.success("V aktuálně zobrazených datech nejsou žádné osoby se skrytým rizikem.")
        else:
            st.info("Čekám na přidání údaje 'disease' do API pro vyhodnocení skrytých rizik...")

    def run(self):
        """
        Hlavní vstupní bod aplikace - řídí flow celé stránky.

        Postup: kontrola přihlášení -> sidebar (refresh, navigace, logout)
        -> stažení dat -> ošetření chybových stavů -> vykreslení vybrané sekce.
        Tato metoda se volá při každém rerunu Streamlitu.
        """

        # Kontrola přihlášení
        if 'token' not in st.session_state:
            self.render_login()
            st.title("Vizualizace")
            st.info("Pro zobrazení dat se prosím přihlaste v levém panelu.")
            return

        # UI Sidebaru po přihlášení
        st.sidebar.title("Ovládací panel")
        
        # Tlačítko pro refresh dat
        if st.sidebar.button("Obnovit data"):
            st.cache_data.clear()
            st.rerun()

        st.sidebar.markdown("---")
        
        # Navigace
        menu_selection = st.sidebar.radio("Navigace", ["Hlavní přehled"])
        
        st.sidebar.markdown("---")
        self.logout()

        # Stažení dat
        df = self.fetch_data(self.api_url, st.session_state['token'])
        
        # Postupné rozlišení tří chybových stavů
        if df is None:
            return
        elif isinstance(df, str) and df == "UNAUTHORIZED":
            # Vypršelý token -> forceful logout
            st.error("Platnost přihlášení vypršela. Přihlaste se znovu.")
            del st.session_state['token']
            return
        elif df.empty:
            st.warning("Databáze je zatím prázdná. Pošlete první data z Qt aplikace.")
            return

        # Filtrace anomálií
        df_clean = df[~df['is_anomaly']]

        # Vykreslení obsahu na základě vybrané záložky
        if menu_selection == "Hlavní přehled":
            st.title("Vizualizace")
            st.markdown("Monitorování dat a výstupů modelů strojového učení")
            
            # KPI chci vidět ze všech dat (abychom věděli, že poslední je anomálie)
            self.render_kpi(df)
            
            # Všechny ostatní grafy dostávají OČIŠTĚNÁ data (df_clean)
            self.render_regression(df_clean)
            
            # Dvousloupcové rozložení — tabulka vlevo, anomálie vpravo
            col_left, col_right = st.columns(2)
            with col_left:
                self.render_classification(df_clean)
            with col_right:
                # Graf anomálií logicky potřebuje vidět anomálie
                self.render_anomaly(df)
                
            self.render_clustering(df_clean)

if __name__ == "__main__":
    # URL směřuje na běžící FastAPI backend na stejném serveru
    API_ENDPOINT = "http://localhost:8000/api"
    app = BreathDataDashboard(api_url=API_ENDPOINT)
    app.run()