import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime

class CEmail:
    def __init__(self, database=None):
        """Inicializace"""
        # Načtu config (SMTP přihlášení)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, 'config.json')
        self.config = None
        self.database = database

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            print(f"CEmail: Config načten. Odesílatel: {self.config.get('email')}") # Debug
        except Exception as e:
            print(f"CEmail: Chyba při načítání configu: {e}") # Debug

    def get_admin_emails(self):
        """Načte emaily všech aktivních adminů z databáze."""
        if not self.database or not self.database.is_connected():
            print("CEmail: Databáze není dostupná, používám fallback z configu.") # Debug
            return [self.config.get('recipient', '')]

        try:
            self.database.m_cursor.execute(
                "SELECT email FROM users WHERE role = 'admin' AND is_active = TRUE"
            )
            rows = self.database.m_cursor.fetchall()
            emails = [row[0] for row in rows if row[0]]
            
            if emails:
                print(f"CEmail: Načteno {len(emails)} admin email(ů) z DB: {emails}") # Debug
                return emails
            else:
                print("CEmail: Žádný admin v DB, používám fallback z configu.") # Debug
                return [self.config.get('recipient', '')]
                
        except Exception as e:
            print(f"CEmail: Chyba při čtení adminů z DB: {e}") # Debug
            return [self.config.get('recipient', '')]

    def send_email(self, data):
        """Odeslání emailu s novými daty z měření."""
        if not self.config:
            print("CEmail: Chybí konfigurace, neodesílám.") # Debug
            return
        
        # Načíst příjemce z databáze (admin emaily)
        recipients = self.get_admin_emails()
        date_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        
        # Rozbalení dat (26 polí podle Server.py)
        id_val = data[0]
        temperature = data[1]
        humidity = data[2]
        pressure = data[3]
        flow = data[4]
        age = data[5]
        weight = data[6]
        height = data[7]
        disease = data[8]
        insulin = data[9]
        lastmeal = data[10]
        foodtype = data[11]
        diet = data[12]
        sports = data[13]
        smoking = data[14]
        glucose = data[15]
        fasting = data[16]
        gender = data[17]
        stress = data[18]
        bmi = data[19]
        acetone_ppm = data[20]
        ethanol_ppm = data[21]
        acetone_baseline = data[22]
        acetone_diff = data[23]
        acetone_peak = data[24]
        ethanol_ratio = data[25]

        # Email s podporou HTML i prostého textu
        msg = MIMEMultipart('alternative')
        msg['From'] = self.config['email']
        msg['To'] = ', '.join(recipients)
        msg['Subject'] = f"Nová data z měření | {date_str}"

        # Čistě textová verze (fallback)
        text_body = f"""
        Nové měření uloženo v databázi!
        Datum a čas: {date_str}
        ID: {id_val}
        
        --- SENZOROVÁ DATA ---
        Aceton PPM: {acetone_ppm:.4f}
        Aceton Peak (mV): {acetone_peak:.2f}
        Aceton Baseline (mV): {acetone_baseline:.2f}
        Aceton Diff (mV): {acetone_diff:.2f}
        Ethanol PPM: {ethanol_ppm:.4f}
        Ethanol Ratio: {ethanol_ratio:.4f}
        
        --- FYZIKÁLNÍ PARAMETRY ---
        Teplota: {temperature:.2f} °C
        Vlhkost: {humidity:.2f} %
        Tlak: {pressure:.2f} hPa
        Průtok: {flow:.2f} slm
        
        --- ÚDAJE O UŽIVATELI ---
        Věk: {age}
        Pohlaví: {gender}
        Váha: {weight} kg
        Výška: {height} cm
        BMI: {bmi:.1f}
        
        --- KLINICKÝ STAV A ŽIVOTOSPRÁVA ---
        Glukóza: {glucose:.2f}
        Nemoc (disease): {disease}
        Inzulín: {insulin}
        Stres: {stress}
        Nalačno: {fasting}
        Poslední jídlo: {lastmeal}
        Typ jídla: {foodtype}
        Dieta: {diet}
        Sport: {sports}
        Kouření: {smoking}
        """

        # HTML verze - čistý a světlý design (3 sloupce)
        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f9fafb; color: #1f2937; margin: 0; padding: 20px; }}
                .container {{ max-width: 900px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #f3f4f6; box-shadow: 0 4px 6px rgba(0,0,0,0.02); }}
                .header {{ padding: 24px 30px; border-bottom: 1px solid #e5e7eb; }}
                .header h2 {{ margin: 0; font-weight: 600; font-size: 22px; color: #111827; }}
                .header p {{ margin: 6px 0 0 0; font-size: 14px; color: #6b7280; }}
                .grid {{ display: flex; flex-wrap: wrap; padding: 20px; gap: 20px; }}
                .card {{ flex: 1 1 calc(33.333% - 14px); min-width: 240px; box-sizing: border-box; padding: 5px 15px 15px 15px; }}
                .card-title {{ font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #9ca3af; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid #f3f4f6; }}
                .card table {{ width: 100%; border-collapse: collapse; }}
                .card td {{ padding: 6px 0; font-size: 13px; border-bottom: 1px solid #f9fafb; }}
                .card tr:last-child td {{ border-bottom: none; }}
                .card td.l {{ color: #6b7280; width: 55%; }}
                .card td.v {{ text-align: right; font-weight: 600; color: #111827; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #9ca3af; background-color: #f9fafb; border-top: 1px solid #e5e7eb; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h2>Nové měření #{id_val}</h2>
                    <p>{date_str}</p>
                </div>
                <div class="grid">

                    <div class="card">
                        <div class="card-title">Senzory</div>
                        <table>
                            <tr><td class="l">Aceton PPM</td><td class="v">{acetone_ppm:.4f}</td></tr>
                            <tr><td class="l">Ethanol PPM</td><td class="v">{ethanol_ppm:.4f}</td></tr>
                            <tr><td class="l">Peak (mV)</td><td class="v">{acetone_peak:.2f}</td></tr>
                            <tr><td class="l">Baseline (mV)</td><td class="v">{acetone_baseline:.2f}</td></tr>
                            <tr><td class="l">Diff (mV)</td><td class="v">{acetone_diff:.2f}</td></tr>
                            <tr><td class="l">Ethanol Rs/R0</td><td class="v">{ethanol_ratio:.4f}</td></tr>
                        </table>
                    </div>

                    <div class="card">
                        <div class="card-title">Uživatel</div>
                        <table>
                            <tr><td class="l">Věk</td><td class="v">{age} let</td></tr>
                            <tr><td class="l">Pohlaví</td><td class="v">{gender}</td></tr>
                            <tr><td class="l">Váha</td><td class="v">{weight} kg</td></tr>
                            <tr><td class="l">Výška</td><td class="v">{height} cm</td></tr>
                            <tr><td class="l">BMI</td><td class="v">{bmi:.1f}</td></tr>
                            <tr><td class="l">Glukóza</td><td class="v">{glucose:.2f} mmol/l</td></tr>
                        </table>
                    </div>

                    <div class="card">
                        <div class="card-title">Dech</div>
                        <table>
                            <tr><td class="l">Teplota</td><td class="v">{temperature:.2f} °C</td></tr>
                            <tr><td class="l">Vlhkost</td><td class="v">{humidity:.2f} %</td></tr>
                            <tr><td class="l">Tlak</td><td class="v">{pressure:.2f} hPa</td></tr>
                            <tr><td class="l">Průtok</td><td class="v">{flow:.2f} slm</td></tr>
                        </table>
                    </div>

                    <div class="card">
                        <div class="card-title">Stav uživatele</div>
                        <table>
                            <tr><td class="l">Diagnóza</td><td class="v">{disease}</td></tr>
                            <tr><td class="l">Inzulín</td><td class="v">{insulin}</td></tr>
                            <tr><td class="l">Stres</td><td class="v">{stress}</td></tr>
                            <tr><td class="l">Nalačno</td><td class="v">{fasting}</td></tr>
                        </table>
                    </div>

                    <div class="card">
                        <div class="card-title">Životní styl</div>
                        <table>
                            <tr><td class="l">Posl. jídlo</td><td class="v">{lastmeal}</td></tr>
                            <tr><td class="l">Typ jídla</td><td class="v">{foodtype}</td></tr>
                            <tr><td class="l">Dieta</td><td class="v">{diet}</td></tr>
                            <tr><td class="l">Sport</td><td class="v">{sports}</td></tr>
                            <tr><td class="l">Kouření</td><td class="v">{smoking}</td></tr>
                        </table>
                    </div>

                </div>
            </div>
        </body>
        </html>
        """

        # Připojení obou verzí do emailu (klient si vybere HTML, pokud ji podporuje)
        part1 = MIMEText(text_body, 'plain', 'utf-8')
        part2 = MIMEText(html_body, 'html', 'utf-8')

        msg.attach(part1)
        msg.attach(part2)

        try:
            # Je potřeba přidat soubor config.json (není zde kvůli bezpečnosti):
            # {
            #     "email": "xxxxxxx@xxxxx.xxxx",             // Odesílatel
            #     "password": "xxxxxxxx",                   // Heslo 
            #     "recipient": "xxxxxxx@xxxxx.xxxx"          // Příjemce
            # }

            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(self.config['email'], self.config['password'])
            server.send_message(msg)
            server.quit()
            print(f"CEmail: Email úspěšně odeslán na {recipients}!")

        except Exception as e:
            print(f"CEmail: Chyba při odesílání: {e}")