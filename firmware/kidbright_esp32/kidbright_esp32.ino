#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// =====================
// User Configuration
// =====================
const char* WIFI_SSID = "BOONYANURAK_2G";
const char* WIFI_PASSWORD = "Boonyanurak127";
const char* API_URL = "http://192.168.1.45:8000/ingest";

const char* DEVICE_ID = "kidbright-esp32-01";
const char* STATION_ID = "BTS-XXX";
const char* FW_VERSION = "0.1.0";

// IMPORTANT: Replace these pin values with your KidBright ESP32 schema.
const int DHT_PIN = 4;
const int SOUND_PIN = 34;

// If KY-015 on your board is DHT11, keep DHT11. If DHT22, change this constant.
#define DHT_TYPE DHT11

// Sampling every 60 seconds.
const unsigned long SAMPLE_INTERVAL_MS = 60000;

// Simple conversion from ADC to estimated dB. Calibrate after pilot data.
const float SOUND_DB_A = 0.030f;
const float SOUND_DB_B = 20.0f;

DHT dht(DHT_PIN, DHT_TYPE);
unsigned long lastSampleMs = 0;

bool isRushHour(int hour24) {
  // Rush hour windows: 07:00-08:59 and 16:00-18:59
  if ((hour24 >= 7 && hour24 < 9) || (hour24 >= 16 && hour24 < 19)) {
    return true;
  }
  return false;
}

String buildTimestamp() {
  // TODO: Replace with NTP timestamp for production.
  // Placeholder: device uptime seconds encoded in a pseudo-ISO string.
  unsigned long uptimeSec = millis() / 1000;
  String ts = "2026-01-01T00:";
  int mm = (uptimeSec / 60) % 60;
  int ss = uptimeSec % 60;
  if (mm < 10) ts += "0";
  ts += String(mm) + ":";
  if (ss < 10) ts += "0";
  ts += String(ss) + "+07:00";
  return ts;
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");
  int retry = 0;
  while (WiFi.status() != WL_CONNECTED && retry < 30) {
    delay(500);
    Serial.print(".");
    retry++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("Connected. IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("WiFi connection failed");
  }
}

float estimateDb(int rawAdc) {
  return (rawAdc * SOUND_DB_A) + SOUND_DB_B;
}

void postReading(float temperatureC, float humidityPct, int soundRaw, float soundDb, bool rushHour) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWifi();
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("Skip send: no WiFi");
      return;
    }
  }

  HTTPClient http;
  http.begin(API_URL);
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["station_id"] = STATION_ID;
  doc["timestamp"] = buildTimestamp();
  doc["temperature_c"] = temperatureC;
  doc["humidity_pct"] = humidityPct;
  doc["sound_raw"] = soundRaw;
  doc["sound_db_est"] = soundDb;
  doc["is_rush_hour"] = rushHour;
  doc["firmware_version"] = FW_VERSION;

  String payload;
  serializeJson(doc, payload);

  int code = http.POST(payload);
  String resp = http.getString();

  Serial.print("POST /ingest code=");
  Serial.println(code);
  Serial.print("Response: ");
  Serial.println(resp);

  http.end();
}

void setup() {
  Serial.begin(115200);
  delay(500);

  dht.begin();
  pinMode(SOUND_PIN, INPUT);

  connectWifi();
}

void loop() {
  unsigned long now = millis();
  if (now - lastSampleMs < SAMPLE_INTERVAL_MS) {
    delay(100);
    return;
  }
  lastSampleMs = now;

  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature();
  int soundRaw = analogRead(SOUND_PIN);

  if (isnan(humidity) || isnan(temperature)) {
    Serial.println("DHT read failed");
    return;
  }

  float soundDb = estimateDb(soundRaw);

  // Without NTP, derive hour from uptime to keep logic testable.
  int pseudoHour = (millis() / 3600000UL) % 24;
  bool rushHour = isRushHour(pseudoHour);

  Serial.print("T=");
  Serial.print(temperature);
  Serial.print("C H=");
  Serial.print(humidity);
  Serial.print("% S=");
  Serial.print(soundRaw);
  Serial.print(" (~");
  Serial.print(soundDb);
  Serial.println(" dB)");

  postReading(temperature, humidity, soundRaw, soundDb, rushHour);
}
