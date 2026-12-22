from __future__ import annotations

from datetime import datetime, timedelta
import numpy as np
import pandas as pd

BIN_CATALOG = [
    {"bin_id": "BIN-01", "zone": "Main Gate", "lat": 30.9010, "lon": 75.8573, "depth_cm": 30.0, "start_level": 68.0},
    {"bin_id": "BIN-02", "zone": "Cafeteria", "lat": 30.9045, "lon": 75.8530, "depth_cm": 30.0, "start_level": 56.0},
    {"bin_id": "BIN-03", "zone": "Library Block", "lat": 30.8985, "lon": 75.8615, "depth_cm": 30.0, "start_level": 24.0},
    {"bin_id": "BIN-04", "zone": "Hostel Wing", "lat": 30.9070, "lon": 75.8640, "depth_cm": 30.0, "start_level": 44.0},
]


def generate_batch(ticks_per_bin: int = 12, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    now = datetime.now()
    rows: list[dict] = []

    for bin_cfg in BIN_CATALOG:
        level = float(bin_cfg["start_level"])
        depth = float(bin_cfg["depth_cm"])
        for idx in range(ticks_per_bin):
            ts = now - timedelta(hours=(ticks_per_bin - 1 - idx))
            level = float(np.clip(level + rng.uniform(-1.5, 4.2), 2.0, 99.0))
            distance_cm = round(depth * (1.0 - level / 100.0), 2)
            rows.append(
                {
                    "timestamp": ts.isoformat(timespec="seconds"),
                    "bin_id": bin_cfg["bin_id"],
                    "zone": bin_cfg["zone"],
                    "lat": bin_cfg["lat"],
                    "lon": bin_cfg["lon"],
                    "depth_cm": depth,
                    "distance_cm": distance_cm,
                    "level": round(level, 1),
                    "temp_c": round(float(rng.uniform(23.0, 35.0)), 1),
                    "hum_pct": round(float(rng.uniform(42.0, 80.0)), 1),
                    "gas_ppm": round(float(rng.uniform(110.0, 440.0)), 1),
                }
            )

    return pd.DataFrame(rows)


def generate_next_tick(latest_df: pd.DataFrame, acked_bins: set[str] | None = None, threshold: float = 80.0) -> pd.DataFrame:
    rng = np.random.default_rng()
    acked = acked_bins or set()
    now_iso = datetime.now().isoformat(timespec="seconds")
    rows: list[dict] = []

    for bin_cfg in BIN_CATALOG:
        sub = latest_df[latest_df["bin_id"] == bin_cfg["bin_id"]].sort_values("timestamp")
        prev_level = float(sub["level"].iloc[-1]) if not sub.empty else float(bin_cfg["start_level"])
        depth = float(bin_cfg["depth_cm"])

        if bin_cfg["bin_id"] in acked and prev_level >= threshold:
            level = float(rng.uniform(4.0, 14.0))
            acked.discard(bin_cfg["bin_id"])
        else:
            level = float(np.clip(prev_level + rng.uniform(-2.0, 6.5), 0.0, 100.0))

        distance_cm = round(depth * (1.0 - level / 100.0), 2)
        rows.append(
            {
                "timestamp": now_iso,
                "bin_id": bin_cfg["bin_id"],
                "zone": bin_cfg["zone"],
                "lat": bin_cfg["lat"],
                "lon": bin_cfg["lon"],
                "depth_cm": depth,
                "distance_cm": distance_cm,
                "level": round(level, 1),
                "temp_c": round(float(rng.uniform(23.0, 36.0)), 1),
                "hum_pct": round(float(rng.uniform(45.0, 82.0)), 1),
                "gas_ppm": round(float(rng.uniform(120.0, 490.0)), 1),
            }
        )

    return pd.DataFrame(rows)