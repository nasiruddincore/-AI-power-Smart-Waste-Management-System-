from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ["timestamp", "bin_id", "zone", "distance_cm", "level"]


def distance_to_fill_pct(distance_cm: float, depth_cm: float = 30.0, offset_cm: float = 0.0) -> float:
    safe_depth = max(depth_cm, 1.0)
    calibrated_dist = max(0.0, float(distance_cm) + float(offset_cm))
    pct = ((safe_depth - calibrated_dist) / safe_depth) * 100.0
    return round(float(max(0.0, min(100.0, pct))), 1)


def clean_readings(df: pd.DataFrame, offset_cm: float = 0.0) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "timestamp", "bin_id", "zone", "lat", "lon",
                "depth_cm", "distance_cm", "level", "temp_c", "hum_pct", "gas_ppm",
            ]
        )

    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out = out.dropna(subset=["timestamp", "bin_id"])

    defaults = {
        "zone": "Unassigned",
        "lat": 30.9010,
        "lon": 75.8573,
        "depth_cm": 30.0,
        "temp_c": 27.0,
        "hum_pct": 55.0,
        "gas_ppm": 180.0,
    }
    for col, val in defaults.items():
        if col not in out.columns:
            out[col] = val
        else:
            out[col] = out[col].fillna(val)

    out["distance_cm"] = pd.to_numeric(out["distance_cm"], errors="coerce").clip(lower=0.0)
    out["level"] = [
        distance_to_fill_pct(d, depth, offset_cm=offset_cm) if pd.notna(d) else float(lvl)
        for d, depth, lvl in zip(out["distance_cm"], out["depth_cm"], pd.to_numeric(out["level"], errors="coerce").fillna(0.0))
    ]
    return out.sort_values("timestamp").reset_index(drop=True)