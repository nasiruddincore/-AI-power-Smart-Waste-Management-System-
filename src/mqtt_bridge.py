from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import paho.mqtt.client as mqtt

from src.database import DEFAULT_DB_PATH, init_db, insert_readings
from src.processor import clean_readings

BIN_COORDS = {
    "BIN-01": ("Main Gate", 30.9010, 75.8573),
    "BIN-02": ("Cafeteria", 30.9045, 75.8530),
    "BIN-03": ("Library Block", 30.8985, 75.8615),
    "BIN-04": ("Hostel Wing", 30.9070, 75.8640),
}


def parse_mqtt_payload(raw_payload: str, db_path: Path = DEFAULT_DB_PATH) -> int:
    data = json.loads(raw_payload)
    bin_id = str(data.get("bin_id", "BIN-01"))
    default_zone, lat, lon = BIN_COORDS.get(bin_id, ("Campus Zone", 30.9010, 75.8573))
    row = pd.DataFrame(
        [
            {
                "timestamp": pd.Timestamp.now().isoformat(timespec="seconds"),
                "bin_id": bin_id,
                "zone": str(data.get("zone", default_zone)),
                "lat": lat,
                "lon": lon,
                "depth_cm": 30.0,
                "distance_cm": float(data.get("distance_cm", 30.0)),
                "level": float(data.get("level", 0.0)),
                "temp_c": data.get("temp_c", 27.0),
                "hum_pct": data.get("hum_pct", 55.0),
                "gas_ppm": data.get("gas_ppm", 180.0),
            }
        ]
    )
    cleaned = clean_readings(row)
    return insert_readings(cleaned, db_path=db_path)


def run_mqtt_bridge(
    broker: str = "broker.hivemq.com",
    port: int = 1883,
    topic_prefix: str = "smartbin",
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    init_db(db_path)
    topic = f"{topic_prefix}/+/data"

    def on_connect(client: mqtt.Client, _userdata, _flags, reason_code, _properties=None) -> None:
        if reason_code == 0:
            client.subscribe(topic)
            print(f"[MQTT] Subscribed to {topic} on {broker}:{port}")

    def on_message(_client: mqtt.Client, _userdata, msg: mqtt.MQTTMessage) -> None:
        try:
            saved = parse_mqtt_payload(msg.payload.decode("utf-8"), db_path=db_path)
            print(f"[MQTT] Saved {saved} reading from {msg.topic}")
        except Exception as exc:
            print(f"[MQTT] Payload error: {exc}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(broker, port, keepalive=60)
    client.loop_forever()