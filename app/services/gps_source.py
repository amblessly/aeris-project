"""Offline GNSS (GPS) source backed by a local serial NMEA receiver.

Why this exists
---------------
Browser geolocation on a desktop/laptop has no offline fix source unless the
OS is backed by hardware GNSS. This service reads a physically attached
USB/serial GNSS receiver (e.g. a u-blox USB dongle plugged into the AERIS
Raspberry Pi 4B) and exposes the latest fix over the local API. The receiver
computes its position from GNSS satellites only — no internet, no cloud
location service, no IP geolocation is involved at any point.

Design guarantees
-----------------
- Never fabricates a fix: `fix` in the status payload is None until a valid
  NMEA fix has been received from the hardware.
- Staleness is explicit: every report carries `age_s` (seconds since the
  receiver last reported a valid position) and `fresh` is False once the fix
  is older than GPS_FRESH_S.
- No transmit to the device; the port is opened read-only at GPS_BAUD.
- If pyserial is missing or no candidate port opens, the service reports
  `available: False` with a machine-readable `reason` — it never invents data.

Configuration (env / aeris.env)
-------------------------------
AERIS_GPS_ENABLED   auto (default) | off | on
AERIS_GPS_PORT      explicit device path (e.g. /dev/ttyUSB0). If unset, common
                    candidates are probed: /dev/serial/by-id/*gps*, *gnss*,
                    /dev/ttyUSB0, /dev/ttyACM0, /dev/ttyS0
AERIS_GPS_BAUD      baud rate (default 9600 — the NMEA default on u-blox and
                    most USB GNSS dongles)
AERIS_GPS_FRESH_S   age in seconds beyond which a fix is reported stale (default 10)
"""
from __future__ import annotations

import fnmatch
import glob
import os
import threading
import time
from typing import Any, Optional

from app.services.nmea import NmeaTracker

GPS_ENABLED = os.getenv("AERIS_GPS_ENABLED", "auto").strip().lower()
GPS_PORT_ENV = os.getenv("AERIS_GPS_PORT", "").strip()
GPS_BAUD = int(os.getenv("AERIS_GPS_BAUD", "9600"))
GPS_FRESH_S = float(os.getenv("AERIS_GPS_FRESH_S", "10"))
GPS_STALE_S = float(os.getenv("AERIS_GPS_STALE_S", "60"))  # beyond this we say "no fix"

_CANDIDATE_PATTERNS = (
    "/dev/serial/by-id/*gps*",
    "/dev/serial/by-id/*gnss*",
    "/dev/serial/by-id/*GNSS*",
    "/dev/serial/by-id/*GNSS*",
    "/dev/ttyUSB*",
    "/dev/ttyACM*",
    "/dev/ttyS0",
)


def _candidate_ports() -> list[str]:
    if GPS_PORT_ENV:
        return [GPS_PORT_ENV]
    seen: list[str] = []
    for pat in _CANDIDATE_PATTERNS:
        for p in sorted(glob.glob(pat)):
            if p not in seen:
                seen.append(p)
    return seen


class GpsSource:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tracker = NmeaTracker()
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._started = False
        self._port: Optional[str] = None
        self._open_error: Optional[str] = None
        self._enabled = GPS_ENABLED not in ("off", "0", "false", "no")
        # Observability / state-machine support
        self._last_sentence_mono: Optional[float] = None
        self._last_fix_mono: Optional[float] = None
        self._had_fix = False
        self._port_opened_mono: Optional[float] = None

    # -- lifecycle -----------------------------------------------------------
    def start(self) -> None:
        with self._lock:
            if self._started or not self._enabled:
                return
            self._started = True
        self._thread = threading.Thread(target=self._run, name="aeris-gnss", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    # -- reader loop -----------------------------------------------------------
    def _run(self) -> None:
        try:
            import serial  # pyserial; optional dependency
        except Exception:
            with self._lock:
                self._open_error = "pyserial_not_installed"
            return
        while not self._stop.is_set():
            candidates = _candidate_ports()
            if not candidates:
                with self._lock:
                    self._port = None
                    self._open_error = "no_candidate_port"
                    self._tracker = NmeaTracker()
                    self._last_sentence_mono = None
                    self._last_fix_mono = None
                    self._had_fix = False
                    self._port_opened_mono = None
                self._stop.wait(2.0)
                continue
            opened_any = False
            for port in candidates:
                if self._stop.is_set():
                    return
                # Skip paths that disappeared between scan and open.
                if not os.path.exists(port):
                    continue
                try:
                    ser = serial.Serial(port, GPS_BAUD, timeout=1.0)
                except Exception as exc:  # busy / no permission / vanished
                    with self._lock:
                        self._open_error = f"open_failed:{port}:{type(exc).__name__}"
                    continue
                opened_any = True
                with self._lock:
                    self._port = port
                    self._open_error = None
                    self._tracker = NmeaTracker()
                    self._last_sentence_mono = None
                    self._last_fix_mono = None
                    self._had_fix = False
                    self._port_opened_mono = time.monotonic()
                try:
                    self._read_loop(ser, port)
                finally:
                    try:
                        ser.close()
                    except Exception:
                        pass
                    with self._lock:
                        self._port = None
                        # Preserve last_fix_mono/had_fix briefly? No: once USB is gone
                        # the device is disconnected. State becomes GPS DISCONNECTED.
                        self._last_sentence_mono = None
                        self._port_opened_mono = None
            if not opened_any:
                self._stop.wait(2.0)

    def _read_loop(self, ser, port: str) -> None:
        buf = b""
        while not self._stop.is_set():
            # Detect USB unplug/re-enumeration even when reads time out.
            if not os.path.exists(port):
                return
            try:
                chunk = ser.read(512)
            except Exception:
                return  # device vanished; outer loop re-probes
            if not chunk:
                # 1s timeout tick — nothing to parse, keep waiting for NMEA.
                continue
            buf += chunk
            if len(buf) > 8192:
                buf = buf[-2048:]
            lines = buf.split(b"\n")
            buf = lines.pop()  # keep a partial trailing line
            for raw in lines:
                line = raw.decode("ascii", errors="ignore")
                before = self._tracker.sentences_seen
                self._tracker.feed_line(line)
                if self._tracker.sentences_seen != before:
                    now_mono = time.monotonic()
                    with self._lock:
                        self._last_sentence_mono = now_mono
                        snap = self._tracker.snapshot()
                        if snap is not None:
                            self._last_fix_mono = now_mono
                            self._had_fix = True

    # -- status ------------------------------------------------------------------
    def status(self) -> dict[str, Any]:
        with self._lock:
            enabled = self._enabled
            port = self._port
            open_error = self._open_error
            tracker = self._tracker
            last_sentence_mono = self._last_sentence_mono
            last_fix_mono = self._last_fix_mono
            had_fix = self._had_fix
        now_mono = time.monotonic()
        snap = tracker.snapshot() if tracker else None

        last_sentence_age_s = (
            round(max(0.0, now_mono - last_sentence_mono), 1)
            if last_sentence_mono is not None else None
        )

        base: dict[str, Any] = {
            "enabled": enabled,
            "provider": "nmea-serial" if enabled else "disabled",
            "port": port,
            "baud": GPS_BAUD,
            "device": port,
            "connected": bool(port),
            "available": bool(port),
            "provider_detail": "USB/serial GNSS receiver (NMEA 0183), offline satellite fix" if port else None,
            "sentences_seen": tracker.sentences_seen,
            "checksum_failures": tracker.checksum_failures,
            "last_sentence_age_s": last_sentence_age_s,
            "fix": None,
            "fresh": False,
            "age_s": None,
            "reason": None,
            "state": "GPS DISCONNECTED",
            "checked_at": time.time(),
        }
        if not enabled:
            base["reason"] = "disabled"
            base["state"] = "GPS DISCONNECTED"
            return base
        if port is None:
            base["reason"] = open_error or "no_serial_gnss_port"
            base["state"] = "GPS DISCONNECTED"
            return base

        # USB serial device is open => connected.
        if snap is None:
            # No current valid fix. Distinguish "waiting for first fix" vs "signal lost".
            if had_fix or last_fix_mono is not None:
                base["reason"] = "signal_lost"
                base["state"] = "GPS SIGNAL LOST"
            else:
                base["reason"] = "waiting_for_fix"
                base["state"] = "WAITING FOR GPS FIX"
            return base

        age = snap.age_s(now_mono)
        fresh = age <= GPS_FRESH_S
        stale = age > GPS_STALE_S
        fix = {
            "lat": snap.lat,
            "lng": snap.lng,
            "altitude_m": snap.altitude_m,
            "speed_mps": snap.speed_mps,
            "course_deg": snap.course_deg,
            "hdop": snap.hdop,
            # Rough estimate derived from HDOP (~5 m per unit). Estimate, not a guarantee.
            "accuracy_m": snap.accuracy_m,
            "satellites": snap.satellites,
            "fix_quality": snap.fix_quality,
            "fix_mode": snap.fix_mode,
            "nmea_utc": snap.nmea_utc,
            "timestamp": (snap.nmea_utc * 1000.0) if snap.nmea_utc else snap.received_wallclock * 1000.0,
            "age_s": round(age, 1),
            "source": "usb-gnss-nmea",
        }
        base["fix"] = fix
        base["age_s"] = round(age, 1)
        base["available"] = True
        if fresh:
            base["fresh"] = True
            base["state"] = "GPS ACTIVE"
            base["reason"] = None
        else:
            base["fresh"] = False
            base["state"] = "GPS SIGNAL LOST"
            base["reason"] = "stale_fix" if stale else "fix_not_fresh"
        return base


_source = GpsSource()


def start_gps_source() -> None:
    _source.start()


def _serial_status() -> dict[str, Any]:
    return _source.status()


def gps_status() -> dict[str, Any]:
    """Unified GPS status.

    Prefers the wireless ESP32 Wi-Fi GPS bridge when it is reporting (or has a fresh fix),
    and falls back to the local USB/serial GNSS source. Both are exposed for diagnostics.
    """
    serial = _serial_status()
    try:
        from app.services.gps_wireless import gps_wireless_status
        wireless = gps_wireless_status()
    except Exception:
        wireless = {
            "transport": "wifi-http",
            "esp32_connected": False,
            "last_report_age_s": None,
            "gps_module": {"connected": False, "status": "unknown", "nmea_sentences": None, "checksum_failures": None, "last_nmea_age_ms": None},
            "has_fix": False,
            "fresh": False,
            "fix": None,
            "age_s": None,
            "state": "GPS DISCONNECTED",
            "reason": "wireless_unavailable",
        }

    wireless_active = bool(wireless.get("esp32_connected")) or bool(wireless.get("fresh"))
    serial_active = bool(serial.get("available")) or bool(serial.get("fresh"))

    # Choose primary source.
    # - Fresh wireless fix wins (ESP32 is the intended field data path).
    # - Wireless ESP32 connected but no fix wins over serial disconnected (shows waiting/signal lost accurately).
    # - Fresh serial wins when wireless not connected.
    # - Otherwise pick whichever is connected/reporting.
    if wireless.get("fresh"):
        primary_name = "wireless"
    elif wireless.get("esp32_connected"):
        primary_name = "wireless"
    elif serial.get("fresh"):
        primary_name = "serial"
    elif serial_active and not wireless_active:
        primary_name = "serial"
    elif wireless.get("last_report_age_s") is not None and not serial_active:
        primary_name = "wireless"
    else:
        primary_name = "serial"

    primary = wireless if primary_name == "wireless" else serial

    # Build unified response with backward-compatible top-level fields.
    if primary_name == "wireless":
        fix = wireless.get("fix")
        state = wireless.get("state") or "GPS DISCONNECTED"
        fresh = bool(wireless.get("fresh"))
        age_s = wireless.get("age_s")
        reason = wireless.get("reason")
        available = bool(wireless.get("esp32_connected"))
        connected = bool(wireless.get("esp32_connected"))
        provider = "esp32-wifi-nmea"
        port = None
        baud = None
        sentences_seen = (wireless.get("gps_module") or {}).get("nmea_sentences")
        checksum_failures = (wireless.get("gps_module") or {}).get("checksum_failures")
        last_sentence_age_ms = (wireless.get("gps_module") or {}).get("last_nmea_age_ms")
        last_sentence_age_s = (round(last_sentence_age_ms / 1000.0, 1) if isinstance(last_sentence_age_ms, (int, float)) else None)
    else:
        fix = serial.get("fix")
        state = serial.get("state") or "GPS DISCONNECTED"
        fresh = bool(serial.get("fresh"))
        age_s = serial.get("age_s")
        reason = serial.get("reason")
        available = bool(serial.get("available"))
        connected = bool(serial.get("connected"))
        provider = serial.get("provider") or "nmea-serial"
        port = serial.get("port")
        baud = serial.get("baud")
        sentences_seen = serial.get("sentences_seen")
        checksum_failures = serial.get("checksum_failures")
        last_sentence_age_s = serial.get("last_sentence_age_s")

    # Keep top-level fix shape compatible with existing frontend.
    if isinstance(fix, dict):
        # Ensure source label is meaningful.
        if primary_name == "wireless":
            fix = {**fix, "source": fix.get("source") or "esp32-wifi-nmea"}
        else:
            fix = {**fix, "source": fix.get("source") or "usb-gnss-nmea"}

    return {
        "enabled": True,
        "provider": provider,
        "port": port,
        "baud": baud,
        "device": port,
        "connected": connected,
        "available": available,
        "provider_detail": (
            "ESP32 GPS bridge over AERIS Wi-Fi (USB power only; no USB data link to RPi)"
            if primary_name == "wireless"
            else serial.get("provider_detail")
        ),
        "sentences_seen": sentences_seen,
        "checksum_failures": checksum_failures,
        "last_sentence_age_s": last_sentence_age_s,
        "fix": fix,
        "fresh": fresh,
        "age_s": age_s,
        "reason": reason,
        "state": state,
        "checked_at": time.time(),
        # Explicit separate statuses (requested)
        "transport": "wifi" if primary_name == "wireless" else "serial",
        "esp32": {
            "connected": bool(wireless.get("esp32_connected")),
            "transport": wireless.get("transport", "wifi-http"),
            "last_report_age_s": wireless.get("last_report_age_s"),
            "last_report_at": wireless.get("last_report_at"),
            "device_id": wireless.get("device_id"),
            "uptime_ms": wireless.get("uptime_ms"),
        },
        "gps_module": (
            wireless.get("gps_module")
            if (primary_name == "wireless" or wireless.get("esp32_connected") or wireless.get("last_report_age_s") is not None)
            else ({
                # Serial-only source: module is the USB GNSS receiver itself.
                "connected": bool(serial.get("connected")),
                "status": "nmea_active" if serial.get("sentences_seen") else ("not_detected" if not serial.get("connected") else "no_nmea"),
                "nmea_sentences": serial.get("sentences_seen"),
                "checksum_failures": serial.get("checksum_failures"),
                "last_nmea_age_ms": int(serial.get("last_sentence_age_s") * 1000) if isinstance(serial.get("last_sentence_age_s"), (int, float)) else None,
            } if serial.get("connected") else (wireless.get("gps_module") or {
                "connected": False,
                "status": "unknown",
                "nmea_sentences": None,
                "checksum_failures": None,
                "last_nmea_age_ms": None,
            }))
        ),
        "gps_fix": {
            "state": state,
            "has_fix": bool(fresh and fix),
            "fresh": fresh,
            "age_s": age_s,
            "reason": reason,
        },
        "sources": {
            "wireless_esp32": wireless,
            "serial_usb": serial,
        },
    }
