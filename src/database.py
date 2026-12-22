from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

DEFAULT_DB_PATH = Path("data/smart_waste.db")
DEFAULT_JSON_PATH = Path("data/telemetry_store.json")

COLUMNS = [
    "timestamp", "bin_id", "zone", "lat", "lon",
    "depth_cm", "distance_cm", "level", "temp_c", "hum_pct", "gas_ppm",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS telemetry_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    bin_id TEXT NOT NULL,
    zone TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    depth_cm REAL NOT NULL,
    distance_cm REAL NOT NULL,
    level REAL NOT NULL,
    temp_c REAL,
    hum_pct REAL,
    gas_ppm REAL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_bin_ts ON telemetry_readings (bin_id, timestamp);
"""


def _load_sqlite_module():
    try:
        import sqlite3  # type: ignore
        return sqlite3
    except ImportError:
        return None


def _json_fallback_path(db_path: Path) -> Path:
    if db_path == DEFAULT_DB_PATH:
        return DEFAULT_JSON_PATH
    return db_path.with_suffix(".json")


def _to_sqlite_value(val, pd_mod):
    if pd_mod.isna(val):
        return None
    if hasattr(val, "isoformat"):
        return val.isoformat(timespec="seconds") if "timespec" in val.isoformat.__code__.co_varnames else val.isoformat()
    if hasattr(val, "item"):
        return val.item()
    return val


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    sqlite3 = _load_sqlite_module()
    if sqlite3 is not None:
        try:
            with sqlite3.connect(db_path) as conn:
                conn.executescript(SCHEMA_SQL)
                conn.commit()
            return
        except Exception:
            pass

    json_path = _json_fallback_path(db_path)
    if not json_path.exists():
        json_path.write_text("[]", encoding="utf-8")


def insert_readings(df: pd.DataFrame, db_path: Path = DEFAULT_DB_PATH) -> int:
    if df.empty:
        return 0
    init_db(db_path)

    prepared = df[COLUMNS].copy()
    prepared["timestamp"] = pd.to_datetime(prepared["timestamp"], errors="coerce")
    prepared = prepared.dropna(subset=["timestamp"])
    if prepared.empty:
        return 0

    sqlite3 = _load_sqlite_module()
    if sqlite3 is not None:
        try:
            rows = [
                tuple(_to_sqlite_value(v, pd) for v in r)
                for r in prepared.itertuples(index=False, name=None)
            ]
            with sqlite3.connect(db_path) as conn:
                conn.executemany(
                    """
                    INSERT INTO telemetry_readings
                    (timestamp, bin_id, zone, lat, lon, depth_cm, distance_cm, level, temp_c, hum_pct, gas_ppm)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                conn.commit()
            return len(rows)
        except Exception:
            pass

    json_path = _json_fallback_path(db_path)
    existing = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []
    prepared_records = prepared.copy()
    prepared_records["timestamp"] = prepared_records["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S")
    new_records = prepared_records.where(pd.notna(prepared_records), None).to_dict(orient="records")
    existing.extend(new_records)
    json_path.write_text(json.dumps(existing[-5000:]), encoding="utf-8")
    return len(new_records)


def load_readings(db_path: Path = DEFAULT_DB_PATH, limit: int = 1000) -> pd.DataFrame:
    init_db(db_path)
    sqlite3 = _load_sqlite_module()
    if sqlite3 is not None:
        try:
            with sqlite3.connect(db_path) as conn:
                return pd.read_sql_query(
                    """
                    SELECT timestamp, bin_id, zone, lat, lon, depth_cm, distance_cm, level, temp_c, hum_pct, gas_ppm
                    FROM telemetry_readings
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    conn,
                    params=(int(limit),),
                )
        except Exception:
            pass

    json_path = _json_fallback_path(db_path)
    if not json_path.exists():
        return pd.DataFrame(columns=COLUMNS)
    records = json.loads(json_path.read_text(encoding="utf-8"))
    if not records:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(records).tail(int(limit)).iloc[::-1].reset_index(drop=True)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    return df[COLUMNS]