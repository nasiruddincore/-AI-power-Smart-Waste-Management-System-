# Smart Waste Management & Bin Level Detection System

IoT + Streamlit telemetry platform for monitoring waste bin fill levels, temperature, humidity, and gas/odor indicators, with SQLite persistence, MQTT ingestion, route/map visualization, and exportable reports.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

# 1. Seed simulated telemetry & run pipeline checks
python main.py --mode simulate --ticks 15

# 2. Launch Streamlit dashboard
streamlit run src/dashboard.py