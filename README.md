# RythuSetu AP — Mandi & Cold-Storage Matcher

**RythuSetu AP** is a bilingual (English & తెలుగు) Progressive Web App (PWA) and FastAPI decision-support platform built for Andhra Pradesh farmers and Farmer Producer Organizations (FPOs). It helps growers decide whether to **sell produce today at the highest-netting AP mandi** or **store produce in a nearby cold storage** to avoid distress-sale price crashes.

---

## Key Features

1. **Smart Sell-vs-Store Matcher:** Calculates Haversine transport distance (`₹18/MT/km` baseline), cold-storage chamber fees, and projected holding returns across 6 major AP crops (Tomato, Guntur Chilli, Banganapalle Mango, Onion, Groundnut, Banana).
2. **Live Mandi Price Board:** Filterable Andhra Pradesh market yard rates (Madanapalle, Guntur Mirchi Yard, Nunna Vijayawada, Kurnool, Tirupati, Rajamahendravaram, Anakapalli) with interactive 7-day Chart.js price trend visualizations.
3. **Cold-Storage Vacancy Directory:** Searchable directory of AP cold-storage hubs (seeded from [National Horticulture Board (NHB)](https://www.nhb.gov.in/) district listings) showing chamber temperature zones, ₹/MT/day rates, and live available capacity.
4. **1-Click Slot Reservation & Price Alerts:** Full SQLite-backed booking and target-price alert workflows with instant reference IDs.
5. **Bilingual & Offline-First PWA:** Instant English / Telugu (`తెలుగు`) UI switching and Service Worker (`sw.js`) caching for low-connectivity rural areas.

---

## Project Structure

```text
mandi-cold-storage-matcher/
├── backend/
│   └── main.py              # FastAPI REST API + SQLite auto-seeding + static PWA host
├── frontend/
│   ├── index.html           # Bilingual Tailwind + Chart.js PWA interface
│   ├── manifest.json        # PWA install manifest
│   └── sw.js                # Offline-first Service Worker
├── docs/
│   ├── API.md               # REST API endpoint reference
│   ├── DEPLOYMENT.md        # Step-by-step online deployment (Render, Docker, Vercel)
│   └── IDEATHON_PITCH.md    # 5-minute ideathon pitch & impact model
├── tests/
│   └── test_api.py          # Automated unittest suite
├── Dockerfile               # Production container image
├── render.yaml              # 1-click Render Blueprint
├── vercel.json              # Vercel serverless routing
├── requirements.txt         # Python dependencies
└── .env.example             # Environment configuration template
```

---

## Quick Start (Local)

### 1. Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the Application
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
Open **http://localhost:8000** in your browser. Interactive Swagger API docs are available at **http://localhost:8000/docs**.

### 3. Run Automated Tests
```bash
python3 -m unittest discover -s tests -v
```

---

## Data & Future Integrations
- Market prices and chamber vacancies in this repository use a **seeded demo dataset** grounded in real Andhra Pradesh agricultural hubs ([KVK Chittoor](https://www.kvkchittoor.org/district-profile.html), [NHB Cold Storage MIS](https://www.nhb.gov.in/)).
- For production rollout, replace the `SEED_MANDIS` loader in `backend/main.py` with scheduled ingestion from **Agmarknet / e-NAM** APIs and SMS/WhatsApp gateway webhooks (e.g., Twilio or Gupshup) for `/api/alerts`.
