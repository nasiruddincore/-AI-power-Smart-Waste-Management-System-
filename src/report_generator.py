from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import pandas as pd


def export_csv(df: pd.DataFrame, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return out_path


def export_json(snapshot: pd.DataFrame, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records = snapshot.to_dict(orient="records")
    out_path.write_text(json.dumps(records, default=str, indent=2), encoding="utf-8")
    return out_path


def export_html_report(snapshot: pd.DataFrame, kpis: dict, threshold: float, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for row in snapshot.itertuples():
        eta = "Now" if row.est_hours_to_full == 0 else (f"{row.est_hours_to_full} h" if pd.notna(row.est_hours_to_full) else "Stable")
        rows.append(
            f"<tr><td>{row.bin_id}</td><td>{row.zone}</td><td>{row.level:.1f}%</td>"
            f"<td>{row.status}</td><td>{row.temp_c:.1f} °C</td><td>{row.gas_ppm:.0f} ppm</td><td>{eta}</td></tr>"
        )

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Smart Waste Executive Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 28px; color: #1f2937; }}
    .kpis {{ display: flex; gap: 16px; margin: 16px 0 24px; }}
    .card {{ border: 1px solid #d1d5db; border-radius: 8px; padding: 12px 16px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d1d5db; padding: 8px 10px; text-align: left; }}
    th {{ background: #f3f4f6; }}
  </style>
</head>
<body>
  <h1>Smart Waste Management Report</h1>
  <p>Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | Alert Threshold: {threshold:.0f}%</p>
  <div class="kpis">
    <div class="card"><strong>Bins:</strong> {kpis["total_bins"]}</div>
    <div class="card"><strong>Critical:</strong> {kpis["critical_bins"]}</div>
    <div class="card"><strong>Avg Fill:</strong> {kpis["avg_fill_pct"]}%</div>
    <div class="card"><strong>Peak Gas:</strong> {kpis["peak_gas_ppm"]} ppm</div>
  </div>
  <table>
    <thead><tr><th>Bin</th><th>Zone</th><th>Fill</th><th>Status</th><th>Temp</th><th>Gas</th><th>Est. Full</th></tr></thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
</body>
</html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path