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
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
    "X-CLIENTE": ID_CLIENTE,
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://prenotabiblio.sba.unimi.it",
    "Referer": "https://prenotabiblio.sba.unimi.it/portalePlanning/biblio"
}

# Cookie di sessione (aggiornati)
COOKIES = {
    "PHPSESSID": "u6age6d3ip9oiv9ug4haja6lkr",
    "CASTGC": "TGT-41740-bYydrRH96KomVaMDdqoBtf3o7Xd2ZQaG6O9HcPIWgNtGTOWsR1-prod-02",
    "user": TOKEN
}

def visualizza_mie_prenotazioni_oggi():
    oggi = datetime.now().strftime("%Y-%m-%d")
    print(f"\n--- LE TUE PRENOTAZIONI PER OGGI ({oggi}) ---")
    # Endpoint A (GET /reservations/user) e B (POST /reservations/show) hanno fallito.
    # Endpoint testato e funzionante (dal curl): POST /reservations/last/2
    url = f"{BASE_URL}/reservations/last/2"
    payload_show = {"user": TOKEN}
    
    try:
        # POST request
        res = requests.post(url, headers=headers, json=payload_show)
        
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
                    # Ma nel JSON di curl c'è "day_time":"2026-01-29"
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
        
        if res.status_code == 401:
            print("\n❌ SESSIONE SCADUTA! Prendi un nuovo token.")
            return []

        dati = res.json()
        schedule_data = dati.get('schedule', {})
        slots = schedule_data.get(data_str, [])
        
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
        
        return {
            "codice_fiscale": payload.get("codice_fiscale"),
            "nome": payload.get("name"),   # JWT usa "name"
            "cognome": payload.get("surname"), # JWT usa "surname"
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
            "nome": "Utente",
            "cognome": "Generico",
            "email": "email@example.com"
        }

    payload = {
        "reservation_number": 0,
        "cliente": ID_CLIENTE,
        "start_time": ts_start,
        "end_time": ts_end,
        "durata": durata,
        "entry_type": ID_SERVIZIO,
        "area": ID_AREA,
        "public_primary": USER_CF,
        "utente": user_data,
        "servizio": {}, 
        "backoffice": {},
        "risorsa": None, 
        "recaptchaToken": None,
        "timezone": "Europe/Rome"
    }
    
    print(f"\nTentativo di prenotazione (STORE) per {data_fmt} {slot_str}...")
    
    try:
        # STEP 1: STORE
        res = requests.post(url_store, headers=headers, json=payload, cookies=COOKIES)
        
        if res.status_code == 200:
            resp_json = res.json()
            print(f"Risposta STORE: {resp_json}")
            
            to_confirm = []
            if isinstance(resp_json, list):
                to_confirm = resp_json
            elif isinstance(resp_json, dict):
                if 'data' in resp_json and isinstance(resp_json['data'], list):
                     to_confirm = resp_json['data']
                else:
                     to_confirm = [resp_json]
            
            if not to_confirm:
                print("⚠️ Nessuna prenotazione da confermare ricevuta.")
                return

            # STEP 2: CONFIRM
            for entry in to_confirm:
                entry_id = entry.get('entry')
                if not entry_id:
                     print(f"⚠️ Dati entry incompleti: {entry}")
                     continue
                
                print(f"Conferma prenotazione {entry_id} in corso...")
                url_confirm = f"{BASE_URL}/entry/confirm/{entry_id}"
                
                res_conf = requests.post(url_confirm, headers=headers, cookies=COOKIES)
                if res_conf.status_code == 200:
                    print(f"✅ Prenotazione {entry_id} CONFERMATA con successo!")
                else:
                    print(f"❌ Errore conferma {entry_id}: {res_conf.status_code}")
                    print(res_conf.text)
                    
        else:
            print(f"❌ Errore HTTP STORE {res.status_code}")
            print(res.text)
            if res.status_code == 500:
                print("💡 Possibile causa: Hai già una prenotazione attiva o limite superato.")
            
    except Exception as e:
        print(f"Errore richiesta: {e}")

if __name__ == "__main__":
    visualizza_mie_prenotazioni_oggi()
    
    print("\nQuando vuoi prenotare?")
    print("1) Oggi")
    print("2) Domani")
    scelta_giorno = input("Scelta (1/2): ")
    
    target_date = datetime.now()
    if scelta_giorno == "2":
        target_date = target_date + timedelta(days=1)
    
    slots = mostra_slot_disponibili(target_date)
    
    if slots:
        risposta = input("\nVuoi prenotare uno slot? (si/no): ").lower()
        if risposta in ['s', 'si', 'y', 'yes']:
            print("\nSlot disponibili:")
            
            # Mostriamo un menu numerato
            idx = 1
            for s in slots:
                 print(f"{idx}) {s}")
                 idx += 1
            
            try:
                scelta = int(input("Scegli il numero dello slot: "))
                if 1 <= scelta <= len(slots):
                    slot_scelto = slots[scelta - 1]
                    prenota_slot(target_date, slot_scelto)
                else:
                    print("Scelta non valida.")
            except ValueError:
                print("Input non valido.")