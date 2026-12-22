from __future__ import annotations

import json
import os
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Smart Waste Command Center", page_icon="🗑️", layout="wide")

from src.analyzer import build_snapshot, summarize_impact, summarize_kpis
from src.database import init_db, insert_readings, load_readings
from src.processor import clean_readings
from src.report_generator import export_html_report
from src.sim_generator import generate_batch, generate_next_tick
from src.theme import apply_theme
from src.visualizer import build_bin_map, build_capacity_gauge, build_trend_chart

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

try:
    from streamlit_folium import st_folium
    HAS_FOLIUM_UI = True
except Exception:
    HAS_FOLIUM_UI = False

apply_theme()

DB_PATH = Path(os.getenv("DB_PATH", "data/smart_waste.db"))
init_db(DB_PATH)

if "acked_bins" not in st.session_state:
    st.session_state.acked_bins = set()

st.markdown(
    """
    <div class="hero-banner">
      <h1>Smart Waste Command Center</h1>
      <p>Real-time ultrasonic fill telemetry, odor/anomaly auditing, geo routing &amp; exports</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.header("Controls")
threshold = st.sidebar.slider("Alert Threshold (%)", min_value=50.0, max_value=95.0, value=80.0, step=5.0)
offset_cm = st.sidebar.slider("Calibration Offset (cm)", min_value=-3.0, max_value=3.0, value=0.0, step=0.5)
tile_style = st.sidebar.selectbox("Map Tiles", ["Voyager", "Street", "Positron"], index=0)
map_renderer = st.sidebar.radio("Map Renderer", ["Native (Fast)", "Folium"], index=0)

raw_history = load_readings(db_path=DB_PATH, limit=1000)
if raw_history.empty:
    seeded = clean_readings(generate_batch(ticks_per_bin=12), offset_cm=offset_cm)
    insert_readings(seeded, db_path=DB_PATH)
    raw_history = load_readings(db_path=DB_PATH, limit=1000)

history_df = clean_readings(raw_history, offset_cm=offset_cm)
if history_df.empty:
    history_df = clean_readings(generate_batch(ticks_per_bin=12), offset_cm=offset_cm)

if st.sidebar.button("Simulate Sensor Tick", type="primary"):
    next_df = clean_readings(
        generate_next_tick(history_df, acked_bins=st.session_state.acked_bins, threshold=threshold),
        offset_cm=offset_cm,
    )
    insert_readings(next_df, db_path=DB_PATH)
    st.rerun()

uploaded_csv = st.sidebar.file_uploader("Import Telemetry CSV", type=["csv"])
if uploaded_csv is not None:
    imported = pd.read_csv(uploaded_csv)
    if {"timestamp", "bin_id", "zone", "distance_cm", "level"}.issubset(imported.columns):
        insert_readings(clean_readings(imported, offset_cm=offset_cm), db_path=DB_PATH)
        st.sidebar.success("CSV imported.")
        st.rerun()
    else:
        st.sidebar.error("CSV requires: timestamp, bin_id, zone, distance_cm, level")

snapshot = build_snapshot(history_df, threshold=threshold)
kpis = summarize_kpis(snapshot, threshold=threshold)
impact = summarize_impact(snapshot, threshold=threshold)

st.caption(f"Loaded {len(history_df)} telemetry rows from {DB_PATH} (JSON fallback active if _sqlite3 is blocked).")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Monitored Bins", kpis["total_bins"])
c2.metric("Critical Bins", kpis["critical_bins"])
c3.metric("Average Fill", f"{kpis['avg_fill_pct']}%")
c4.metric("Peak Odor Index", f"{kpis['peak_gas_ppm']} ppm")

critical_bins = snapshot[snapshot["level"] >= threshold]
if not critical_bins.empty:
    st.error("Pickup Alert: " + ", ".join(critical_bins["bin_id"].tolist()))

tab_overview, tab_map, tab_audit, tab_alerts, tab_exports = st.tabs(
    ["Overview", "Geo Map", "Odor & Anomaly Audit", "Alert Ack", "Exports"]
)

with tab_overview:
    col_g, col_s = st.columns([1, 1])
    with col_g:
        st.plotly_chart(build_capacity_gauge(kpis["avg_fill_pct"], threshold=threshold), use_container_width=True)
    with col_s:
        st.subheader("Illustrative Route & Sustainability Impact")
        s1, s2, s3 = st.columns(3)
        s1.metric("Avoided Trips", impact["avoided_trips"])
        s2.metric("Est. Fuel Saved", f"₹{impact['est_fuel_savings_inr']}")
        s3.metric("Est. CO₂ Saved", f"{impact['est_co2_saved_kg']} kg")

    st.dataframe(
        snapshot[["bin_id", "zone", "distance_cm", "level", "status", "temp_c", "hum_pct", "gas_ppm", "est_hours_to_full"]],
        use_container_width=True,
        hide_index=True,
    )
    st.plotly_chart(build_trend_chart(history_df, threshold=threshold), use_container_width=True)

with tab_map:
    if map_renderer == "Folium" and HAS_FOLIUM_UI:
        st_folium(build_bin_map(snapshot, threshold=threshold, tile_style=tile_style), width=960, height=440, returned_objects=[])
    else:
        st.map(snapshot[["lat", "lon"]].rename(columns={"lat": "latitude", "lon": "longitude"}))
        st.dataframe(snapshot[["bin_id", "zone", "lat", "lon", "level", "status"]], use_container_width=True, hide_index=True)

with tab_audit:
    if impact["odor_alerts"]:
        for item in impact["odor_alerts"]:
            st.markdown(f'<div class="audit-card crit">Odor Alert: {item}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="audit-card ok">Odor levels are within normal range.</div>', unsafe_allow_html=True)

    if impact["anomalies"]:
        for item in impact["anomalies"]:
            st.markdown(f'<div class="audit-card">Sensor Anomaly: {item}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="audit-card ok">No ultrasonic close-echo anomalies detected.</div>', unsafe_allow_html=True)

with tab_alerts:
    for row in critical_bins.itertuples():
        col_a, col_b = st.columns([4, 1])
        col_a.write(f"**{row.bin_id}** ({row.zone}) — {row.level:.1f}% full")
        if col_b.button("Acknowledge", key=f"ack_{row.bin_id}"):
            st.session_state.acked_bins.add(row.bin_id)
            st.rerun()
    if critical_bins.empty:
        st.success("No unacknowledged critical bins.")

with tab_exports:
    st.download_button(
        "Download Telemetry CSV",
        data=history_df.to_csv(index=False).encode("utf-8"),
        file_name="telemetry_logs.csv",
        mime="text/csv",
    )
    st.download_button(
        "Download Snapshot JSON",
        data=json.dumps(snapshot.to_dict(orient="records"), default=str, indent=2).encode("utf-8"),
        file_name="bin_snapshot.json",
        mime="application/json",
    )
    report_path = export_html_report(snapshot, kpis, threshold, Path("reports/waste_report.html"))
    st.download_button(
        "Download HTML Report (Print to PDF)",
        data=report_path.read_bytes(),
        file_name="waste_report.html",
        mime="text/html",
    )