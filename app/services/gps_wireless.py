"""In-memory store for GPS reports received wirelessly from the ESP32.

This is the data path used when the ESP32 is powered over USB (laptop/power bank)
and connected to the AERIS Wi-Fi AP hosted by the Raspberry Pi. USB is power-only;
GPS data arrives here over HTTP on the local AERIS network.

Design guarantees:
- Never fabricates coordinates. A fix is exposed only when the ESP32 reports a
  real valid GNSS fix (has_fix + lat/lng present).
- Staleness is explicit: reports older than the freshness window are marked stale
  and their coordinates are not presented as a live fix.
- ESP32 connection, GPS module status, and GNSS fix status are tracked separately.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Optional

# If no heartbeat/report arrives within this window, the ESP32 is considered disconnected.
ESP32_HEARTBEAT_TIMEOUT_S = 12.0
# A fix older than this is not "live".
GPS_WIRELESS_FRESH_S = 10.0
# A previously-known fix older than this is treated as signal lost.
GPS_WIRELESS_STALE_S = 60.0


class GpsWirelessStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_report_mono: Optional[float] = None
        self._last_report_wall: Optional[float] = None
        self._last_fix_mono: Optional[float] = None
        self._had_fix: bool = False
        self._last_payload: dict[str, Any] | None = None

    def update(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Store a validated report from the ESP32. Returns the normalized snapshot."""
        now_mono = time.monotonic()
        now_wall = time.time()
        normalized = self._normalize(payload, now_mono, now_wall)
        with self._lock:
            self._last_report_mono = now_mono
            self._last_report_wall = now_wall
            self._last_payload = normalized
            if normalized.get("fix") is not None:
                self._last_fix_mono = now_mono
                self._had_fix = True
        return self.status()

    def _normalize(self, payload: dict[str, Any], now_mono: float, now_wall: float) -> dict[str, Any]:
        # Identity / connectivity
        device_id = payload.get("device_id")
        if not isinstance(device_id, str) or not device_id.strip():
            device_id = "esp32-gps"
        device_id = device_id.strip()[:64]

        # GPS module / receiver status reported by ESP32
        gps_module = payload.get("gps_module") if isinstance(payload.get("gps_module"), dict) else {}
        module_connected = gps_module.get("connected")
        if not isinstance(module_connected, bool):
            # Infer: if we've ever seen NMEA sentences or the ESP32 says module is present.
            sentences = payload.get("nmea_sentences")
            module_connected = isinstance(sentences, (int, float)) and sentences > 0
        nmea_seen = payload.get("nmea_sentences")
        checksum_failures = payload.get("checksum_failures")
        last_nmea_age_ms = payload.get("nmea_age_ms")
        module_status = gps_module.get("status")
        if not isinstance(module_status, str):
            if module_connected and isinstance(last_nmea_age_ms, (int, float)) and last_nmea_age_ms < 10000:
                module_status = "nmea_active"
            elif module_connected:
                module_status = "no_nmea"
            else:
                module_status = "not_detected"

        # Fix
        fix = None
        has_fix = bool(payload.get("has_fix") or payload.get("fix") is True)
        lat = payload.get("lat")
        lng = payload.get("lng")
        if isinstance(lat, (int, float)) and isinstance(lng, (int, float)):
            latf, lngf = float(lat), float(lng)
            if (-90.0 <= latf <= 90.0 and -180.0 <= lngf <= 180.0 and not (latf == 0.0 and lngf == 0.0)):
                if has_fix or (payload.get("fix_quality") or 0) > 0:
                    def _num(v):
                        return float(v) if isinstance(v, (int, float)) else None
                    def _int(v):
                        return int(v) if isinstance(v, (int, float)) else None
                    satellites = _int(payload.get("satellites"))
                    hdop = _num(payload.get("hdop"))
                    altitude_m = _num(payload.get("altitude_m"))
                    speed_mps = _num(payload.get("speed_mps"))
                    course_deg = _num(payload.get("course_deg"))
                    fix_quality = _int(payload.get("fix_quality"))
                    fix_mode = _int(payload.get("fix_mode"))
                    accuracy_m = round(hdop * 5.0, 1) if (hdop is not None and hdop > 0) else None
                    nmea_utc = payload.get("nmea_utc")
                    if not isinstance(nmea_utc, (int, float)):
                        nmea_utc = None
                    timestamp = (float(nmea_utc) * 1000.0) if nmea_utc else (now_wall * 1000.0)
                    fix = {
                        "lat": latf,
                        "lng": lngf,
                        "altitude_m": altitude_m,
                        "speed_mps": speed_mps,
                        "course_deg": course_deg,
                        "hdop": hdop,
                        "accuracy_m": accuracy_m,
                        "satellites": satellites,
                        "fix_quality": fix_quality,
                        "fix_mode": fix_mode,
                        "nmea_utc": nmea_utc,
                        "timestamp": timestamp,
                        "source": "esp32-wifi-nmea",
                    }

        return {
            "device_id": device_id,
            "transport": "wifi-http",
            "received_wallclock": now_wall,
            "uptime_ms": payload.get("uptime_ms") if isinstance(payload.get("uptime_ms"), (int, float)) else None,
            "gps_module": {
                "connected": bool(module_connected),
                "status": module_status,
                "nmea_sentences": int(nmea_seen) if isinstance(nmea_seen, (int, float)) else None,
                "checksum_failures": int(checksum_failures) if isinstance(checksum_failures, (int, float)) else None,
                "last_nmea_age_ms": int(last_nmea_age_ms) if isinstance(last_nmea_age_ms, (int, float)) else None,
            },
            "fix": fix,
        }

    def status(self) -> dict[str, Any]:
        now_mono = time.monotonic()
        now_wall = time.time()
        with self._lock:
            last_report_mono = self._last_report_mono
            last_report_wall = self._last_report_wall
            last_fix_mono = self._last_fix_mono
            had_fix = self._had_fix
            payload = dict(self._last_payload) if self._last_payload else None

        report_age_s = (max(0.0, now_mono - last_report_mono) if last_report_mono is not None else None)
        esp32_connected = report_age_s is not None and report_age_s <= ESP32_HEARTBEAT_TIMEOUT_S

        base: dict[str, Any] = {
            "transport": "wifi-http",
            "esp32_connected": esp32_connected,
            "last_report_age_s": round(report_age_s, 1) if report_age_s is not None else None,
            "last_report_at": last_report_wall,
            "device_id": (payload or {}).get("device_id"),
            "uptime_ms": (payload or {}).get("uptime_ms"),
            "gps_module": (payload or {}).get("gps_module") or {
                "connected": False,
                "status": "unknown",
                "nmea_sentences": None,
                "checksum_failures": None,
                "last_nmea_age_ms": None,
            },
            "has_fix": False,
            "fresh": False,
            "fix": None,
            "age_s": None,
            "state": "GPS DISCONNECTED",
            "reason": "no_esp32_report",
        }

        if not esp32_connected:
            # Keep last known fix context? No live claim. But expose module as unknown when disconnected.
            base["gps_module"] = {
                "connected": False,
                "status": "unknown",
                "nmea_sentences": (payload or {}).get("gps_module", {}).get("nmea_sentences") if payload else None,
                "checksum_failures": (payload or {}).get("gps_module", {}).get("checksum_failures") if payload else None,
                "last_nmea_age_ms": None,
            }
            base["state"] = "GPS DISCONNECTED"
            base["reason"] = "esp32_not_connected"
            # Preserve last known fix for reference but mark as not live (no top-level live fix).
            if payload and payload.get("fix") and last_fix_mono is not None:
                age = max(0.0, now_mono - last_fix_mono)
                stale_fix = dict(payload["fix"])
                stale_fix["age_s"] = round(age, 1)
                base["last_known_fix"] = stale_fix
                base["age_s"] = round(age, 1)
            return base

        # ESP32 is connected (we're receiving reports over Wi-Fi)
        base["reason"] = None
        fix = (payload or {}).get("fix")
        gps_module = base["gps_module"]

        if fix is None:
            if had_fix or last_fix_mono is not None:
                base["state"] = "GPS SIGNAL LOST"
                base["reason"] = "signal_lost"
            else:
                base["state"] = "WAITING FOR GPS FIX"
                base["reason"] = "waiting_for_fix"
            # If module not reporting NMEA, be explicit
            if not gps_module.get("connected"):
                base["reason"] = "gps_module_not_detected"
            return base

        age = max(0.0, now_mono - (last_fix_mono or now_mono))
        fix_out = dict(fix)
        fix_out["age_s"] = round(age, 1)
        base["fix"] = fix_out
        base["age_s"] = round(age, 1)
        if age <= GPS_WIRELESS_FRESH_S:
            base["has_fix"] = True
            base["fresh"] = True
            base["state"] = "GPS ACTIVE"
            base["reason"] = None
        else:
            base["has_fix"] = False
            base["fresh"] = False
            base["state"] = "GPS SIGNAL LOST"
            base["reason"] = "stale_fix" if age > GPS_WIRELESS_STALE_S else "fix_not_fresh"
        return base


_store = GpsWirelessStore()


def update_gps_wireless(payload: dict[str, Any]) -> dict[str, Any]:
    return _store.update(payload)


def gps_wireless_status() -> dict[str, Any]:
    return _store.status()
