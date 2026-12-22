#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <math.h>

#define TRIG_PIN 5
#define ECHO_PIN 18
#define DHT_PIN 4
#define MQ135_PIN 34
#define DHT_TYPE DHT11

#define BIN_DEPTH_CM 30.0f
#define ALERT_THRESHOLD_PCT 80.0f
#define PUBLISH_INTERVAL_MS 5000UL
#define ECHO_TIMEOUT_US 30000UL

const char* WIFI_SSID = "Your_SSID";
const char* WIFI_PASS = "Your_Password";
const char* MQTT_HOST = "broker.hivemq.com";
const uint16_t MQTT_PORT = 1883;
const char* BIN_ID = "BIN-01";
const char* ZONE_NAME = "Main Gate";

DHT dht(DHT_PIN, DHT_TYPE);
WiFiClient espClient;
PubSubClient mqttClient(espClient);

unsigned long lastPublishMs = 0;
unsigned long lastReconnectMs = 0;
bool alertSentForCycle = false;

float readDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  unsigned long duration = pulseIn(ECHO_PIN, HIGH, ECHO_TIMEOUT_US);
  if (duration == 0) {
    return BIN_DEPTH_CM;
  }
  float distance = (duration * 0.0343f) / 2.0f;
  if (distance < 2.0f) return 2.0f;
  if (distance > BIN_DEPTH_CM) return BIN_DEPTH_CM;
  return distance;
}

void ensureConnections() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 10000UL) {
      delay(250);
    }
  }

  if (WiFi.status() == WL_CONNECTED && !mqttClient.connected()) {
    unsigned long now = millis();
    if (now - lastReconnectMs >= 3000UL) {
      lastReconnectMs = now;
      String clientId = "SmartBin_" + String(BIN_ID) + "_" + String((uint32_t)ESP.getEfuseMac(), HEX);
      String statusTopic = "smartbin/" + String(BIN_ID) + "/status";
      mqttClient.connect(clientId.c_str(), statusTopic.c_str(), 1, true, "offline");
      if (mqttClient.connected()) {
        mqttClient.publish(statusTopic.c_str(), "online", true);
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  analogReadResolution(12);
  dht.begin();

  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  mqttClient.setBufferSize(512);
}

void loop() {
  ensureConnections();
  mqttClient.loop();

  unsigned long now = millis();
  if (now - lastPublishMs < PUBLISH_INTERVAL_MS) {
    return;
  }
  lastPublishMs = now;

  float distanceCm = readDistanceCm();
  float fillPct = ((BIN_DEPTH_CM - distanceCm) / BIN_DEPTH_CM) * 100.0f;
  fillPct = constrain(fillPct, 0.0f, 100.0f);

  float tempC = dht.readTemperature();
  float humPct = dht.readHumidity();
  int gasRaw = analogRead(MQ135_PIN);
  float gasPpm = (gasRaw / 4095.0f) * 500.0f;

  char payload[300];
  if (isnan(tempC) || isnan(humPct)) {
    snprintf(payload, sizeof(payload),
             "{\"bin_id\":\"%s\",\"zone\":\"%s\",\"distance_cm\":%.1f,\"level\":%.1f,\"temp_c\":null,\"hum_pct\":null,\"gas_ppm\":%.0f}",
             BIN_ID, ZONE_NAME, distanceCm, fillPct, gasPpm);
  } else {
    snprintf(payload, sizeof(payload),
             "{\"bin_id\":\"%s\",\"zone\":\"%s\",\"distance_cm\":%.1f,\"level\":%.1f,\"temp_c\":%.1f,\"hum_pct\":%.1f,\"gas_ppm\":%.0f}",
             BIN_ID, ZONE_NAME, distanceCm, fillPct, tempC, humPct, gasPpm);
  }

  String dataTopic = "smartbin/" + String(BIN_ID) + "/data";
  String alertTopic = "smartbin/" + String(BIN_ID) + "/alert";

  if (mqttClient.connected()) {
    mqttClient.publish(dataTopic.c_str(), payload, false);
    if (fillPct >= ALERT_THRESHOLD_PCT && !alertSentForCycle) {
      mqttClient.publish(alertTopic.c_str(), "Bin Full! Schedule pickup.", true);
      alertSentForCycle = true;
    } else if (fillPct < (ALERT_THRESHOLD_PCT - 10.0f)) {
      alertSentForCycle = false;
    }
  }
  Serial.println(payload);
}