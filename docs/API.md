# REST API Reference — RythuSetu AP

Base URL (local): `http://localhost:8000`  
Interactive OpenAPI / Swagger UI: `/docs`

---

## 1. Health Check
- **GET** `/api/health`
- **Response (`200 OK`):**
```json
{
  "status": "ok",
  "service": "RythuSetu AP Mandi & Cold-Storage Matcher",
  "timestamp": "2026-11-25T14:30:00+00:00"
}
```

## 2. List Mandis
- **GET** `/api/mandis?crop=Tomato&district=Annamayya&search=Madanapalle`
- **Query Parameters (all optional):** `crop`, `district`, `search`
- **Response (`200 OK`):** Returns `{ "items": [...], "count": N }` with 7-day price arrays (`trend_7d`), coordinates, and daily arrivals.

## 3. List Cold Storages
- **GET** `/api/cold-storages?district=Guntur&crop=Guntur%20Chilli&min_tons=10`
- **Query Parameters (all optional):** `district`, `crop`, `min_tons`
- **Response (`200 OK`):** Returns `{ "items": [...], "count": N }` with `available_mt`, `rate_per_ton_day`, and `temp_zone`.

## 4. Smart Sell-vs-Store Matcher
- **POST** `/api/match`
- **Request Body:**
```json
{
  "crop": "Tomato",
  "quantity_tons": 5,
  "origin_hub": "Madanapalle",
  "hold_days": 14
}
```
- **Response (`200 OK`):** Returns `recommendation` (`"STORE_AND_HOLD"` or `"SELL_TODAY"`), `net_advantage_inr`, `best_mandi`, and `best_storage`.

## 5. Cold-Storage Bookings
- **GET** `/api/bookings` — List all confirmed reservations.
- **POST** `/api/bookings` — Reserve capacity (atomically decrements `available_mt` in SQLite).
- **DELETE** `/api/bookings/{booking_id}` — Cancel reservation and restore chamber capacity.

## 6. Price Alerts
- **GET** `/api/alerts` — List active target-price alerts.
- **POST** `/api/alerts` — Create a new alert (`crop`, `district`, `target_price_quintal`, `phone`).
- **DELETE** `/api/alerts/{alert_id}` — Remove an alert.
