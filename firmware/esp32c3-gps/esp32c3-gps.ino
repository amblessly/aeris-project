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
 * Behavior:
 *   - Connects to the configured AERIS Wi-Fi network (RPi-hosted AP) automatically.
 *   - Reconnects automatically when Wi-Fi disconnects.
 *   - Reads real NMEA from NEO-6M over UART.
 *   - Sends periodic JSON status/heartbeat to RPi over HTTP.
 *   - Sends real GPS coordinates only when a valid fix is available.
 *   - Never fabricates coordinates. No GPS/no fix => null/false fields.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>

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
static const unsigned long HTTP_TIMEOUT_MS = 1500; // keep short to avoid starving UART reads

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
  if (!checksumOk(s)) { badChecksum++; return; }
  nmeaCount++;
  g.lastNmeaMs = millis();

  char copy[256];
  strncpy(copy, s, sizeof(copy) - 1);
  copy[sizeof(copy) - 1] = '\0';
  char *fields[24] = {0};
  int n = splitComma(copy, fields, 24);
  if (n < 1) return;
  const char *type = fields[0];
  const char *code = (strlen(type) >= 6) ? type + 3 : type;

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

static String jsonStatusPayload() {
  unsigned long now = millis();
  unsigned long age = (g.lastNmeaMs == 0) ? 999999 : (now - g.lastNmeaMs);
  bool nmeaFresh = g.lastNmeaMs != 0 && age < 10000;
  bool gpsModuleConnected = nmeaFresh; // inferred from real NMEA stream; no fake data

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
  s += ",\"has_fix\":"; s += (g.hasFix ? "true" : "false");
  s += ",\"fix_quality\":"; s += String(g.fixQuality);
  s += ",\"fix_mode\":"; s += String(g.fixMode);
  s += ",\"satellites\":"; s += String(g.satellites);
  s += ",\"hdop\":"; if (g.hasHdop) s += String(g.hdop, 2); else s += "null";
  s += ",\"lat\":"; if (g.hasPosition && g.hasFix) s += String(g.lat, 7); else s += "null";
  s += ",\"lng\":"; if (g.hasPosition && g.hasFix) s += String(g.lng, 7); else s += "null";
  s += ",\"altitude_m\":"; if (g.hasAltitude && g.hasFix) s += String(g.altitudeM, 1); else s += "null";
  s += ",\"utc_time\":\""; s += g.utcTime; s += "\"";
  s += ",\"utc_date\":\""; s += g.utcDate; s += "\"";
  s += ",\"nmea_age_ms\":"; s += String(age);
  s += ",\"nmea_fresh\":"; s += (nmeaFresh ? "true" : "false");
  s += ",\"nmea_sentences\":"; s += String((unsigned long)nmeaCount);
  s += ",\"checksum_failures\":"; s += String((unsigned long)badChecksum);
  s += "}";
  return s;
}

static void postStatusToServer() {
  if (WiFi.status() != WL_CONNECTED) return;
  unsigned long now = millis();
  if (now - lastPostMs < HTTP_POST_MS) return;
  lastPostMs = now;

  String url = String("http://") + AERIS_SERVER_HOST + ":" + String(AERIS_SERVER_PORT) + AERIS_GPS_INGEST_PATH;
  String payload = jsonStatusPayload();

  HTTPClient http;
  http.setTimeout(HTTP_TIMEOUT_MS);
  if (!http.begin(url)) {
    postFail++;
    Serial.println("{\"type\":\"aeris_http\",\"ok\":false,\"error\":\"http_begin_failed\"}");
    return;
  }
  http.addHeader("Content-Type", "application/json");
  if (AERIS_GPS_INGEST_TOKEN && strlen(AERIS_GPS_INGEST_TOKEN) > 0) {
    http.addHeader("X-AERIS-GPS-TOKEN", AERIS_GPS_INGEST_TOKEN);
  }
  int code = http.POST(payload);
  if (code > 0) {
    postOk++;
    String resp = http.getString();
    Serial.print("{\"type\":\"aeris_http\",\"ok\":true,\"code\":");
    Serial.print(code);
    Serial.print(",\"post_ok\":");
    Serial.print((unsigned long)postOk);
    Serial.print(",\"post_fail\":");
    Serial.print((unsigned long)postFail);
    Serial.println("}");
    (void)resp;
  } else {
    postFail++;
    Serial.print("{\"type\":\"aeris_http\",\"ok\":false,\"error\":\"post_failed\",\"code\":");
    Serial.print(code);
    Serial.print(",\"post_ok\":");
    Serial.print((unsigned long)postOk);
    Serial.print(",\"post_fail\":");
    Serial.print((unsigned long)postFail);
    Serial.println("}");
  }
  http.end();
}

static void emitStatusSerial() {
  unsigned long now = millis();
  unsigned long age = (g.lastNmeaMs == 0) ? 999999 : (now - g.lastNmeaMs);
  bool fresh = g.lastNmeaMs != 0 && age < 10000;
  Serial.print("{\"type\":\"aeris_gps\",\"ok\":true,");
  Serial.print("\"esp32_wifi_connected\":"); Serial.print(WiFi.status() == WL_CONNECTED ? "true" : "false");
  Serial.print(",\"esp32_ip\":\""); Serial.print(WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : ""); Serial.print("\"");
  Serial.print(",\"fix\":"); Serial.print(g.hasFix ? "true" : "false");
  Serial.print(",\"fix_quality\":"); Serial.print(g.fixQuality);
  Serial.print(",\"fix_mode\":"); Serial.print(g.fixMode);
  Serial.print(",\"satellites\":"); Serial.print(g.satellites);
  Serial.print(",\"hdop\":"); if (g.hasHdop) Serial.print(g.hdop, 2); else Serial.print("null");
  Serial.print(",\"lat\":"); if (g.hasPosition && g.hasFix) Serial.print(g.lat, 7); else Serial.print("null");
  Serial.print(",\"lng\":"); if (g.hasPosition && g.hasFix) Serial.print(g.lng, 7); else Serial.print("null");
  Serial.print(",\"altitude_m\":"); if (g.hasAltitude && g.hasFix) Serial.print(g.altitudeM, 1); else Serial.print("null");
  Serial.print(",\"utc_time\":\""); Serial.print(g.utcTime); Serial.print("\"");
  Serial.print(",\"utc_date\":\""); Serial.print(g.utcDate); Serial.print("\"");
  Serial.print(",\"nmea_age_ms\":"); Serial.print(age);
  Serial.print(",\"nmea_fresh\":"); Serial.print(fresh ? "true" : "false");
  Serial.print(",\"nmea_sentences\":"); Serial.print(nmeaCount);
  Serial.print(",\"checksum_failures\":"); Serial.print(badChecksum);
  Serial.print(",\"post_ok\":"); Serial.print(postOk);
  Serial.print(",\"post_fail\":"); Serial.print(postFail);
  Serial.println("}");
}

void setup() {
  Serial.begin(USB_BAUD);
  delay(300);

  // GPS UART
  GPSSerial.begin(GPS_BAUD, SERIAL_8N1, GPS_RX_PIN, GPS_TX_PIN);

  // Wi-Fi (auto-reconnect enabled; we also retry explicitly)
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.persistent(false);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWifiAttemptMs = millis();

  Serial.println("{\"type\":\"aeris_gps_boot\",\"ok\":true,\"msg\":\"AERIS ESP32-C3 GPS Wi-Fi bridge ready\",\"gps_rx\":20,\"gps_tx\":21,\"gps_baud\":9600,\"wifi_ssid\":\"AERIS-GroundStation\",\"transport\":\"wifi-http\"}");
}

void loop() {
  ensureWifi();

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
      lineLen = 0; // overflow: drop line
    }
  }

  postStatusToServer();

  unsigned long now = millis();
  if (now - lastStatusMs >= STATUS_SERIAL_MS) {
    lastStatusMs = now;
    emitStatusSerial();
  }
}
