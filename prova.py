import requests
import json
import base64
from datetime import datetime, timedelta

# --- CONFIGURAZIONE ---
TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJtYXRyaWNvbGEiOiI0ODUzOEEiLCJuYW1lIjoiVE9NTUFTTyBHSU9SR0lPIiwic3VybmFtZSI6IkJJQU5DTyIsImNvZ25vbWVfbm9tZSI6IkJpYW5jbyBUb21tYXNvIGdpb3JnaW8iLCJjb2RpY2VfZmlzY2FsZSI6IkJOQ1RNUzA1RTIwRjIwNUsiLCJlbWFpbCI6InRvbW1hc29naW9yZ2lvLmJpYW5jbyBzdHVkZW50aS51bmltaS5pdCIsInBob25lIjpudWxsLCJwcm92aWRlciI6IkNBUyIsInVzZXJfdHlwZSI6IlMifQ.SalZotvTAafI1uQxG4n53nmSza6yFw12Xxr-Vuysulk"
USER_CF = "BNCTMS05E20F205K"
ID_CLIENTE = "2"
BASE_URL = "https://prenotabiblio.sba.unimi.it/portalePlanningAPI/api"

headers = {
    "Content-Type": "application/json;charset=utf-8",
    "X-CLIENTE": ID_CLIENTE,
    "X-APP-LOCALE": "it",
    "Accept": "application/json, text/plain, */*",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:145.0) Gecko/20100101 Firefox/145.0",
    "Origin": "https://prenotabiblio.sba.unimi.it",
    "Referer": "https://prenotabiblio.sba.unimi.it/portalePlanning/biblio/prenota/Riepilogo",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

# Cookie di sessione (aggiornati)
COOKIES = {
    "PHPSESSID": "53hd0436mjv7f6r83b7vdht811",
    "CASTGC": "TGT-66670-x2n56dfrc5TrCWWRfxeuRJY1GBlOD62CRNpsLJuhnyMJzJbJvF-prod-02",
    "user": TOKEN,
    "arielauth": "xSZnweNF0ukE+e2OJMiaPFcqjoLhvDMBQFloETapQ2pSYGMnqL9gnRD9Rl9hfb+fHC0h4CDdUW01EibGZXUEWWu+0o4FQUmhPNIrtvrf+Jw=",
    "_ga": "GA1.1.53408425.1769547235",
    "_ga_1C5ZYE8TEG": "GS2.1.s1769547236$o1$g1$t1769547753$j53$l0$h0",
    "_ga_TC119CTN95": "GS2.1.s1769547235$o1$g1$t1769547772$j45$l0$h0",
    "OptanonConsent": "isGpcEnabled=0&datestamp=Fri+Jan+30+2026+11:47:20+GMT+0100+(Central+European+Standard+Time)&version=202503.2.0&browserGpcFlag=1&isIABGlobal=false&hosts=&consentId=d4dda79b-9161-4cc6-834c-d8dc12628374&interactionCount=1&isAnonUser=1&landingPath=https://sba.unimi.it/it/servizi/prenotazione-posti-biblioteca&groups=C0002:0,C0001:1,C0003:0",
    "locale": ""
}

def visualizza_mie_prenotazioni_oggi():
    oggi = datetime.now().strftime("%Y-%m-%d")
    print(f"\n--- LE TUE PRENOTAZIONI PER OGGI ({oggi}) ---")
    print(f"DEBUG - Token: {TOKEN[:50]}...")
    print(f"DEBUG - Cookies: {list(COOKIES.keys())}")
    # Endpoint A (GET /reservations/user) e B (POST /reservations/show) hanno fallito.
    # Endpoint testato e funzionante (dal curl): POST /reservations/last/2
    url = f"{BASE_URL}/reservations/last/2"
    payload_show = {"user": TOKEN}
    
    try:
        # POST request - AGGIUNTO COOKIES (CRITICO!)
        res = requests.post(url, headers=headers, json=payload_show, cookies=COOKIES)
        
        if res.status_code == 200:
            dati = res.json()
            # La risposta ha una chiave "entry" con i dettagli dell'ultima prenotazione.
            entry = dati.get('entry')
            
            if entry:
                # Se c'è una prenotazione, controlliamo se è di oggi
                data_pren = entry.get('day_time')
                if data_pren == oggi:
                     # Risorsa nome
                    risorsa = entry.get('risorsa', {}).get('resource_name', 'N/A')
                    area = entry.get('risorsa', {}).get('area', {}).get('area_name', 'N/A')
                    # Orari (magari da convertire se sono timestamp o stringhe)
                    # Dal curl: "start_time":1769673600 (timestamp?) no, "from_time":"09:00:00"
                    # Ma nel JSON di curl c'è "day_time":"2026-01-30"
                    # E orari non chiarissimi in formato stringa nel JSON curl mostrato,
                    # c'è "start_time":1769673600 (timestamp), "end_time":...
                    # Ma c'è anche from_time.
                    # Tuttavia API precedenti usavano start_time stringa. 
                    # Proviamo a stampare quello che troviamo.
                    start_ts = entry.get('start_time')
                    end_ts = entry.get('end_time')
                    
                    orario_str = "Orario sconosciuto"
                    if start_ts and end_ts:
                        try:
                            # Convertiamo timestamp in orario leggibile
                            dt_start = datetime.fromtimestamp(int(start_ts))
                            dt_end = datetime.fromtimestamp(int(end_ts))
                            orario_str = f"{dt_start.strftime('%H:%M')} - {dt_end.strftime('%H:%M')}"
                        except Exception as e:
                            print(f"Errore conversione orari: {e}")

                    print(f"✅ ID: {dati.get('codice')} | {area} - {risorsa} | {data_pren}")
                    print(f"🕒 Orario: {orario_str}")
                else:
                    print(f"Nessuna prenotazione attiva per oggi (Trovata una per il {data_pren}).")
            else:
                print(f"Nessuna prenotazione trovata (campo entry vuoto).")
        else:
            print(f"Server non raggiungibile per la lista (Codice {res.status_code})")
            print(f"Response: {res.text}")
    except Exception as e:
        print(f"Errore durante il recupero: {e}")

def mostra_slot_disponibili(data_dt):
    data_str = data_dt.strftime("%Y-%m-%d")
    anno_mese = data_dt.strftime("%Y-%m")
    
    # ID fissi per ora (BICF)
    id_servizio = "50" 
    id_area = "25"     
    
    url_schedule = f"{BASE_URL}/entry/{id_servizio}/schedule/{anno_mese}/{id_area}/3600"
    
    try:
        res = requests.get(url_schedule, headers=headers, params={"user_primary": USER_CF}, cookies=COOKIES)
        
        print(f"DEBUG - Schedule URL: {url_schedule}")
        print(f"DEBUG - Schedule status code: {res.status_code}")
        
        if res.status_code == 401:
            print("\n❌ SESSIONE SCADUTA! Prendi un nuovo token.")
            return []

        dati = res.json()
        print(f"DEBUG - Schedule response: {json.dumps(dati, indent=2)}")
        schedule_data = dati.get('schedule', {})
        slots = schedule_data.get(data_str, [])
        print(f"DEBUG - Slots trovati per {data_str}: {slots}")
        
        if not slots:
            print(f"\nNessuno slot trovato (o biblioteca chiusa) per {data_str}.")
            return []

        print(f"\n--- SLOT ANCORA PRENOTABILI PER {data_str} ---")
        cnt = 0
        valid_slots = []
        adesso = datetime.now()
        
        for s in sorted(slots):
            # s è tipo "18:00-23:00"
            start_time_str = s.split("-")[0]
            slot_start = datetime.strptime(f"{data_str} {start_time_str}", "%Y-%m-%d %H:%M")
            
            # Se è oggi, filtriamo quelli passati. Se domani, tutti validi.
            if slot_start > adesso:
                print(f"🆗 {s}")
                cnt += 1
                valid_slots.append(s)
        
        if cnt == 0:
            print("Nessuno slot disponibile per il resto della giornata.")
            return []
        
        return valid_slots
            
    except Exception as e:
        print(f"Errore: {e}")
        return []

def get_user_data_from_token(token):
    try:
        # Decode payload (2nd part of JWT)
        payload_part = token.split('.')[1]
        # Add padding if needed
        payload_part += '=' * (-len(payload_part) % 4)
        decoded_bytes = base64.urlsafe_b64decode(payload_part)
        payload = json.loads(decoded_bytes)
        
        # Fix email if missing @
        email = payload.get("email", "")
        if email and "@" not in email:
            # Il token ha "tommasogiorgio.bianco studenti.unimi.it"
            # Deve diventare "tommasogiorgio.bianco@studenti.unimi.it"
            email = email.replace(" studenti.", "@studenti.")
        
        # Costruiamo "cognome_nome" come nel payload funzionante
        # Dal token: "name": "TOMMASO GIORGIO", "surname": "BIANCO"
        # Richiesto: "Bianco Tommaso giorgio"
        nome = payload.get("name", "").title()
        cognome = payload.get("surname", "").title()
        
        return {
            "codice_fiscale": payload.get("codice_fiscale"),
            "cognome_nome": f"{cognome} {nome}",
            "email": email
        }
    except Exception as e:
        print(f"Errore decoding token: {e}")
        return {}

def prenota_slot(data_dt, slot_str):
    # slot_str es. "18:00-23:00"
    start_str, end_str = slot_str.split("-")
    
    # ID fissi per ora (BICF)
    ID_AREA = 25
    ID_SERVIZIO = 50
    ID_CLIENTE = 2  # ID numerico del cliente (non "biblio")
    
    data_fmt = data_dt.strftime("%Y-%m-%d")
    
    # Calcolo timestamps
    dt_start = datetime.strptime(f"{data_fmt} {start_str}", "%Y-%m-%d %H:%M")
    dt_end = datetime.strptime(f"{data_fmt} {end_str}", "%Y-%m-%d %H:%M")
    
    ts_start = int(dt_start.timestamp())
    ts_end = int(dt_end.timestamp())
    durata = ts_end - ts_start
    
    url_store = f"{BASE_URL}/entry/store"
    
    # Estrai dati dal token
    user_data = get_user_data_from_token(TOKEN)
    if not user_data.get("codice_fiscale"):
        print("⚠️ Impossibile estrarre dati utente dal token.")
        # Fallback manuale se il token non va
        user_data = {
            "codice_fiscale": USER_CF,
            "cognome_nome": "Bianco Tommaso giorgio",
            "email": "tommasogiorgio.bianco@studenti.unimi.it"
        }

    payload = {
        "reservation_number": 0,
        "cliente": "biblio",
        "start_time": ts_start,
        "end_time": ts_end,
        "durata": durata,
        "entry_type": ID_SERVIZIO,
        "area": ID_AREA,
        "public_primary": USER_CF,
        "utente": {
            "codice_fiscale": USER_CF,
            "cognome_nome": "Bianco Tommaso giorgio",
        "utente": user_data,
        "servizio": {}, 
        "backoffice": {},
        "risorsa": None, 
        "recaptchaToken": recaptcha_token,
        "timezone": "Europe/Rome"
    }
    
    print(f"\nTentativo di prenotazione (STORE) per {data_fmt} {slot_str}...")
    if not recaptcha_token:
        print("⚠️  ATTENZIONE: Nessun reCAPTCHA token fornito. La richiesta fallirà quasi sicuramente con 500.")
    
    print(f"DEBUG - Payload inviato: {json.dumps(payload, indent=2)}")
    print(f"DEBUG - Timestamp start: {ts_start}, end: {ts_end}")
    
    try:
        # STEP 1: STORE
        res = requests.post(url_store, headers=headers, json=payload, cookies=COOKIES)
        
        print(f"DEBUG - Status code STORE: {res.status_code}")
        print(f"DEBUG - Response headers: {dict(res.headers)}")
        
        if res.status_code == 200:
            try:
                resp_json = res.json()
                print(f"DEBUG - Risposta STORE JSON: {json.dumps(resp_json, indent=2)}")
            except Exception as e:
                print(f"DEBUG - Impossibile parsare JSON risposta: {res.text}")
                return
            print(f"Risposta STORE: {resp_json}")
            
            to_confirm = []
            if isinstance(resp_json, list):
                print(f"DEBUG - Risposta è una lista con {len(resp_json)} elementi")
                to_confirm = resp_json
            elif isinstance(resp_json, dict):
                print(f"DEBUG - Risposta è un dict con chiavi: {list(resp_json.keys())}")
                if 'data' in resp_json and isinstance(resp_json['data'], list):
                     to_confirm = resp_json['data']
                     print(f"DEBUG - Trovato campo 'data' con {len(to_confirm)} elementi")
                elif 'entry' in resp_json:
                     to_confirm = [resp_json]
                     print(f"DEBUG - Trovato campo 'entry' singolo")
                else:
                     to_confirm = [resp_json]
                     print(f"DEBUG - Usando tutto il dict come entry")
            
            print(f"DEBUG - Elementi da confermare: {len(to_confirm)}")
            if not to_confirm:
                print("⚠️ Nessuna prenotazione da confermare ricevuta.")
                return

            # STEP 2: CONFIRM
            for idx, entry in enumerate(to_confirm):
                print(f"DEBUG - Elaborando entry #{idx+1}: {json.dumps(entry, indent=2)}")
                entry_id = entry.get('entry')
                if not entry_id:
                     print(f"⚠️ Dati entry incompleti: {entry}")
                     continue
                
                print(f"DEBUG - Entry ID da confermare: {entry_id}")
                print(f"Conferma prenotazione {entry_id} in corso...")
                url_confirm = f"{BASE_URL}/entry/confirm/{entry_id}"
                
                res_conf = requests.post(url_confirm, headers=headers, cookies=COOKIES)
                print(f"DEBUG - Status code CONFIRM: {res_conf.status_code}")
                print(f"DEBUG - Response text: {res_conf.text}")
                
                if res_conf.status_code == 200:
                    print(f"✅ Prenotazione {entry_id} CONFERMATA con successo!")
                else:
                    print(f"❌ Errore conferma {entry_id}: {res_conf.status_code}")
                    try:
                        print(f"DEBUG - Conferma response JSON: {json.dumps(res_conf.json(), indent=2)}")
                    except:
                        print(res_conf.text)
                    
        else:
            print(f"❌ Errore HTTP STORE {res.status_code}")
            print(res.text)
            if res.status_code == 500:
                print("💡 Causa probabile: TOKEN reCAPTCHA MANCANTE O INVALIDO (o prenotazione duplicata).")
                print("   Il server richiede un token Google reCAPTCHA v3 fresco generato dal browser.")
                print("   Automazione impossibile con solo Python/Requests.")
            
    except Exception as e:
        print(f"Errore richiesta: {e}")

if __name__ == "__main__":
    print("\n=== DASHBOARD BIBLIOTECA UNIMI (READ-ONLY) ===")
    print("Nota: La prenotazione automatica richiede un browser reale per reCAPTCHA.")
    
    visualizza_mie_prenotazioni_oggi()
    
    print("\nVuoi controllare la disponibilità degli slot?")
    print("1) Oggi")
    print("2) Domani")
    scelta_giorno = input("Scelta (1/2, o Invio per uscire): ")
    
    if data_check := { "1": datetime.now(), "2": datetime.now() + timedelta(days=1) }.get(scelta_giorno):
        slots = mostra_slot_disponibili(data_check)
        
        if slots:
            print(f"\nVisualizzazione completata. Per prenotare, usa il browser.")
            print("(Il backend richiede un token reCAPTCHA v3 che non possiamo generare qui).")
            
            # Opzione nascosta per debug manuale
            risposta = input("\n[DEBUG] Vuoi provare comunque a prenotare (fallirà senza token)? (s/n): ").lower()
            if risposta in ['s', 'si', 'y']:
                print("\nSlot disponibili:")
                # Mostriamo un menu numerato
                for idx, s in enumerate(slots, 1):
                     print(f"{idx}) {s}")
                
                try:
                    scelta = int(input("Scegli: "))
                    if 1 <= scelta <= len(slots):
                        token_manuale = input("Inserisci token reCAPTCHA manuale (o Invio per vuoto): ").strip()
                        prenota_slot(data_check, slots[scelta - 1], token_manuale)
                except ValueError:
                    pass