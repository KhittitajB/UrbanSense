from datetime import datetime
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).resolve().parent / "urbansense.db"
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


class SensorReading(BaseModel):
    device_id: str = Field(min_length=1)
    station_id: str = Field(min_length=1)
    timestamp: str
    temperature_c: float
    humidity_pct: float
    sound_raw: int
    sound_db_est: float | None = None
    is_rush_hour: bool
    firmware_version: str = "0.1.0"


app = FastAPI(title="UrbanSense API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                station_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                temperature_c REAL NOT NULL,
                humidity_pct REAL NOT NULL,
                sound_raw INTEGER NOT NULL,
                sound_db_est REAL,
                is_rush_hour INTEGER NOT NULL,
                firmware_version TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def root() -> dict:
    return {"service": "urbansense", "status": "ok", "version": "0.1.0"}


@app.get("/dashboard")
def dashboard() -> FileResponse:
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="dashboard not found")
    return FileResponse(index_file)


@app.post("/ingest")
def ingest(reading: SensorReading) -> dict:
    if not (10 <= reading.temperature_c <= 50):
        raise HTTPException(status_code=422, detail="temperature_c out of range")
    if not (10 <= reading.humidity_pct <= 100):
        raise HTTPException(status_code=422, detail="humidity_pct out of range")
    if not (0 <= reading.sound_raw <= 4095):
        raise HTTPException(status_code=422, detail="sound_raw out of range")

    try:
        datetime.fromisoformat(reading.timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="timestamp must be ISO 8601") from exc

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO readings (
                device_id,
                station_id,
                timestamp,
                temperature_c,
                humidity_pct,
                sound_raw,
                sound_db_est,
                is_rush_hour,
                firmware_version,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                reading.device_id,
                reading.station_id,
                reading.timestamp,
                reading.temperature_c,
                reading.humidity_pct,
                reading.sound_raw,
                reading.sound_db_est,
                1 if reading.is_rush_hour else 0,
                reading.firmware_version,
                datetime.utcnow().isoformat(),
            ),
        )

    return {"status": "stored"}


@app.get("/latest")
def latest() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM readings
            ORDER BY timestamp DESC
            LIMIT 1
            """
        ).fetchone()

    if row is None:
        return {"status": "empty", "data": None}

    return {"status": "ok", "data": dict(row)}


@app.get("/readings")
def readings(limit: int = 100) -> dict:
    safe_limit = min(max(limit, 1), 1440)
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM readings
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()

    return {"status": "ok", "count": len(rows), "data": [dict(row) for row in rows]}


@app.get("/stats/summary")
def stats_summary() -> dict:
    with get_conn() as conn:
        summary = conn.execute(
            """
            SELECT
                COUNT(*) AS total_rows,
                MIN(timestamp) AS first_timestamp,
                MAX(timestamp) AS latest_timestamp,
                AVG(temperature_c) AS avg_temperature,
                AVG(humidity_pct) AS avg_humidity,
                AVG(sound_raw) AS avg_sound_raw,
                SUM(CASE WHEN is_rush_hour = 1 THEN 1 ELSE 0 END) AS rush_rows,
                SUM(CASE WHEN is_rush_hour = 0 THEN 1 ELSE 0 END) AS non_rush_rows
            FROM readings
            """
        ).fetchone()

    return {"status": "ok", "data": dict(summary)}


@app.get("/stats/daily")
def stats_daily(limit_days: int = 14) -> dict:
    safe_days = min(max(limit_days, 1), 60)
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                DATE(timestamp) AS date,
                COUNT(*) AS row_count,
                AVG(temperature_c) AS avg_temperature,
                AVG(humidity_pct) AS avg_humidity,
                AVG(sound_raw) AS avg_sound_raw
            FROM readings
            GROUP BY DATE(timestamp)
            ORDER BY date DESC
            LIMIT ?
            """,
            (safe_days,),
        ).fetchall()

    return {"status": "ok", "count": len(rows), "data": [dict(row) for row in rows]}


@app.get("/estimate/latest")
def estimate_latest() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM readings
            ORDER BY timestamp DESC
            LIMIT 1
            """
        ).fetchone()

    if row is None:
        return {"status": "empty", "crowd_level": None}

    score = 0
    if row["sound_raw"] >= 2200:
        score += 1
    if row["humidity_pct"] >= 70:
        score += 1
    if row["temperature_c"] >= 32:
        score += 1
    if row["is_rush_hour"] == 1:
        score += 1

    if score <= 1:
        level = "Low"
    elif score == 2:
        level = "Medium"
    else:
        level = "High"

    return {
        "status": "ok",
        "crowd_level": level,
        "score": score,
        "source_timestamp": row["timestamp"],
        "station_id": row["station_id"],
    }
