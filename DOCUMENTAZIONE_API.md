# 📚 Unimi Planning API Documentation

Unofficial, exhaustive documentation for the **University of Milan's Library Booking System** (`prenotabiblio.sba.unimi.it`).
This guide details the authentication process, verified endpoints, and the specific 2-step workflow required to create reservations programmatically.

---

## 🔐 Authentication & Session

The API requires a combination of **JWT Authentication** and **Session Cookies** to function correctly, especially for write operations (bookings).

### 1. Headers
Every request should include the following standard headers:
```http
Authorization: Bearer <YOUR_JWT_TOKEN>
X-CLIENTE: 2
Accept: application/json
Content-Type: application/json;charset=utf-8
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
Origin: https://prenotabiblio.sba.unimi.it
Referer: https://prenotabiblio.sba.unimi.it/portalePlanning/biblio
```
> **Note**: For the `/entry/store` endpoint, the `X-CLIENTE` header is implicitly handled by the payload, but keeping it as `2` or `biblio` in headers is good practice.

### 2. Cookies
The server enforces session state. You **MUST** include valid cookies extracted from an authenticated browser session.
```python
COOKIES = {
    "PHPSESSID": "<value>",
    "CASTGC": "<value>",
    "user": "<YOUR_JWT_TOKEN>"
}
```
*Without these cookies, booking attempts will likely fail.*

---

## 📡 Endpoints

### 1. Get Last/Active Reservation
Retrieves the most recent or currently active booking for the user.

- **Method**: `POST`
- **URL**: `/api/reservations/last/2` (The `2` is a constant ID for the portal context).
- **Payload**:
  ```json
  { "user": "<JWT_TOKEN>" }
  ```
- **Response**:
  ```json
  {
      "entry": {
          "day_time": "2026-01-29",
          "start_time": 1769673600, // Unix Timestamp
          "end_time": 1769706000,   // Unix Timestamp
          "risorsa": { "resource_name": "Posto P1..." },
          "area": { "area_name": "Biblioteca BICF" }
      },
      "stato": "CONFERMATA"
  }
  ```

### 2. Check Availability (Schedule)
Retrieves the schedule and free slots for a specific Area and Service.

- **Method**: `GET`
- **URL**: `/api/entry/{SERVICE_ID}/schedule/{YYYY-MM}/{AREA_ID}/3600`
- **Example**: `/api/entry/50/schedule/2026-01/25/3600`
    - `50` = Service ID (BICF 1° Piano)
    - `25` = Area ID (BICF)
    - `3600` = Slot duration (1 hour) or resolution.
- **Query Params**: `user_primary={FISCAL_CODE}` (Required)
- **Cookies**: Required.
- **Response**:
  ```json
  {
      "schedule": {
          "2026-01-29": ["17:00-18:00", "19:00-23:00", ...],
          "2026-01-30": [...]
      }
  }
  ```

---

## 🟢 Booking Workflow (The "Store -> Confirm" Process)

Creating a reservation is a **two-step process**. You must first "store" the request (create a pending entry) and then "confirm" it.

### Step 1: STORE
Creates a pending reservation.

- **Method**: `POST`
- **URL**: `/api/entry/store`
- **Headers**: Standard headers.
- **Cookies**: **REQUIRED**.
- **Payload**:
  ```json
  {
      "reservation_number": 0,
      "cliente": "biblio",          // CRITICAL: Must be "biblio", not numeric ID
      "start_time": 1769709600,     // Unix Timestamp (integer)
      "end_time": 1769724000,       // Unix Timestamp (integer)
      "durata": 14400,              // Seconds (end - start)
      "entry_type": 50,             // Service ID
      "area": 25,                   // Area ID
      "public_primary": "<FISCAL_CODE>",
      "utente": {                   // Extracted from JWT Token
          "codice_fiscale": "<FISCAL_CODE>",
          "cognome_nome": "<SURNAME> <NAME>", // CRITICAL: Combined field, typically Title Case
          "email": "<EMAIL>"
      },
      "servizio": {},              // Empty object required
      "backoffice": {},            // Empty object required
      "risorsa": null,             // Null required
      "recaptchaToken": null,      // Or proper token if available
      "timezone": "Europe/Rome"
  }
  ```
- **Response**:
  *   **Success**: Returns a JSON object (or list of objects) containing the created entry/entries. Key field: `entry` (the ID of the reservation, e.g., `4123456`).
  *   **Error 422**: "The given data was invalid" -> Check `cliente` is "biblio".
  *   **Error 500**: Usually means "Business Logic Error", e.g., user already has a reservation for this day.

### Step 2: CONFIRM
Finalizes the pending reservation.

- **Method**: `POST`
- **URL**: `/api/entry/confirm/{ENTRY_ID}`
    - `{ENTRY_ID}` comes from the Step 1 response.
- **Cookies**: **REQUIRED**.
- **Payload**: None (Body empty).
- **Response**:
  *   **200 OK**: Reservation confirmed.

---

## 🧩 Constants & IDs

| Name | ID | Description |
|------|----|-------------|
| **Area** | `25` | Biblioteca BICF (Edificio U6, Milano) |
| **Service** | `50` | Posto Lettura 1° Piano / Last Minute |
| **Client** | `biblio` | Client slug for API calls (use `2` for reading calls) |

## ⚠️ Troubleshooting & Common Issues

| Error | Meaning | Solution |
|-------|---------|----------|
| **401 Unauthorized** | Token expired or invalid cookies. | Update `TOKEN` and refresh `PHPSESSID`/`CASTGC` cookies from browser. |
| **422 Unprocessable Entity** | Invalid Payload. | Check `cliente` field is `"biblio"`, times are UNIX integers, and `utente` object is complete. |
| **500 Server Error** | Server-side rejection. | **Limit Exceeded**: You likely already have a reservation for this day. Cancel it first. |
| **404 Not Found** | Wrong URL. | Verify URL structure. Note difference between `/reservations` and `/entry`. |
| **Cookies not passed** | Missing session cookies. | Ensure `cookies=COOKIES` parameter is included in ALL requests. |

### Detailed Debugging Guide

For comprehensive debugging analysis and troubleshooting steps, see `DEBUGGING_ANALYSIS.md`. This document includes:

- Complete problem analysis with code fixes
- Step-by-step debugging workflow
- Common failure scenarios and solutions
- Automated test script (`debug_test.py`)
- Resolution checklist

### Quick Debugging Steps

1. **Test authentication:**
   ```bash
   python3 debug_test.py
   ```

2. **Check current reservations:**
   ```python
   visualizza_mie_prenotazioni_oggi()
   ```

3. **Enable DEBUG logging** in `prova.py` for detailed request/response information.

### Most Common Fix: Missing Cookies

**Problem:** Many API calls fail because cookies are not passed.

**Solution:** Always include `cookies=COOKIES` parameter:

```python
# ❌ WRONG
res = requests.post(url, headers=headers, json=payload)

# ✅ CORRECT
res = requests.post(url, headers=headers, json=payload, cookies=COOKIES)
```

This is especially critical for:
- `/api/entry/store`
- `/api/entry/confirm/{id}`
- `/api/entry/{id}/schedule/{date}`

## 🕹️ Operations Summary for `prova.py`
The provided script `prova.py` implements the full flow:
1.  **Reads User Data**: Decodes your JWT to get name/email.
2.  **Unlocks Access**: Uses Session Cookies.
3.  **Finds Slots**: Fetches schedule for the day.
4.  **Books**: Executes the `STORE` -> `CONFIRM` loop automatically.

---

## 🔧 Implementation Details for Developers

### Authentication Flow
The system uses a dual authentication mechanism:
1. **JWT Token**: Contains user information and authorization
2. **Session Cookies**: Maintains browser session state

**How to get authentication data:**
1. Login to `https://prenotabiblio.sba.unimi.it/portalePlanning/biblio`
2. Open browser DevTools → Network tab
3. Make any API call and extract:
   - JWT token from `user` cookie or Authorization header
   - Session cookies: `PHPSESSID` and `CASTGC`

### Common Pitfalls & Solutions

#### 1. Client Field Confusion
```python
# ❌ WRONG (causes 422 errors)
"cliente": 2

# ✅ CORRECT
"cliente": "biblio"
```
The `cliente` field must be the string `"biblio"` for booking operations, not the numeric ID used for read operations.

#### 2. Email Format Issues
The JWT token may contain malformed emails (missing @). The script automatically fixes:
```python
# From: "tommasogiorgio.bianco studenti.unimi.it"  
# To: "tommasogiorgio.bianco@studenti.unimi.it"
email = email.replace(" studenti.", "@studenti.")
```

#### 3. Timestamp Format
All time values must be Unix timestamps (integers):
```python
import datetime
ts_start = int(datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M").timestamp())
```

#### 4. Cookie Management
Cookies expire and must be refreshed periodically:
- `PHPSESSID`: Session ID (short-lived)
- `CASTGC`: CAS ticket (medium-lived)
- `user`: JWT token (longer-lived)

### API Rate Limiting
- Unknown exact limits, but aggressive booking may trigger 500 errors
- Always check existing reservations before booking
- Implement proper error handling and retry logic

### Response Structures

#### Store Response Variations
The `/api/entry/store` endpoint can return different JSON structures:
```json
// Single entry
{"entry": 123456, "status": "pending"}

// Multiple entries  
{"data": [{"entry": 123456}, {"entry": 123457}]}

// List format
[{"entry": 123456}]
```
Your code should handle all three formats.

#### Error Response Format
```json
{
  "message": "The given data was invalid",
  "errors": {
    "cliente": ["The cliente field is required."]
  }
}
```

### Full Booking Workflow Example

```python
import requests
import base64
import json
from datetime import datetime

def book_slot(target_date, start_time, end_time):
    # 1. Parse slot times
    dt_start = datetime.strptime(f"{target_date} {start_time}", "%Y-%m-%d %H:%M")
    dt_end = datetime.strptime(f"{target_date} {end_time}", "%Y-%m-%d %H:%M")
    
    # 2. Prepare payload
    payload = {
        "reservation_number": 0,
        "cliente": "biblio",  # CRITICAL - must be string, not integer
        "start_time": int(dt_start.timestamp()),
        "end_time": int(dt_end.timestamp()),
        "durata": int(dt_end.timestamp() - dt_start.timestamp()),
        "entry_type": 50,  # Service ID for BICF 1° Piano
        "area": 25,        # Area ID for BICF
        "public_primary": "YOUR_FISCAL_CODE",
        "utente": {
            "codice_fiscale": "YOUR_FISCAL_CODE",
            "nome": "Your Name",
            "cognome": "Your Surname", 
            "email": "your.email@studenti.unimi.it"
        },
        "servizio": {},
        "backoffice": {},
        "risorsa": None,
        "recaptchaToken": None,
        "timezone": "Europe/Rome"
    }
    
    # 3. Store reservation
    store_response = requests.post(
        "https://prenotabiblio.sba.unimi.it/portalePlanningAPI/api/entry/store",
        headers=headers,
        json=payload,
        cookies=COOKIES
    )
    
    # 4. Extract entry ID and confirm
    if store_response.status_code == 200:
        entry_data = store_response.json()
        entry_id = extract_entry_id(entry_data)  # Handle different response formats
        
        confirm_response = requests.post(
            f"https://prenotabiblio.sba.unimi.it/portalePlanningAPI/api/entry/confirm/{entry_id}",
            headers=headers,
            cookies=COOKIES
        )
        
        return confirm_response.status_code == 200
```

### Testing & Debugging

#### Manual Testing with curl
Use the provided curl commands to test endpoints manually before implementing in code.

#### Common Debugging Steps
1. **Check authentication**: Verify token is valid with `/api/reservations/last/2`
2. **Check availability**: Test schedule endpoint for your target date
3. **Validate payload**: Ensure all required fields are present and correctly formatted
4. **Monitor responses**: Pay attention to 500 errors (business logic violations)

#### Logging Best Practices
```python
import logging
logging.basicConfig(level=logging.INFO)

logger.info(f"Attempting booking for {target_date} {slot}")
logger.debug(f"Payload: {json.dumps(payload, indent=2)}")
logger.info(f"Store response: {store_response.status_code} - {store_response.text}")
```

### Security Considerations
- Never commit tokens or cookies to version control
- Use environment variables for sensitive data
- Implement proper token refresh mechanisms
- Be aware of session timeouts

---

## 🛑 Token Lifecycle & ReCAPTCHA (Critical)

### Token Durations
Understanding which tokens change and when is crucial for debugging:

| Token Name | Source | Type | Lifecycle |
|:---:|:---:|:---:|:---|
| **`user`** | Cookie / Header | JWT | **Static / Long-lived**. Changes rarely (days/weeks). Contains user identity. |
| **`PHPSESSID`** | Cookie | Session | **Static**. Tied to your browser session. Changes only on logout/timeout. |
| **`CASTGC`** | Cookie | SSO Ticket | **Dynamic**. Changes frequently when the SSO session refreshes. |
| **`arielauth`** | Cookie | SSO/Service | **Static**. usually stable for the session duration. |
| **`recaptcha`** | HTML/JS | v3 Token | **Volatile**. Created client-side by Google JS. **Expires in ~2 minutes**. One-time use. |

### The ReCAPTCHA Barrier
The API enforces Google reCAPTCHA v3 on the `/entry/store` endpoint.

1.  **Browser**: Loads Google's JS → Generates token → Sends to API.
2.  **API**: Validates token with Google → If valid, processes booking.
3.  **Script/Curl**: Cannot generate this token without a real browser context.

**Result**: Automated booking via simple HTTP requests is **impossible** without external browser automation (e.g., Puppeteer, Selenium) to generate fresh tokens. Read-only operations (`last/2`, `schedule`) do **not** require reCAPTCHA.