from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

from dotenv import load_dotenv

from src.analyzer import build_snapshot, summarize_kpis
from src.database import init_db, insert_readings, load_readings
from src.mqtt_bridge import run_mqtt_bridge
from src.processor import clean_readings
from src.report_generator import export_csv, export_html_report, export_json
from src.sim_generator import generate_batch


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Smart Waste Management CLI")
    parser.add_argument(
        "--mode",
        choices=["simulate", "mqtt", "report", "dashboard"],
        default="simulate",
        help="Execution mode: simulate data, listen to MQTT, export reports, or launch Streamlit",
    )
    parser.add_argument("--ticks", type=int, default=12, help="Simulated readings per bin")
    parser.add_argument("--threshold", type=float, default=80.0, help="Fill-level alert threshold (%)")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    db_path = Path(os.getenv("DB_PATH", "data/smart_waste.db"))
    init_db(db_path)

    if args.mode == "dashboard":
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", "src/dashboard.py"],
            check=True,
        )
        return

    if args.mode == "mqtt":
        run_mqtt_bridge(
            broker=os.getenv("MQTT_BROKER", "broker.hivemq.com"),
            port=int(os.getenv("MQTT_PORT", "1883")),
            topic_prefix=os.getenv("MQTT_TOPIC_PREFIX", "smartbin"),
            db_path=db_path,
        )
        return

    if args.mode == "simulate":
        raw_df = generate_batch(ticks_per_bin=args.ticks)
        clean_df = clean_readings(raw_df)
        inserted = insert_readings(clean_df, db_path=db_path)
        print(f"Inserted {inserted} simulated readings into {db_path}")

    history_df = clean_readings(load_readings(db_path=db_path, limit=2000))
    snapshot = build_snapshot(history_df, threshold=args.threshold)
    kpis = summarize_kpis(snapshot, threshold=args.threshold)

    csv_path = export_csv(history_df, Path("outputs/telemetry_export.csv"))
    json_path = export_json(snapshot, Path("outputs/latest_snapshot.json"))
    html_path = export_html_report(snapshot, kpis, args.threshold, Path("reports/waste_report.html"))

    print(f"KPIs: {kpis}")
    print(f"Exports: {csv_path}, {json_path}, {html_path}")


if __name__ == "__main__":
    main()