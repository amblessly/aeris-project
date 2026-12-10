"""
AERIS ESP32-C3 Super Mini - GPS NMEA bridge (MicroPython, Wi-Fi + USB power only)

Hardware (target):
  ESP32: ESP32-C3 Super Mini
  GPS:   GY-GPS6MV2 (u-blox NEO-6M-001)
  VCC -> 3V3, GND -> GND
  GPS TX -> ESP32 GPIO20 (UART RX)
  GPS RX -> ESP32 GPIO21 (UART TX)
  Baud: 9600 (NEO-6M default)

Power/data rules:
  - ESP32 powered through laptop USB port only.
  - USB is power + optional debug serial output, NOT the GPS data connection to the RPi.
  - GPS status/coordinates are sent over AERIS Wi-Fi HTTP to the Raspberry Pi backend.

Behavior:
  - Auto-connects to configured AERIS Wi-Fi and auto-reconnects on disconnect.
  - Reads real NMEA from GPS UART.
  - Sends periodic JSON heartbeat/status to RPi.
  - Includes real lat/lng only when a valid GPS fix is available.
  - Never fabricates coordinates.
"""

import machine
import network
import time
import sys
import json
import socket

# ===================== USER CONFIG =====================
WIFI_SSID = "AERIS-GroundStation"
WIFI_PASSWORD = "change-me-before-deployment"  # must match AERIS_HOTSPOT_PASSWORD on RPi
AERIS_SERVER_HOST = "192.168.4.1"
AERIS_SERVER_PORT = 5000
AERIS_GPS_INGEST_PATH = "/api/gps/ingest"
AERIS_GPS_INGEST_TOKEN = ""  # optional; set only if RPi enforces token
DEVICE_ID = "aeris-esp32c3-gps"
# =======================================================

GPS_RX = 20  # GPS TX -> ESP32 GPIO20
GPS_TX = 21  # GPS RX -> ESP32 GPIO21
GPS_BAUD = 9600

STATUS_SERIAL_MS = 5000
HTTP_POST_MS = 3000
WIFI_RETRY_MS = 5000

uart = machine.UART(1, baudrate=GPS_BAUD, tx=GPS_TX, rx=GPS_RX, timeout=200)
wlan = network.WLAN(network.STA_IF)


def log(obj):
    try:
        sys.stdout.write(json.dumps(obj) + "\n")
    except Exception:
        pass


def ensure_wifi(force=False):
    try:
        if not wlan.active():
            wlan.active(True)
        if wlan.isconnected():
            return True
        # Non-blocking connect attempt; status checked on next loops.
        if force or not getattr(ensure_wifi, "_last_attempt", 0) or time.ticks_diff(time.ticks_ms(), ensure_wifi._last_attempt) >= WIFI_RETRY_MS:
            ensure_wifi._last_attempt = time.ticks_ms()
            try:
                wlan.connect(WIFI_SSID, WIFI_PASSWORD)
            except Exception as e:
                log({"type": "aeris_wifi", "ok": False, "state": "connect_error", "error": str(e)})
        return wlan.isconnected()
    except Exception as e:
        log({"type": "aeris_wifi", "ok": False, "state": "error", "error": str(e)})
        return False


def http_post_json(host, port, path, payload, token=""):
    body = json.dumps(payload)
    headers = (
        "POST {} HTTP/1.1\r\n"
        "Host: {}:{}\r\n"
        "Content-Type: application/json\r\n"
        "Content-Length: {}\r\n"
        "Connection: close\r\n".format(path, host, port, len(body))
    )
    if token:
        headers += "X-AERIS-GPS-TOKEN: {}\r\n".format(token)
    req = headers + "\r\n" + body
    addr = socket.getaddrinfo(host, port)[0][-1]
    s = socket.socket()
    try:
        s.settimeout(4)
        s.connect(addr)
        s.send(req.encode())
        # read small response
        resp = b""
        try:
            while True:
                chunk = s.recv(256)
                if not chunk:
                    break
                resp += chunk
                if len(resp) > 1024:
                    break
        except Exception:
            pass
        # parse status code
        code = None
        try:
            first = resp.split(b"\r\n", 1)[0]
            parts = first.split()
            if len(parts) >= 2:
                code = int(parts[1])
        except Exception:
            pass
        return code, resp[:200]
    finally:
        try:
            s.close()
        except Exception:
            pass


def _checksum_ok(line):
    if not line.startswith('$') or '*' not in line:
        return False
    body, star, cs = line[1:].partition('*')
    try:
        want = int(cs[:2], 16)
    except Exception:
        return False
    s = 0
    for ch in body:
        s ^= ord(ch)
    return s == want


def _dm(v, hemi):
    if not v or not hemi:
        return None
    try:
        dot = v.find('.')
        deg = int(v[:dot-2])
        minutes = float(v[dot-2:])
        val = deg + minutes/60.0
        if hemi in ('S', 'W'):
            val = -val
        return val
    except Exception:
        return None


buf = b''
last_status = time.ticks_ms()
last_post = time.ticks_ms()
nmea_count = 0
bad = 0
post_ok = 0
post_fail = 0
last_fix_ms = None
last_nmea_ms = None
fix_quality = 0
sats = 0
hdop = None
lat = None
lng = None
alt = None
utc_time = ''
utc_date = ''
fix_mode = 0
rmc_valid = False


def parse_line(line):
    global fix_quality, sats, hdop, lat, lng, alt, utc_time, utc_date, fix_mode, rmc_valid, last_fix_ms, last_nmea_ms
    if not _checksum_ok(line):
        return False
    last_nmea_ms = time.ticks_ms()
    parts = line.split('*')[0].split(',')
    if not parts:
        return False
    code = parts[0][-3:] if len(parts[0]) >= 6 else parts[0]
    if code == 'GGA' and len(parts) > 10:
        utc_time = parts[1] or utc_time
        try:
            fix_quality = int(parts[6] or '0')
        except Exception:
            fix_quality = 0
        try:
            sats = int(parts[7] or '0')
        except Exception:
            sats = 0
        try:
            hdop = float(parts[8]) if parts[8] else None
        except Exception:
            hdop = None
        la = _dm(parts[2], parts[3])
        lo = _dm(parts[4], parts[5])
        if la is not None and lo is not None and fix_quality > 0 and not (la == 0 and lo == 0):
            lat, lng = la, lo
            last_fix_ms = time.ticks_ms()
        elif fix_quality == 0:
            pass
        if parts[9]:
            try:
                alt = float(parts[9])
            except Exception:
                pass
    elif code == 'RMC' and len(parts) > 9:
        utc_time = parts[1] or utc_time
        rmc_valid = (parts[2] == 'A')
        utc_date = parts[9] or utc_date
        la = _dm(parts[3], parts[4])
        lo = _dm(parts[5], parts[6])
        if la is not None and lo is not None and rmc_valid and not (la == 0 and lo == 0):
            lat, lng = la, lo
            last_fix_ms = time.ticks_ms()
        elif not rmc_valid and fix_quality == 0:
            lat = None
            lng = None
    elif code == 'GSA' and len(parts) > 2:
        try:
            fix_mode = int(parts[2] or '0')
        except Exception:
            fix_mode = 0
        if len(parts) > 16 and parts[16]:
            try:
                hdop = float(parts[16])
            except Exception:
                pass
    return True


def build_payload():
    now = time.ticks_ms()
    age = 999999 if last_nmea_ms is None else time.ticks_diff(now, last_nmea_ms)
    nmea_fresh = last_nmea_ms is not None and age < 10000
    has_fix = (lat is not None and lng is not None and fix_quality > 0 and fix_mode >= 2)
    if not rmc_valid and lat is not None and fix_quality > 0:
        has_fix = True
    gps_module_connected = bool(nmea_fresh)
    ip = ""
    try:
        if wlan.isconnected():
            ip = wlan.ifconfig()[0]
    except Exception:
        ip = ""
    return {
        "device_id": DEVICE_ID,
        "transport": "wifi-http",
        "uptime_ms": time.ticks_ms(),
        "esp32_wifi": {
            "connected": bool(wlan.isconnected()),
            "ssid": WIFI_SSID,
            "rssi": None,
            "ip": ip,
        },
        "gps_module": {
            "connected": gps_module_connected,
            "status": "nmea_active" if gps_module_connected else "no_nmea",
        },
        "has_fix": has_fix,
        "fix_quality": fix_quality,
        "fix_mode": fix_mode,
        "satellites": sats,
        "hdop": hdop,
        "lat": lat if has_fix else None,
        "lng": lng if has_fix else None,
        "altitude_m": alt if has_fix else None,
        "utc_time": utc_time,
        "utc_date": utc_date,
        "nmea_age_ms": age,
        "nmea_fresh": nmea_fresh,
        "nmea_sentences": nmea_count,
        "checksum_failures": bad,
    }


# Boot
try:
    wlan.active(True)
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)
except Exception:
    pass

log({
    "type": "aeris_gps_boot",
    "ok": True,
    "msg": "AERIS ESP32-C3 GPS Wi-Fi bridge ready (MicroPython)",
    "gps_rx": GPS_RX,
    "gps_tx": GPS_TX,
    "gps_baud": GPS_BAUD,
    "wifi_ssid": WIFI_SSID,
    "transport": "wifi-http",
})

while True:
    try:
        ensure_wifi()

        n = uart.any()
        if n:
            data = uart.read(n)
            if data:
                buf += data
                while b'\n' in buf:
                    raw, buf = buf.split(b'\n', 1)
                    raw = raw.replace(b'\r', b'')
                    if not raw.startswith(b'$'):
                        continue
                    line = raw.decode('utf-8', 'ignore').strip()
                    # Debug-only USB serial output (laptop). NOT the RPi data path.
                    try:
                        sys.stdout.write(line + '\n')
                    except Exception:
                        pass
                    if parse_line(line):
                        nmea_count += 1
                    else:
                        bad += 1
        else:
            time.sleep_ms(20)

        now = time.ticks_ms()

        # Periodic HTTP heartbeat/status to Raspberry Pi
        if time.ticks_diff(now, last_post) >= HTTP_POST_MS:
            last_post = now
            if wlan.isconnected():
                try:
                    payload = build_payload()
                    code, _ = http_post_json(
                        AERIS_SERVER_HOST, AERIS_SERVER_PORT, AERIS_GPS_INGEST_PATH,
                        payload, AERIS_GPS_INGEST_TOKEN
                    )
                    if code and 200 <= code < 300:
                        post_ok += 1
                        log({"type": "aeris_http", "ok": True, "code": code, "post_ok": post_ok, "post_fail": post_fail})
                    else:
                        post_fail += 1
                        log({"type": "aeris_http", "ok": False, "code": code, "post_ok": post_ok, "post_fail": post_fail})
                except Exception as e:
                    post_fail += 1
                    log({"type": "aeris_http", "ok": False, "error": str(e), "post_ok": post_ok, "post_fail": post_fail})
            else:
                # Not connected; just report locally.
                pass

        # Periodic local serial status (debug)
        if time.ticks_diff(now, last_status) >= STATUS_SERIAL_MS:
            last_status = now
            st = build_payload()
            st["type"] = "aeris_gps"
            st["ok"] = True
            st["post_ok"] = post_ok
            st["post_fail"] = post_fail
            log(st)

    except Exception as e:
        try:
            log({"type": "aeris_error", "error": str(e)})
        except Exception:
            pass
        time.sleep_ms(200)
