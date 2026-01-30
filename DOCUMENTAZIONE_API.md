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
          "nome": "<NAME>",
          "cognome": "<SURNAME>",
          "email": "<EMAIL>"
      },
      "servizio": {},              // Empty object
      "backoffice": {},            // Empty object
      "risorsa": null,             // Null (auto-assigned)
      "recaptchaToken": null,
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

## ⚠️ Troubleshooting

| Error | Meaning | Solution |
|-------|---------|----------|
| **401 Unauthorized** | Token expired or invalid cookies. | Update `TOKEN` and refresh `PHPSESSID`/`CASTGC` cookies from browser. |
| **422 Unprocessable Entity** | Invalid Payload. | Check `cliente` field is `"biblio"`, times are UNIX integers, and `utente` object is complete. |
| **500 Server Error** | Server-side rejection. | **Limit Exceeded**: You likely already have a reservation for this day. Cancel it first. |
| **404 Not Found** | Wrong URL. | Verify URL structure. Note difference between `/reservations` and `/entry`. |

## 🕹️ Operations Summary for `prova.py`
The provided script `prova.py` implements the full flow:
1.  **Reads User Data**: Decodes your JWT to get name/email.
2.  **Unlocks Access**: Uses Session Cookies.
3.  **Finds Slots**: Fetches schedule for the day.
4.  **Books**: Executes the `STORE` -> `CONFIRM` loop automatically.