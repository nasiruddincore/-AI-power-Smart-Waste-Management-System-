# 🗑️ AI power(Smart-Waste-Management-System)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-IoT%20Firmware-E7352C?logo=espressif&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto%20%2F%20HiveMQ-660066)
![Plotly](https://img.shields.io/badge/Plotly-Analytics-3F4F75?logo=plotly&logoColor=white)
![Folium](https://img.shields.io/badge/Folium-Geo%20Maps-77B829)
![PowerShell](https://img.shields.io/badge/Windows-PowerShell-5391FE?logo=powershell&logoColor=white)

> **AI power(Smart-Waste-Management-System):** Ultrasonic bin fill-level telemetry, MQTT ingestion, odor/anomaly auditing, geo maps, exportable reports, and a multi-color Streamlit dashboard.

## ✨ Key Features
- 📏 **Ultrasonic Fill Calibration:** Converts HC-SR04 distance readings to clamped fill percentages with configurable bin depth and offset calibration.
- 🌡️ **Environmental & Odor Telemetry:** Supports DHT11/DHT22 temperature/humidity and MQ-135 gas/odor readings alongside `smartbin/{id}/data` and `smartbin/{id}/alert` MQTT topics.
- 🛡️ **Resilient Storage:** Uses SQLite (`data/smart_waste.db`) with an automatic JSON fallback (`data/telemetry_store.json`) for environments where `_sqlite3` is restricted.
- 🗺️ **Multi-Color Command Center:** Includes a capacity gauge, multi-bin trend charts, Folium/native map layers, alert acknowledgment, and an odor/anomaly audit tab.
- 📤 **Executive Exports:** Generates CSV telemetry logs, JSON snapshots, and printable HTML reports in `outputs/` and `reports/`.

## 📁 Folder Structure
```text
Smart-Waste-Management-System/
├── .streamlit/
│   └── config.toml
├── data/
├── notebooks/
├── src/
│   ├── __init__.py
│   ├── sim_generator.py
│   ├── mqtt_bridge.py
│   ├── database.py
│   ├── processor.py
│   ├── analyzer.py
│   ├── visualizer.py
│   ├── report_generator.py
│   ├── theme.py
│   └── dashboard.py
├── firmware/
│   └── esp32_smart_bin.ino
├── outputs/
├── assets/
├── images/
├── reports/
├── docs/
├── main.py
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md

💻 PowerShell Setup & Run Commands

Use python -m pip and python -m streamlit on Windows if Application Control blocks standalone .exe wrappers:
PowerShell

Set-Location "F:\IIT DELHI-1\IIP Projects- Internet of Things-2026\Smart-Waste-Management-System"

# 1. Create & activate virtual environment (if needed)
python -m venv .venv-1
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
& ".\.venv-1\Scripts\Activate.ps1"

# 2. Install dependencies & configure .env
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }

# 3. Seed simulated readings & export initial reports
python main.py --mode simulate --ticks 15 --threshold 80

# 4. Launch Streamlit dashboard
python -m streamlit run src/dashboard.py

Optional Terminals
PowerShell

# Live MQTT-to-SQLite bridge (Terminal 1)
python main.py --mode mqtt

# Regenerate CSV, JSON, and HTML reports from stored data
python main.py --mode report

🔌 Hardware Notes

    HC-SR04 → ESP32: VCC → 5V, GND → GND, TRIG → GPIO 5, ECHO → GPIO 18 through a voltage divider (1 kΩ / 2 kΩ to step 5V down to ~3.3V).

    Optional Sensors: DHT11 data → GPIO 4, MQ-135 AO → GPIO 34.
