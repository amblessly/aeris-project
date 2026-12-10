/*
 * AERIS ESP32-C3 Super Mini - GPS NMEA bridge (Wi-Fi + USB power only)
 *
 * Hardware (target):
 *   ESP32: ESP32-C3 Super Mini
 *   GPS:   GY-GPS6MV2 (u-blox NEO-6M-001)
 *   VCC -> 3V3, GND -> GND
 *   GPS TX -> ESP32 GPIO20 (UART RX)
 *   GPS RX -> ESP32 GPIO21 (UART TX)
 *   Baud: 9600 (NEO-6M default)
 *
 * Power/data rules:
 *   - ESP32 is powered through the laptop USB port only.
 *   - USB provides power and optional debug serial output; it is NOT the GPS data
 *     connection to the Raspberry Pi.
 *   - GPS data is transmitted wirelessly over AERIS Wi-Fi to the RPi backend.
 *
 * Reliability design:
 *   - loop() continuously drains GPS UART and parses NMEA (priority path).
 *   - A separate FreeRTOS task handles Wi-Fi reconnect + HTTP POST so network
 *     latency/timeouts do not starve UART reads.
 *   - HTTP payloads are built from the latest GPS snapshot; stale NMEA => no fix.
 *   - Never fabricates coordinates. No GPS/no fix => null/false fields.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

// ===================== USER CONFIG =====================
// Set these to match the Raspberry Pi AERIS hotspot deployment config.
// Do not commit real secrets to public repos.
static const char* WIFI_SSID     = "AERIS-GroundStation";
static const char* WIFI_PASSWORD = "change-me-before-deployment"; // must match AERIS_HOTSPOT_PASSWORD on RPi

// Raspberry Pi AERIS backend (default AP gateway)
static const char* AERIS_SERVER_HOST = "192.168.4.1";
static const uint16_t AERIS_SERVER_PORT = 5000;
static const char* AERIS_GPS_INGEST_PATH = "/api/gps/ingest";

// Optional shared token. Leave empty unless AERIS_GPS_INGEST_TOKEN is set on the RPi.
static const char* AERIS_GPS_INGEST_TOKEN = "";

// Device identity shown in backend status.
static const char* DEVICE_ID = "aeris-esp32c3-gps";
// =======================================================

static const int GPS_RX_PIN = 20;   // ESP32 receives from GPS TX
static const int GPS_TX_PIN = 21;   // ESP32 transmits to GPS RX
static const uint32_t GPS_BAUD = 9600;
static const uint32_t USB_BAUD = 115200;

static const unsigned long STATUS_SERIAL_MS = 5000;
static const unsigned long WIFI_RETRY_MS = 5000;
static const unsigned long HTTP_POST_MS = 3000;   // heartbeat + GPS report interval
static const unsigned long HTTP_TIMEOUT_MS = 1500; // short timeout; runs in network task

HardwareSerial GPSSerial(1);

struct GpsFix {
  bool hasFix = false;
  bool rmcValid = false;
  int fixQuality = 0;      // 0=invalid,1=GPS,2=DGPS
  int fixMode = 0;         // 1=none,2=2D,3=3D
  int satellites = 0;
  double lat = 0.0;
  double lng = 0.0;
  double altitudeM = 0.0;
  double hdop = 0.0;
  bool hasPosition = false;
  bool hasAltitude = false;
  bool hasHdop = false;
  char utcTime[16] = "";   // hhmmss.ss
  char utcDate[8] = "";    // ddmmyy
  unsigned long lastNmeaMs = 0;
  unsigned long lastFixMs = 0;
};

struct GpsSnapshot {
  bool hasFix = false;
  bool rmcValid = false;
  int fixQuality = 0;
  int fixMode = 0;
  int satellites = 0;
  double lat = 0.0;
  double lng = 0.0;
  double altitudeM = 0.0;
  double hdop = 0.0;
  bool hasPosition = false;
  bool hasAltitude = false;
  bool hasHdop = false;
  char utcTime[16] = "";
  char utcDate[8] = "";
  unsigned long lastNmeaMs = 0;
  unsigned long nmeaCount = 0;
  unsigned long badChecksum = 0;
  unsigned long postOk = 0;
  unsigned long postFail = 0;
};

static GpsFix g;
static char lineBuf[256];
static size_t lineLen = 0;
static unsigned long lastStatusMs = 0;
static unsigned long lastPostMs = 0;
static unsigned long lastWifiAttemptMs = 0;
static unsigned long nmeaCount = 0;
static unsigned long badChecksum = 0;
static unsigned long postOk = 0;
static unsigned long postFail = 0;
static SemaphoreHandle_t gMux = nullptr;

static bool checksumOk(const char *s) {
  if (*s != '$') return false;
  const char *star = strchr(s, '*');
  if (!star) return false;
  uint8_t sum = 0;
  for (const char *p = s + 1; p < star; ++p) sum ^= (uint8_t)*p;
  char hex[3] = {star[1], star[2], 0};
  char *endp = nullptr;
  long want = strtol(hex, &endp, 16);
  if (endp == hex || *endp != '\0') return false;
  return sum == (uint8_t)want;
}

static int splitComma(char *s, char *fields[], int maxFields) {
  int n = 0;
  fields[n++] = s;
  for (char *p = s; *p && n < maxFields; ++p) {
    if (*p == ',' || *p == '*') {
      *p = '\0';
      fields[n++] = p + 1;
    }
  }
  return n;
}

static bool parseLatLon(const char *val, const char *hemi, double &out) {
  if (!val || !*val || !hemi || !*hemi) return false;
  double raw = atof(val);
  if (raw == 0.0 && val[0] != '0') return false;
  int deg = (int)(raw / 100.0);
  double minutes = raw - (deg * 100.0);
  out = deg + (minutes / 60.0);
  if (hemi[0] == 'S' || hemi[0] == 'W') out = -out;
  if (hemi[0] == 'N' || hemi[0] == 'S') return out >= -90.0 && out <= 90.0;
  if (hemi[0] == 'E' || hemi[0] == 'W') return out >= -180.0 && out <= 180.0;
  return false;
}

static void handleSentence(char *s) {
  if (!checksumOk(s)) {
    if (gMux) xSemaphoreTake(gMux, pdMS_TO_TICKS(10));
    badChecksum++;
    if (gMux) xSemaphoreGive(gMux);
    return;
  }

  // Parse outside lock (local buffers only), then commit state under lock.
  char copy[256];
  strncpy(copy, s, sizeof(copy) - 1);
  copy[sizeof(copy) - 1] = '\0';
  char *fields[24] = {0};
  int n = splitComma(copy, fields, 24);
  if (n < 1) return;
  const char *type = fields[0];
  const char *code = (strlen(type) >= 6) ? type + 3 : type;

  if (gMux) xSemaphoreTake(gMux, pdMS_TO_TICKS(10));
  nmeaCount++;
  g.lastNmeaMs = millis();

  if (strcmp(code, "GGA") == 0 && n > 10) {
    if (fields[1] && *fields[1]) strncpy(g.utcTime, fields[1], sizeof(g.utcTime)-1);
    g.fixQuality = atoi(fields[6]);
    g.satellites = atoi(fields[7]);
    g.hdop = atof(fields[8]);
    g.hasHdop = (fields[8] && *fields[8]);
    double lat=0,lng=0;
    bool hasPos = parseLatLon(fields[2], fields[3], lat) && parseLatLon(fields[4], fields[5], lng);
    if (hasPos && g.fixQuality > 0 && !(lat == 0.0 && lng == 0.0)) {
      g.lat = lat; g.lng = lng; g.hasPosition = true;
    } else if (g.fixQuality == 0) {
      g.hasPosition = false;
    }
    if (fields[9] && *fields[9]) { g.altitudeM = atof(fields[9]); g.hasAltitude = true; }
    if (g.fixQuality > 0 && g.hasPosition) g.lastFixMs = millis();
  } else if (strcmp(code, "RMC") == 0 && n > 9) {
    if (fields[1] && *fields[1]) strncpy(g.utcTime, fields[1], sizeof(g.utcTime)-1);
    g.rmcValid = (fields[2] && fields[2][0] == 'A');
    if (fields[9] && *fields[9]) strncpy(g.utcDate, fields[9], sizeof(g.utcDate)-1);
    double lat=0,lng=0;
    bool hasPos = parseLatLon(fields[3], fields[4], lat) && parseLatLon(fields[5], fields[6], lng);
    if (hasPos && g.rmcValid && !(lat == 0.0 && lng == 0.0)) {
      g.lat = lat; g.lng = lng; g.hasPosition = true; g.lastFixMs = millis();
    } else if (!g.rmcValid) {
      if (g.fixQuality == 0) g.hasPosition = false;
    }
  } else if (strcmp(code, "GSA") == 0 && n > 3) {
    g.fixMode = atoi(fields[2]); // 1 none, 2 2D, 3 3D
    if (n > 16 && fields[16] && *fields[16]) { g.hdop = atof(fields[16]); g.hasHdop = true; }
  }

  g.hasFix = g.hasPosition && g.fixQuality > 0 && g.fixMode >= 2;
  if (!g.rmcValid && g.hasPosition && g.fixQuality > 0) g.hasFix = true;
  if (gMux) xSemaphoreGive(gMux);
}

static GpsSnapshot snapshotGps() {
  GpsSnapshot s;
  if (gMux) xSemaphoreTake(gMux, pdMS_TO_TICKS(10));
  s.hasFix = g.hasFix;
  s.rmcValid = g.rmcValid;
  s.fixQuality = g.fixQuality;
  s.fixMode = g.fixMode;
  s.satellites = g.satellites;
  s.lat = g.lat;
  s.lng = g.lng;
  s.altitudeM = g.altitudeM;
  s.hdop = g.hdop;
  s.hasPosition = g.hasPosition;
  s.hasAltitude = g.hasAltitude;
  s.hasHdop = g.hasHdop;
  strncpy(s.utcTime, g.utcTime, sizeof(s.utcTime)-1); s.utcTime[sizeof(s.utcTime)-1] = '\0';
  strncpy(s.utcDate, g.utcDate, sizeof(s.utcDate)-1); s.utcDate[sizeof(s.utcDate)-1] = '\0';
  s.lastNmeaMs = g.lastNmeaMs;
  s.nmeaCount = nmeaCount;
  s.badChecksum = badChecksum;
  s.postOk = postOk;
  s.postFail = postFail;
  if (gMux) xSemaphoreGive(gMux);
  return s;
}

static void markPostResult(bool ok) {
  if (gMux) xSemaphoreTake(gMux, pdMS_TO_TICKS(10));
  if (ok) postOk++; else postFail++;
  if (gMux) xSemaphoreGive(gMux);
}

static void ensureWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  unsigned long now = millis();
  if (now - lastWifiAttemptMs < WIFI_RETRY_MS) return;
  lastWifiAttemptMs = now;

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.persistent(false);
  Serial.print("{\"type\":\"aeris_wifi\",\"ok\":false,\"state\":\"connecting\",\"ssid\":\"");
  Serial.print(WIFI_SSID);
  Serial.println("\"}");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

static String jsonStatusPayloadFromSnapshot(const GpsSnapshot &snap) {
  unsigned long now = millis();
  unsigned long age = (snap.lastNmeaMs == 0) ? 999999 : (now - snap.lastNmeaMs);
  bool nmeaFresh = snap.lastNmeaMs != 0 && age < 10000;
  bool gpsModuleConnected = nmeaFresh; // inferred from real NMEA stream; no fake data
  // Never report a stale/expired fix as valid. If NMEA stops, fix must expire.
  bool fixValid = snap.hasFix && nmeaFresh && snap.hasPosition && snap.fixQuality > 0 && snap.fixMode >= 2;
  if (!snap.rmcValid && snap.hasPosition && snap.fixQuality > 0 && nmeaFresh) fixValid = true;

  String s = "{";
  s += "\"device_id\":\""; s += DEVICE_ID; s += "\"";
  s += ",\"transport\":\"wifi-http\"";
  s += ",\"uptime_ms\":"; s += String((unsigned long)now);
  s += ",\"esp32_wifi\":{";
  s += "\"connected\":"; s += (WiFi.status() == WL_CONNECTED ? "true" : "false");
  s += ",\"ssid\":\""; s += WIFI_SSID; s += "\"";
  s += ",\"rssi\":"; s += (WiFi.status() == WL_CONNECTED ? String(WiFi.RSSI()) : "null");
  s += ",\"ip\":\""; s += (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : ""); s += "\"";
  s += "}";
  s += ",\"gps_module\":{";
  s += "\"connected\":"; s += (gpsModuleConnected ? "true" : "false");
  s += ",\"status\":\""; s += (gpsModuleConnected ? "nmea_active" : "no_nmea"); s += "\"";
  s += "}";
  s += ",\"has_fix\":"; s += (fixValid ? "true" : "false");
  s += ",\"fix_quality\":"; s += String(snap.fixQuality);
  s += ",\"fix_mode\":"; s += String(snap.fixMode);
  s += ",\"satellites\":"; s += String(snap.satellites);
  s += ",\"hdop\":"; if (snap.hasHdop) s += String(snap.hdop, 2); else s += "null";
  s += ",\"lat\":"; if (fixValid) s += String(snap.lat, 7); else s += "null";
  s += ",\"lng\":"; if (fixValid) s += String(snap.lng, 7); else s += "null";
  s += ",\"altitude_m\":"; if (fixValid && snap.hasAltitude) s += String(snap.altitudeM, 1); else s += "null";
  s += ",\"utc_time\":\""; s += snap.utcTime; s += "\"";
  s += ",\"utc_date\":\""; s += snap.utcDate; s += "\"";
  s += ",\"nmea_age_ms\":"; s += String(age);
  s += ",\"nmea_fresh\":"; s += (nmeaFresh ? "true" : "false");
  s += ",\"nmea_sentences\":"; s += String((unsigned long)snap.nmeaCount);
  s += ",\"checksum_failures\":"; s += String((unsigned long)snap.badChecksum);
  s += "}";
  return s;
}

static void postStatusToServer() {
  if (WiFi.status() != WL_CONNECTED) return;
  unsigned long now = millis();
  if (now - lastPostMs < HTTP_POST_MS) return;
  lastPostMs = now;

  // Snapshot latest GPS state before blocking HTTP. UART parsing continues in loop().
  GpsSnapshot snap = snapshotGps();
  String url = String("http://") + AERIS_SERVER_HOST + ":" + String(AERIS_SERVER_PORT) + AERIS_GPS_INGEST_PATH;
  String payload = jsonStatusPayloadFromSnapshot(snap);

  HTTPClient http;
  http.setTimeout(HTTP_TIMEOUT_MS);
  if (!http.begin(url)) {
    markPostResult(false);
    Serial.println("{\"type\":\"aeris_http\",\"ok\":false,\"error\":\"http_begin_failed\"}");
    return;
  }
  http.addHeader("Content-Type", "application/json");
  if (AERIS_GPS_INGEST_TOKEN && strlen(AERIS_GPS_INGEST_TOKEN) > 0) {
    http.addHeader("X-AERIS-GPS-TOKEN", AERIS_GPS_INGEST_TOKEN);
  }
  int code = http.POST(payload);
  if (code > 0) {
    markPostResult(true);
    (void)http.getString();
    Serial.print("{\"type\":\"aeris_http\",\"ok\":true,\"code\":");
    Serial.print(code);
    Serial.println("}");
  } else {
    markPostResult(false);
    Serial.print("{\"type\":\"aeris_http\",\"ok\":false,\"error\":\"post_failed\",\"code\":");
    Serial.print(code);
    Serial.println("}");
  }
  http.end();
}

static void emitStatusSerial() {
  GpsSnapshot snap = snapshotGps();
  unsigned long now = millis();
  unsigned long age = (snap.lastNmeaMs == 0) ? 999999 : (now - snap.lastNmeaMs);
  bool fresh = snap.lastNmeaMs != 0 && age < 10000;
  bool fixValid = snap.hasFix && fresh && snap.hasPosition && snap.fixQuality > 0 && snap.fixMode >= 2;
  if (!snap.rmcValid && snap.hasPosition && snap.fixQuality > 0 && fresh) fixValid = true;
  Serial.print("{\"type\":\"aeris_gps\",\"ok\":true,");
  Serial.print("\"esp32_wifi_connected\":"); Serial.print(WiFi.status() == WL_CONNECTED ? "true" : "false");
  Serial.print(",\"esp32_ip\":\""); Serial.print(WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : ""); Serial.print("\"");
  Serial.print(",\"fix\":"); Serial.print(fixValid ? "true" : "false");
  Serial.print(",\"fix_quality\":"); Serial.print(snap.fixQuality);
  Serial.print(",\"fix_mode\":"); Serial.print(snap.fixMode);
  Serial.print(",\"satellites\":"); Serial.print(snap.satellites);
  Serial.print(",\"hdop\":"); if (snap.hasHdop) Serial.print(snap.hdop, 2); else Serial.print("null");
  Serial.print(",\"lat\":"); if (fixValid) Serial.print(snap.lat, 7); else Serial.print("null");
  Serial.print(",\"lng\":"); if (fixValid) Serial.print(snap.lng, 7); else Serial.print("null");
  Serial.print(",\"altitude_m\":"); if (fixValid && snap.hasAltitude) Serial.print(snap.altitudeM, 1); else Serial.print("null");
  Serial.print(",\"utc_time\":\""); Serial.print(snap.utcTime); Serial.print("\"");
  Serial.print(",\"utc_date\":\""); Serial.print(snap.utcDate); Serial.print("\"");
  Serial.print(",\"nmea_age_ms\":"); Serial.print(age);
  Serial.print(",\"nmea_fresh\":"); Serial.print(fresh ? "true" : "false");
  Serial.print(",\"nmea_sentences\":"); Serial.print((unsigned long)snap.nmeaCount);
  Serial.print(",\"checksum_failures\":"); Serial.print((unsigned long)snap.badChecksum);
  Serial.print(",\"post_ok\":"); Serial.print((unsigned long)snap.postOk);
  Serial.print(",\"post_fail\":"); Serial.print((unsigned long)snap.postFail);
  Serial.println("}");
}

static void drainGpsUart() {
  while (GPSSerial.available()) {
    char c = (char)GPSSerial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (lineLen > 0) {
        lineBuf[lineLen] = '\0';
        if (lineBuf[0] == '$') {
          // Debug-only: forward raw NMEA to USB serial (laptop). NOT used as RPi data path.
          Serial.println(lineBuf);
          handleSentence(lineBuf);
        }
        lineLen = 0;
      }
    } else if (lineLen < sizeof(lineBuf) - 1) {
      lineBuf[lineLen++] = c;
    } else {
      // Overflow: drop current partial line. Buffer is fixed-size to prevent growth.
      lineLen = 0;
    }
  }
}

static void networkTask(void * /*param*/) {
  for (;;) {
    ensureWifi();
    postStatusToServer(); // blocking HTTP is isolated from UART-reading loop
    vTaskDelay(pdMS_TO_TICKS(100));
  }
}

void setup() {
  Serial.begin(USB_BAUD);
  delay(300);

  gMux = xSemaphoreCreateMutex();

  // GPS UART
  GPSSerial.begin(GPS_BAUD, SERIAL_8N1, GPS_RX_PIN, GPS_TX_PIN);

  // Wi-Fi (auto-reconnect enabled; we also retry explicitly)
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.persistent(false);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWifiAttemptMs = millis();

  Serial.println("{\"type\":\"aeris_gps_boot\",\"ok\":true,\"msg\":\"AERIS ESP32-C3 GPS Wi-Fi bridge ready\",\"gps_rx\":20,\"gps_tx\":21,\"gps_baud\":9600,\"wifi_ssid\":\"AERIS-GroundStation\",\"transport\":\"wifi-http\"}");

  // Network/HTTP task keeps blocking I/O off the UART read loop.
  xTaskCreate(networkTask, "aeris_net", 8192, nullptr, 1, nullptr);
}

void loop() {
  drainGpsUart();

  unsigned long now = millis();
  if (now - lastStatusMs >= STATUS_SERIAL_MS) {
    lastStatusMs = now;
    emitStatusSerial();
  }

  // Yield to scheduler; UART drain remains the main loop work.
  delay(5);
}
