import math
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "rythumitra.db"

app = FastAPI(
    title="RythuSetu AP — Mandi & Cold-Storage Matcher API",
    description="Decision-support API for Andhra Pradesh farmers to compare live mandi prices against cold-storage holding economics.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Grounded Andhra Pradesh Reference Dataset (Sample Ideathon Demo Feed)
# ---------------------------------------------------------------------------
ORIGIN_HUBS = {
    "Madanapalle": {"lat": 13.5503, "lng": 78.5029, "district": "Annamayya"},
    "Guntur": {"lat": 16.3067, "lng": 80.4365, "district": "Guntur"},
    "Vijayawada": {"lat": 16.5062, "lng": 80.6480, "district": "NTR"},
    "Kurnool": {"lat": 15.8281, "lng": 78.0373, "district": "Kurnool"},
    "Tirupati": {"lat": 13.6288, "lng": 79.4192, "district": "Tirupati"},
    "Rajamahendravaram": {"lat": 17.0005, "lng": 81.8040, "district": "East Godavari"},
    "Srikakulam": {"lat": 18.2949, "lng": 83.8938, "district": "Srikakulam"},
}

CROP_PROFILES = {
    "Tomato": {"shelf_life_days": 21, "projected_gain_pct_14d": 28, "optimal_temp": "10–13°C"},
    "Guntur Chilli": {"shelf_life_days": 180, "projected_gain_pct_14d": 12, "optimal_temp": "2–4°C"},
    "Banganapalle Mango": {"shelf_life_days": 28, "projected_gain_pct_14d": 22, "optimal_temp": "10–12°C"},
    "Onion": {"shelf_life_days": 90, "projected_gain_pct_14d": 18, "optimal_temp": "0–2°C"},
    "Groundnut": {"shelf_life_days": 150, "projected_gain_pct_14d": 10, "optimal_temp": "4–8°C"},
    "Banana": {"shelf_life_days": 18, "projected_gain_pct_14d": 16, "optimal_temp": "12–14°C"},
}

SEED_MANDIS = [
    {
        "id": "mnd-madanapalle-tomato",
        "name": "Madanapalle Agricultural Market Yard",
        "district": "Annamayya",
        "crop": "Tomato",
        "price_per_quintal": 1450,
        "trend_7d": [1800, 1720, 1650, 1580, 1500, 1480, 1450],
        "lat": 13.5503,
        "lng": 78.5029,
        "arrivals_tons": 420,
    },
    {
        "id": "mnd-tirupati-tomato",
        "name": "Tirupati Market Yard",
        "district": "Tirupati",
        "crop": "Tomato",
        "price_per_quintal": 1750,
        "trend_7d": [1900, 1880, 1820, 1790, 1760, 1740, 1750],
        "lat": 13.6288,
        "lng": 79.4192,
        "arrivals_tons": 165,
    },
    {
        "id": "mnd-guntur-chilli",
        "name": "Guntur Mirchi Yard",
        "district": "Guntur",
        "crop": "Guntur Chilli",
        "price_per_quintal": 14200,
        "trend_7d": [13800, 13950, 14000, 14100, 14050, 14150, 14200],
        "lat": 16.3067,
        "lng": 80.4365,
        "arrivals_tons": 680,
    },
    {
        "id": "mnd-nunna-mango",
        "name": "Nunna Mango Market, Vijayawada",
        "district": "NTR",
        "crop": "Banganapalle Mango",
        "price_per_quintal": 3600,
        "trend_7d": [3900, 3850, 3800, 3720, 3680, 3620, 3600],
        "lat": 16.5662,
        "lng": 80.6924,
        "arrivals_tons": 310,
    },
    {
        "id": "mnd-tirupati-mango",
        "name": "Tirupati Mango Mandi",
        "district": "Tirupati",
        "crop": "Banganapalle Mango",
        "price_per_quintal": 3850,
        "trend_7d": [3950, 3920, 3900, 3880, 3860, 3840, 3850],
        "lat": 13.6288,
        "lng": 79.4192,
        "arrivals_tons": 190,
    },
    {
        "id": "mnd-kurnool-onion",
        "name": "Kurnool Agricultural Market Yard",
        "district": "Kurnool",
        "crop": "Onion",
        "price_per_quintal": 2100,
        "trend_7d": [2300, 2250, 2200, 2180, 2140, 2120, 2100],
        "lat": 15.8281,
        "lng": 78.0373,
        "arrivals_tons": 390,
    },
    {
        "id": "mnd-kurnool-groundnut",
        "name": "Kurnool Oilseeds Yard",
        "district": "Kurnool",
        "crop": "Groundnut",
        "price_per_quintal": 5950,
        "trend_7d": [5850, 5880, 5900, 5920, 5910, 5940, 5950],
        "lat": 15.8281,
        "lng": 78.0373,
        "arrivals_tons": 240,
    },
    {
        "id": "mnd-rjy-banana",
        "name": "Rajamahendravaram Market Yard",
        "district": "East Godavari",
        "crop": "Banana",
        "price_per_quintal": 1950,
        "trend_7d": [2100, 2080, 2040, 2000, 1980, 1960, 1950],
        "lat": 17.0005,
        "lng": 81.8040,
        "arrivals_tons": 275,
    },
    {
        "id": "mnd-anakapalli-onion",
        "name": "Anakapalli Market Yard",
        "district": "Anakapalli",
        "crop": "Onion",
        "price_per_quintal": 2350,
        "trend_7d": [2400, 2390, 2380, 2360, 2350, 2340, 2350],
        "lat": 17.6913,
        "lng": 83.0039,
        "arrivals_tons": 145,
    },
]

SEED_STORAGES = [
    {
        "id": "cs-sairam-madanapalle",
        "name": "Sai Ram Cold Storage",
        "address": "NH 205, Kadiri Road, Madanapalle",
        "district": "Annamayya",
        "total_capacity_mt": 4000,
        "available_mt": 1150,
        "rate_per_ton_day": 38,
        "temp_zone": "10–13°C / 2–4°C",
        "supported_crops": "Tomato,Banganapalle Mango,Groundnut",
        "lat": 13.5620,
        "lng": 78.5150,
        "phone": "+91-8571-224108",
    },
    {
        "id": "cs-punganur",
        "name": "Punganur Cold Storage",
        "address": "MBY Road / NH 219, Punganur",
        "district": "Chittoor",
        "total_capacity_mt": 3500,
        "available_mt": 920,
        "rate_per_ton_day": 35,
        "temp_zone": "10–13°C",
        "supported_crops": "Tomato,Banganapalle Mango",
        "lat": 13.3670,
        "lng": 78.5750,
        "phone": "+91-8581-252319",
    },
    {
        "id": "cs-madanapalli-ctm",
        "name": "Madanapalli Cold Storage",
        "address": "CTM Road, Madanapalle",
        "district": "Annamayya",
        "total_capacity_mt": 3000,
        "available_mt": 640,
        "rate_per_ton_day": 40,
        "temp_zone": "2–8°C",
        "supported_crops": "Tomato,Onion,Groundnut",
        "lat": 13.5450,
        "lng": 78.4920,
        "phone": "+91-8571-228940",
    },
    {
        "id": "cs-kandaveedu-guntur",
        "name": "Kandaveedu Cold Storage Pvt. Ltd.",
        "address": "Behind Mirchi Yard, Nallapadu Road, Guntur",
        "district": "Guntur",
        "total_capacity_mt": 6500,
        "available_mt": 1840,
        "rate_per_ton_day": 32,
        "temp_zone": "2–4°C",
        "supported_crops": "Guntur Chilli,Groundnut",
        "lat": 16.2980,
        "lng": 80.4120,
        "phone": "+91-863-2291104",
    },
    {
        "id": "cs-krishna-guntur",
        "name": "Krishna Cold Storage Pvt. Ltd.",
        "address": "Nallapadu Road, Guntur",
        "district": "Guntur",
        "total_capacity_mt": 5500,
        "available_mt": 1290,
        "rate_per_ton_day": 34,
        "temp_zone": "2–4°C",
        "supported_crops": "Guntur Chilli,Onion,Groundnut",
        "lat": 16.2950,
        "lng": 80.4080,
        "phone": "+91-863-2294482",
    },
    {
        "id": "cs-rasana-vijayawada",
        "name": "Rasana Cold Storage Pvt. Ltd.",
        "address": "Auto Nagar Industrial Estate, Vijayawada",
        "district": "NTR",
        "total_capacity_mt": 5000,
        "available_mt": 1460,
        "rate_per_ton_day": 42,
        "temp_zone": "4–12°C",
        "supported_crops": "Banganapalle Mango,Banana,Tomato",
        "lat": 16.5190,
        "lng": 80.6300,
        "phone": "+91-866-2543210",
    },
    {
        "id": "cs-lalacheruvu-rjy",
        "name": "Lalacheruvu Cold Storage Hub",
        "address": "Lalacheruvu, Rajamahendravaram",
        "district": "East Godavari",
        "total_capacity_mt": 4200,
        "available_mt": 980,
        "rate_per_ton_day": 39,
        "temp_zone": "4–12°C",
        "supported_crops": "Banana,Banganapalle Mango,Onion",
        "lat": 17.0210,
        "lng": 81.8120,
        "phone": "+91-883-2467812",
    },
    {
        "id": "cs-vedamata-srikakulam",
        "name": "Vedamata Cold Storage",
        "address": "NH 5, Munasabpeta, Srikakulam",
        "district": "Srikakulam",
        "total_capacity_mt": 3200,
        "available_mt": 1120,
        "rate_per_ton_day": 36,
        "temp_zone": "2–6°C",
        "supported_crops": "Onion,Tomato,Groundnut,Banana",
        "lat": 18.3080,
        "lng": 83.9160,
        "phone": "+91-8942-227711",
    },
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS mandis (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            district TEXT NOT NULL,
            crop TEXT NOT NULL,
            price_per_quintal REAL NOT NULL,
            trend_7d TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            arrivals_tons REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cold_storages (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            district TEXT NOT NULL,
            total_capacity_mt REAL NOT NULL,
            available_mt REAL NOT NULL,
            rate_per_ton_day REAL NOT NULL,
            temp_zone TEXT NOT NULL,
            supported_crops TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            phone TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            storage_id TEXT NOT NULL,
            storage_name TEXT NOT NULL,
            farmer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            crop TEXT NOT NULL,
            quantity_tons REAL NOT NULL,
            days INTEGER NOT NULL,
            estimated_cost_inr REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id TEXT PRIMARY KEY,
            crop TEXT NOT NULL,
            district TEXT NOT NULL,
            target_price_quintal REAL NOT NULL,
            phone TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    if cur.execute("SELECT COUNT(*) FROM mandis").fetchone()[0] == 0:
        for m in SEED_MANDIS:
            cur.execute(
                """
                INSERT INTO mandis (id, name, district, crop, price_per_quintal, trend_7d, lat, lng, arrivals_tons)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    m["id"],
                    m["name"],
                    m["district"],
                    m["crop"],
                    m["price_per_quintal"],
                    ",".join(str(x) for x in m["trend_7d"]),
                    m["lat"],
                    m["lng"],
                    m["arrivals_tons"],
                ),
            )

    if cur.execute("SELECT COUNT(*) FROM cold_storages").fetchone()[0] == 0:
        for s in SEED_STORAGES:
            cur.execute(
                """
                INSERT INTO cold_storages (id, name, address, district, total_capacity_mt, available_mt, rate_per_ton_day, temp_zone, supported_crops, lat, lng, phone)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    s["id"],
                    s["name"],
                    s["address"],
                    s["district"],
                    s["total_capacity_mt"],
                    s["available_mt"],
                    s["rate_per_ton_day"],
                    s["temp_zone"],
                    s["supported_crops"],
                    s["lat"],
                    s["lng"],
                    s["phone"],
                ),
            )

    conn.commit()
    conn.close()


init_db()


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class MatchRequest(BaseModel):
    crop: str = Field(..., examples=["Tomato"])
    quantity_tons: float = Field(..., gt=0, le=500, examples=[5.0])
    origin_hub: str = Field(..., examples=["Madanapalle"])
    hold_days: int = Field(14, ge=3, le=120)


class BookingCreate(BaseModel):
    storage_id: str
    farmer_name: str = Field(..., min_length=2, max_length=80)
    phone: str = Field(..., min_length=8, max_length=20)
    crop: str
    quantity_tons: float = Field(..., gt=0, le=500)
    days: int = Field(..., ge=1, le=180)


class AlertCreate(BaseModel):
    crop: str
    district: str
    target_price_quintal: float = Field(..., gt=0)
    phone: str = Field(..., min_length=8, max_length=20)


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "RythuSetu AP Mandi & Cold-Storage Matcher",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/mandis")
def list_mandis(
    crop: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM mandis").fetchall()
    conn.close()

    results = []
    for r in rows:
        item = dict(r)
        item["trend_7d"] = [int(float(x)) for x in item["trend_7d"].split(",")]
        if crop and crop.lower() != "all" and item["crop"].lower() != crop.lower():
            continue
        if district and district.lower() != "all" and item["district"].lower() != district.lower():
            continue
        if search:
            q = search.lower()
            if q not in item["name"].lower() and q not in item["district"].lower() and q not in item["crop"].lower():
                continue
        results.append(item)
    return {"items": results, "count": len(results)}


@app.get("/api/cold-storages")
def list_cold_storages(
    district: Optional[str] = Query(None),
    crop: Optional[str] = Query(None),
    min_tons: float = Query(0, ge=0),
):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM cold_storages").fetchall()
    conn.close()

    results = []
    for r in rows:
        item = dict(r)
        item["supported_crops_list"] = [c.strip() for c in item["supported_crops"].split(",")]
        if district and district.lower() != "all" and item["district"].lower() != district.lower():
            continue
        if crop and crop.lower() != "all":
            if not any(c.lower() == crop.lower() for c in item["supported_crops_list"]):
                continue
        if item["available_mt"] < min_tons:
            continue
        results.append(item)
    return {"items": results, "count": len(results)}


@app.post("/api/match")
def compute_match(payload: MatchRequest):
    if payload.origin_hub not in ORIGIN_HUBS:
        raise HTTPException(status_code=400, detail=f"Unknown origin hub: {payload.origin_hub}")
    origin = ORIGIN_HUBS[payload.origin_hub]
    crop_info = CROP_PROFILES.get(
        payload.crop, {"shelf_life_days": 30, "projected_gain_pct_14d": 15, "optimal_temp": "4–10°C"}
    )

    conn = get_conn()
    mandi_rows = [dict(r) for r in conn.execute("SELECT * FROM mandis WHERE LOWER(crop)=LOWER(?)", (payload.crop,)).fetchall()]
    if not mandi_rows:
        mandi_rows = [dict(r) for r in conn.execute("SELECT * FROM mandis").fetchall()]
    storage_rows = [dict(r) for r in conn.execute("SELECT * FROM cold_storages WHERE available_mt >= ?", (payload.quantity_tons,)).fetchall()]
    conn.close()

    # Transport assumption: ₹18 per km per ton (mini-truck / tractor pooled)
    transport_rate_per_km_ton = 18.0

    best_mandi = None
    for m in mandi_rows:
        dist = haversine_km(origin["lat"], origin["lng"], m["lat"], m["lng"])
        transport_cost = round(dist * transport_rate_per_km_ton * payload.quantity_tons)
        gross = round(m["price_per_quintal"] * 10 * payload.quantity_tons)  # 1 ton = 10 quintals
        net = gross - transport_cost
        candidate = {
            **m,
            "distance_km": dist,
            "transport_cost_inr": transport_cost,
            "gross_revenue_inr": gross,
            "net_revenue_inr": net,
        }
        if best_mandi is None or candidate["net_revenue_inr"] > best_mandi["net_revenue_inr"]:
            best_mandi = candidate

    # Filter storages supporting the crop if possible
    matching_storages = [
        s for s in storage_rows if any(c.strip().lower() == payload.crop.lower() for c in s["supported_crops"].split(","))
    ] or storage_rows

    if not matching_storages:
        raise HTTPException(status_code=404, detail="No cold storage with sufficient capacity found.")

    effective_gain_pct = crop_info["projected_gain_pct_14d"] * min(payload.hold_days, crop_info["shelf_life_days"]) / 14.0
    projected_price_quintal = round(best_mandi["price_per_quintal"] * (1 + effective_gain_pct / 100.0))

    best_storage = None
    for s in matching_storages:
        dist = haversine_km(origin["lat"], origin["lng"], s["lat"], s["lng"])
        transport_cost = round(dist * transport_rate_per_km_ton * payload.quantity_tons)
        storage_fee = round(s["rate_per_ton_day"] * payload.quantity_tons * payload.hold_days)
        projected_gross = round(projected_price_quintal * 10 * payload.quantity_tons)
        net = projected_gross - storage_fee - transport_cost
        candidate = {
            **s,
            "distance_km": dist,
            "transport_cost_inr": transport_cost,
            "storage_fee_inr": storage_fee,
            "projected_price_quintal": projected_price_quintal,
            "projected_gross_inr": projected_gross,
            "net_revenue_inr": net,
        }
        if best_storage is None or candidate["net_revenue_inr"] > best_storage["net_revenue_inr"]:
            best_storage = candidate

    advantage = best_storage["net_revenue_inr"] - best_mandi["net_revenue_inr"]
    recommendation = "STORE_AND_HOLD" if advantage > 0 else "SELL_TODAY"

    return {
        "recommendation": recommendation,
        "net_advantage_inr": advantage,
        "crop_profile": crop_info,
        "best_mandi": best_mandi,
        "best_storage": best_storage,
    }


@app.get("/api/bookings")
def list_bookings():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM bookings ORDER BY created_at DESC").fetchall()]
    conn.close()
    return {"items": rows, "count": len(rows)}


@app.post("/api/bookings", status_code=201)
def create_booking(payload: BookingCreate):
    conn = get_conn()
    storage = conn.execute("SELECT * FROM cold_storages WHERE id=?", (payload.storage_id,)).fetchone()
    if not storage:
        conn.close()
        raise HTTPException(status_code=404, detail="Cold storage not found")
    if storage["available_mt"] < payload.quantity_tons:
        conn.close()
        raise HTTPException(status_code=400, detail="Insufficient available capacity in selected cold storage")

    booking_id = f"RS-{uuid.uuid4().hex[:6].upper()}"
    cost = round(storage["rate_per_ton_day"] * payload.quantity_tons * payload.days)
    created_at = datetime.now(timezone.utc).isoformat()

    conn.execute(
        """
        INSERT INTO bookings (id, storage_id, storage_name, farmer_name, phone, crop, quantity_tons, days, estimated_cost_inr, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            booking_id,
            storage["id"],
            storage["name"],
            payload.farmer_name,
            payload.phone,
            payload.crop,
            payload.quantity_tons,
            payload.days,
            cost,
            "CONFIRMED",
            created_at,
        ),
    )
    conn.execute(
        "UPDATE cold_storages SET available_mt = ROUND(available_mt - ?, 2) WHERE id = ?",
        (payload.quantity_tons, storage["id"]),
    )
    conn.commit()
    row = dict(conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone())
    conn.close()
    return row


@app.delete("/api/bookings/{booking_id}")
def cancel_booking(booking_id: str):
    conn = get_conn()
    existing = conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Booking not found")
    conn.execute(
        "UPDATE cold_storages SET available_mt = available_mt + ? WHERE id = ?",
        (existing["quantity_tons"], existing["storage_id"]),
    )
    conn.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()
    return {"deleted": True, "id": booking_id}


@app.get("/api/alerts")
def list_alerts():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()]
    conn.close()
    return {"items": rows, "count": len(rows)}


@app.post("/api/alerts", status_code=201)
def create_alert(payload: AlertCreate):
    conn = get_conn()
    alert_id = f"ALT-{uuid.uuid4().hex[:6].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO alerts (id, crop, district, target_price_quintal, phone, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (alert_id, payload.crop, payload.district, payload.target_price_quintal, payload.phone, created_at),
    )
    conn.commit()
    row = dict(conn.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone())
    conn.close()
    return row


@app.delete("/api/alerts/{alert_id}")
def delete_alert(alert_id: str):
    conn = get_conn()
    cur = conn.execute("DELETE FROM alerts WHERE id=?", (alert_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"deleted": True, "id": alert_id}


# ---------------------------------------------------------------------------
# Serve Frontend PWA Static Files
# ---------------------------------------------------------------------------
if FRONTEND_DIR.exists():
    @app.get("/")
    def serve_index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/manifest.json")
    def serve_manifest():
        return FileResponse(FRONTEND_DIR / "manifest.json", media_type="application/manifest+json")

    @app.get("/sw.js")
    def serve_sw():
        return FileResponse(FRONTEND_DIR / "sw.js", media_type="application/javascript")

    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
