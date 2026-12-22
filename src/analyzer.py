from __future__ import annotations

import pandas as pd


def classify_status(level: float, threshold: float = 80.0) -> str:
    if level >= threshold:
        return "Critical"
    if level >= 50.0:
        return "Moderate"
    return "Healthy"


def build_snapshot(df: pd.DataFrame, threshold: float = 80.0) -> pd.DataFrame:
    columns = [
        "bin_id",
        "zone",
        "lat",
        "lon",
        "distance_cm",
        "level",
        "status",
        "temp_c",
        "hum_pct",
        "gas_ppm",
        "est_hours_to_full",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    ordered = df.sort_values("timestamp")
    latest = (
        ordered.groupby("bin_id", as_index=False)
        .last()
        .sort_values("level", ascending=False)
    )
    latest["status"] = latest["level"].apply(lambda x: classify_status(float(x), threshold))

    eta_hours: list[float | None] = []
    for bin_id, cur_lvl in zip(latest["bin_id"], latest["level"]):
        sub = ordered[ordered["bin_id"] == bin_id].tail(6)
        if len(sub) >= 2:
            dt_h = max(
                (sub["timestamp"].iloc[-1] - sub["timestamp"].iloc[0]).total_seconds() / 3600.0,
                0.25,
            )
            rate = (float(sub["level"].iloc[-1]) - float(sub["level"].iloc[0])) / dt_h
        else:
            rate = 1.5

        if float(cur_lvl) >= 100.0:
            eta_hours.append(0.0)
        elif rate > 0.1:
            eta_hours.append(round((100.0 - float(cur_lvl)) / rate, 1))
        else:
            eta_hours.append(None)

    latest["est_hours_to_full"] = eta_hours
    return latest.reset_index(drop=True)


def summarize_kpis(snapshot: pd.DataFrame, threshold: float = 80.0) -> dict:
    if snapshot.empty:
        return {
            "total_bins": 0,
            "critical_bins": 0,
            "avg_fill_pct": 0.0,
            "peak_gas_ppm": 0.0,
        }
    critical = snapshot[snapshot["level"] >= threshold]
    return {
        "total_bins": int(len(snapshot)),
        "critical_bins": int(len(critical)),
        "avg_fill_pct": round(float(snapshot["level"].mean()), 1),
        "peak_gas_ppm": round(float(snapshot["gas_ppm"].max()), 1),
    }


def summarize_impact(
    snapshot: pd.DataFrame,
    threshold: float = 80.0,
    gas_alert_ppm: float = 350.0,
) -> dict:
    """Compute illustrative routing/CO2 impact and odor/anomaly audit items."""
    if snapshot.empty:
        return {
            "avoided_trips": 0,
            "est_fuel_savings_inr": 0.0,
            "est_co2_saved_kg": 0.0,
            "odor_alerts": [],
            "anomalies": [],
        }

    healthy_or_mod = int((snapshot["level"] < threshold).sum())
    avoided_trips = max(1, healthy_or_mod)
    est_fuel_savings_inr = round(avoided_trips * 45.0, 1)
    est_co2_saved_kg = round(avoided_trips * 1.4, 1)

    odor_alerts = [
        f"{r.bin_id} ({r.zone}): {r.gas_ppm:.0f} ppm"
        for r in snapshot[snapshot["gas_ppm"] >= gas_alert_ppm].itertuples()
    ]
    anomalies = [
        f"{r.bin_id}: close echo ({r.distance_cm:.1f} cm) with {r.level:.1f}% fill"
        for r in snapshot[(snapshot["distance_cm"] < 3.0) & (snapshot["level"] < threshold)].itertuples()
    ]

    return {
        "avoided_trips": avoided_trips,
        "est_fuel_savings_inr": est_fuel_savings_inr,
        "est_co2_saved_kg": est_co2_saved_kg,
        "odor_alerts": odor_alerts,
        "anomalies": anomalies,
    }