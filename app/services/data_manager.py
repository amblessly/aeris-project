"""Central runtime state and hardware polling loop.

Collects real thermal frames from the AMG8833 Grid-EYE (8x8), runs thermal
presence detection, stores events, and transmits selected telemetry over LoRa
when available. No simulated sensor or radio data is generated.
"""
from __future__ import annotations

import asyncio
import glob
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Optional

from app.ai.human_detection import detect_human_presence
from app.communication.lora_receiver import LoRaReceiver
from app.communication.lora_transmitter import LoRaTransmitter
from app.config import (
    AMG8833_POLL_HZ,
    DEVICE_ID,
    DEVICE_NAME,
    HOTSPOT_IP,
    HOTSPOT_SSID,
    HOTSPOT_SUBNET_CIDR,
    LORA_TX_INTERVAL_S,
    WIFI_AP_CON_NAME,
    WIFI_BACKUP_AP_CON_NAME,
    WIFI_BACKUP_IFACE,
    WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES,
    WIFI_FAILOVER_ENABLED,
    WIFI_FAILOVER_HYSTERESIS,
    WIFI_FAILOVER_MAX_BACKOFF_S,
    WIFI_FAILOVER_RECOVERY_CHECKS,
    WIFI_PREFERRED_BAND,
    WIFI_PREFERRED_CHANNEL,
    WIFI_PRIMARY_IFACE,
    WIFI_RECONNECT_BACKOFF_S,
    WIFI_STATUS_CACHE_S,
)
from app.sensors.amg8833 import AMG8833Sensor
from app.sensors.thermal_processing import frame_to_heatmap_values
from app.storage.database import Database


def _run_cmd(cmd: list[str], timeout: float = 1.5) -> tuple[int, str, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)



class DataManager:
    WIFI_STABLE_CHECKS = 2

    def __init__(self) -> None:
        self.sensor = AMG8833Sensor()
        self.lora_tx = LoRaTransmitter()
        self.lora_rx = LoRaReceiver()
        self.db = Database()
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._subscribers: set[asyncio.Queue] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._last_lora_tx = 0.0
        self._last_detection_log_ts = 0.0
        self._last_detection_publish_ts = 0.0
        self._cached_recent_detections: list[dict[str, Any]] = []
        self._wifi_cache: dict[str, Any] | None = None
        self._wifi_cache_ts: float = 0.0
        self._wifi_verified: dict[str, Any] | None = None
        self._wifi_ap_ok_streak: int = 0
        self._wifi_ap_fail_streak: int = 0
        self._cpu_prev_total: int | None = None
        self._cpu_prev_idle: int | None = None
        self._last_good_host: dict[str, Any] = {}
        # Wi-Fi failover / AERIS AP management state
        self._wifi_failover: dict[str, Any] = {
            "active_interface": None,
            "failover_state": "unknown",
            "failover_reason": "not_evaluated",
            "primary_unhealthy_checks": 0,
            "primary_healthy_checks": 0,
            "backup_unhealthy_checks": 0,
            "backup_healthy_checks": 0,
            "last_switch_ts": None,
            "last_recovery_ts": None,
            "backoff_until_ts": 0.0,
            "backoff_s": 0.0,
            "system_changes_applied": False,
        }
        self._network_cache: dict[str, Any] | None = None
        self._network_cache_ts: float = 0.0
        self._state: dict[str, Any] = self._initial_state()

    def _get_host_stats(self) -> dict[str, Any]:
        """Collect Raspberry Pi host stats from /proc and sysfs. Values are real readings; missing fields are null."""
        stats: dict[str, Any] = {
            "cpu_temp_c": None,
            "cpu_percent": None,
            "mem_percent": None,
            "mem_used_mb": None,
            "mem_total_mb": None,
            "disk_percent": None,
            "disk_used_gb": None,
            "disk_total_gb": None,
            "uptime_s": None,
            "load_1": None,
        }

        try:
            with open("/sys/class/thermal/thermal_zone0/temp", "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if raw:
                v = float(raw)
                stats["cpu_temp_c"] = round(v / 1000.0, 1) if v > 1000 else round(v, 1)
        except Exception:
            pass

        try:
            with open("/proc/stat", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("cpu "):
                        parts = [int(x) for x in line.split()[1:]]
                        idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
                        total = sum(parts)
                        if self._cpu_prev_total is not None and self._cpu_prev_idle is not None:
                            dt = total - self._cpu_prev_total
                            di = idle - self._cpu_prev_idle
                            if dt > 0:
                                stats["cpu_percent"] = round(max(0.0, min(100.0, (dt - di) * 100.0 / dt)), 1)
                        self._cpu_prev_total = total
                        self._cpu_prev_idle = idle
                        break
        except Exception:
            pass

        try:
            meminfo: dict[str, int] = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if ":" not in line:
                        continue
                    k, v = line.split(":", 1)
                    m = re.match(r"\s*(\d+)", v)
                    if m:
                        meminfo[k.strip()] = int(m.group(1))  # kB
            total_kb = meminfo.get("MemTotal")
            avail_kb = meminfo.get("MemAvailable")
            if total_kb and avail_kb is not None and total_kb > 0:
                used_kb = max(0, total_kb - avail_kb)
                stats["mem_total_mb"] = round(total_kb / 1024.0, 0)
                stats["mem_used_mb"] = round(used_kb / 1024.0, 0)
                stats["mem_percent"] = round((used_kb / total_kb) * 100.0, 1)
        except Exception:
            pass

        try:
            st = os.statvfs("/")
            total = st.f_frsize * st.f_blocks
            free = st.f_frsize * st.f_bavail
            used = max(0, total - free)
            if total > 0:
                stats["disk_total_gb"] = round(total / (1024 ** 3), 1)
                stats["disk_used_gb"] = round(used / (1024 ** 3), 1)
                stats["disk_percent"] = round((used / total) * 100.0, 1)
        except Exception:
            pass

        try:
            with open("/proc/uptime", "r", encoding="utf-8") as f:
                first = f.read().strip().split()[0]
            stats["uptime_s"] = int(float(first))
        except Exception:
            pass

        try:
            with open("/proc/loadavg", "r", encoding="utf-8") as f:
                first = f.read().strip().split()[0]
            stats["load_1"] = round(float(first), 2)
        except Exception:
            pass

        # Preserve last valid host readings to avoid N/A flicker on transient read failures
        merged = dict(stats)
        for k, v in stats.items():
            if v is None and k in self._last_good_host:
                merged[k] = self._last_good_host[k]
            elif v is not None:
                self._last_good_host[k] = v
        return merged

    def _build_health(self, state: dict[str, Any], now_ts: float | None = None) -> dict[str, Any]:
        """Build a simple health summary from a system state snapshot.

        Pure/status-derivation helper (no side effects) used by API/tests.
        Status vocabulary: healthy, disconnected, unavailable, stale, degraded.
        """
        now = time.time() if now_ts is None else float(now_ts)
        sensor = state.get("sensor") or {}
        thermal = state.get("thermal") or {}
        detection = state.get("detection") or {}
        lora = state.get("lora") or {}
        lora_tx = (lora.get("transmitter") or {})
        wifi = state.get("wifi") or {}
        gps = state.get("gps") or {}

        sensor_ok = bool(sensor.get("connected"))
        sensor_status = "healthy" if sensor_ok else "disconnected"

        thermal_status = "healthy" if bool(thermal.get("available")) and sensor_ok else "disconnected"
        detection_status = "healthy" if bool(detection.get("available")) and sensor_ok else "disconnected"

        lora_enabled = bool(lora_tx.get("enabled"))
        lora_init = bool(lora_tx.get("initialized"))
        if not lora_enabled:
            lora_status = "unavailable"
        elif lora_init:
            lora_status = "healthy" if lora_tx.get("last_tx_ok", True) else "degraded"
        else:
            lora_status = "disconnected"

        wifi_stale = bool(wifi.get("stale"))
        wifi_active = bool(wifi.get("active")) or str(wifi.get("state", "")).lower() in ("active", "connected")
        if wifi_stale:
            network_status = "stale"
        elif wifi_active and wifi.get("verified", True):
            network_status = "healthy"
        elif str(wifi.get("operation_mode", "")).lower() == "development":
            network_status = "disconnected" if not wifi_active else "healthy"
        else:
            network_status = "disconnected"

        gps_enabled = bool(gps.get("enabled"))
        gps_fix = gps.get("fix")
        gps_fresh = bool(gps.get("fresh"))
        if not gps_enabled:
            gps_status = "unavailable"
        elif gps_fresh and gps_fix:
            gps_status = "healthy"
        elif gps.get("available"):
            gps_status = "degraded"
        else:
            gps_status = "unavailable"

        return {
            "timestamp": now,
            "overall": "healthy" if all(v["status"] in ("healthy", "unavailable") for v in {
                "sensor": {"status": sensor_status},
                "thermal": {"status": thermal_status},
                "detection": {"status": detection_status},
                "lora": {"status": lora_status},
                "network": {"status": network_status},
                "gps": {"status": gps_status},
            }.values()) else "degraded",
            "subsystems": {
                "sensor": {"status": sensor_status, "error": sensor.get("error")},
                "thermal": {"status": thermal_status},
                "detection": {"status": detection_status},
                "lora": {"status": lora_status, "enabled": lora_enabled, "initialized": lora_init, "last_error": lora_tx.get("last_error")},
                "network": {"status": network_status, "stale": wifi_stale, "state": wifi.get("state")},
                "gps": {"status": gps_status, "enabled": gps_enabled, "fresh": gps_fresh, "reason": gps.get("reason")},
            },
        }

    def _initial_state(self) -> dict[str, Any]:
        return {
            "type": "system_state",
            "timestamp": time.time(),
            "device": {"id": DEVICE_ID, "name": DEVICE_NAME},
            "network": {
                "hotspot_ssid": HOTSPOT_SSID,
                "hotspot_ip": HOTSPOT_IP,
                "dashboard_url": f"http://{HOTSPOT_IP}:5000",
            },
            "wifi": {
                "name": "AERIS Local Wi-Fi",
                "active": False,
                "state": "unknown",
                "target_ssid": HOTSPOT_SSID,
                "target_ip": HOTSPOT_IP,
                "ssid": None,
                "ip": None,
                "interface": None,
                "mode": None,
                "details": "Not checked yet",
            },
            "sensor": {"connected": False, "sensor": "AMG8833", "error": "Not initialized", "state": "initializing", "address_hex": "0x69", "resolution": "8x8"},
            "thermal": {
                "available": False,
                "frame": None,
                "heatmap": None,
                "min_c": None,
                "max_c": None,
                "avg_c": None,
                "unit": "C",
                "resolution": "8x8",
            },
            "detection": {
                "available": False,
                "person_detected": False,
                "detection_type": "unavailable",
                "confidence": 0.0,
            },
            "lora": {
                "transmitter": {"enabled": False, "initialized": False},
                "receiver": {"available": False, "initialized": False},
            },
            "host": self._get_host_stats(),
            "recent_detections": [],
        }

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            # shallow copy with nested copies for safety
            import copy
            return copy.deepcopy(self._state)

    async def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        with self._lock:
            self._subscribers.add(q)
        return q

    async def unsubscribe(self, q: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers.discard(q)

    def _publish(self, state: dict[str, Any]) -> None:
        if not self._loop:
            return
        with self._lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                self._loop.call_soon_threadsafe(q.put_nowait, state)
            except Exception:
                pass

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="aeris-data-manager", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3.0)
        try:
            self.sensor.disconnect()
        except Exception:
            pass
        try:
            self.lora_tx.close()
        except Exception:
            pass
        try:
            self.db.close()
        except Exception:
            pass

    def _run(self) -> None:
        self.sensor.connect()
        self.lora_tx.init()
        self.lora_rx.start()
        # Polling interval based on sensor poll rate (AMG8833 supports 1/10 FPS)
        interval = 1.0 / float(AMG8833_POLL_HZ) if AMG8833_POLL_HZ > 0 else 0.2
        interval = max(0.1, min(2.0, interval))
        while not self._stop.is_set():
            ts = time.time()
            frame = self.sensor.read_frame()
            sensor_status = self.sensor.status.to_dict()
            sensor_status["state"] = getattr(self.sensor, "sensor_state", "initializing" if sensor_status.get("frames_read", 0) == 0 else ("connected" if sensor_status.get("connected") else "disconnected"))

            prev_state = self.get_state() if hasattr(self, "_state") else {}
            prev_thermal = (prev_state.get("thermal") or {}) if isinstance(prev_state, dict) else {}

            if frame is not None:
                detection = detect_human_presence(frame)
                heatmap = frame_to_heatmap_values(frame)
                frame_age_s = round(max(0.0, ts - frame.timestamp), 3)
                thermal = {
                    "available": True,
                    "stale": False,
                    "sensor": "AMG8833",
                    "address": "0x69",
                    "resolution": f"{frame.width}x{frame.height}",
                    "connected": bool(sensor_status.get("connected")),
                    "unit": "C",
                    "timestamp": frame.timestamp,
                    "timestamp_iso": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(frame.timestamp)),
                    "frame": {
                        "width": frame.width,
                        "height": frame.height,
                        "min_c": round(frame.min_c, 2),
                        "max_c": round(frame.max_c, 2),
                        "avg_c": round(frame.avg_c, 2),
                        "timestamp": frame.timestamp,
                        "age_s": frame_age_s,
                        "valid_pixels": frame.valid_pixels,
                        "invalid_pixels": frame.invalid_pixels,
                        "pixel_count": frame.width * frame.height,
                    },
                    "heatmap": heatmap,
                    "pixels": heatmap,
                    "min_c": round(frame.min_c, 2),
                    "max_c": round(frame.max_c, 2),
                    "avg_c": round(frame.avg_c, 2),
                    "valid_pixels": frame.valid_pixels,
                    "invalid_pixels": frame.invalid_pixels,
                    "frame_age_s": frame_age_s,
                }
                try:
                    self.db.log_thermal_reading(ts, True, thermal["frame"], sensor_status)
                except Exception:
                    pass
            else:
                # Keep last valid thermal frame visible during transient issues or disconnects.
                # Only clear if we never had a valid frame.
                if prev_thermal.get("available") and prev_thermal.get("heatmap"):
                    detection = detect_human_presence(self.sensor.last_frame) if self.sensor.last_frame else (prev_state.get("detection") or detect_human_presence(None))
                    thermal = dict(prev_thermal)
                    thermal["stale"] = True
                    thermal["connected"] = bool(sensor_status.get("connected"))
                    prev_ts = ((thermal.get("frame") or {}).get("timestamp"))
                    if isinstance(prev_ts, (int, float)):
                        thermal["frame_age_s"] = round(max(0.0, ts - float(prev_ts)), 3)
                        if isinstance(thermal.get("frame"), dict):
                            thermal["frame"]["age_s"] = thermal["frame_age_s"]
                else:
                    detection = detect_human_presence(None)
                    thermal = {
                        "available": False,
                        "stale": False,
                        "sensor": "AMG8833",
                        "address": "0x69",
                        "resolution": "8x8",
                        "connected": bool(sensor_status.get("connected")),
                        "unit": "C",
                        "timestamp": None,
                        "timestamp_iso": None,
                        "frame": None,
                        "heatmap": None,
                        "pixels": None,
                        "min_c": None,
                        "max_c": None,
                        "avg_c": None,
                        "valid_pixels": None,
                        "invalid_pixels": None,
                        "frame_age_s": None,
                    }
                try:
                    self.db.log_thermal_reading(ts, bool(thermal.get("available") and sensor_status.get("connected")), thermal.get("frame"), sensor_status)
                except Exception:
                    pass

            # Log detection events at most once every 2s to avoid spam (one-by-one updates).
            if detection.get("available") and detection.get("person_detected"):
                if (ts - self._last_detection_log_ts) >= 2.0:
                    try:
                        det_log = dict(detection)
                        try:
                            from app.services.gps_source import gps_status as _gps_status
                            gs = _gps_status()
                            fix = (gs or {}).get('fix') or {}
                            if (gs or {}).get('fresh') and isinstance(fix.get('lat'), (int,float)) and isinstance(fix.get('lng'), (int,float)):
                                det_log['lat'] = fix.get('lat')
                                det_log['lng'] = fix.get('lng')
                                det_log['altitude_m'] = fix.get('altitude_m')
                                det_log['gps_accuracy_m'] = fix.get('accuracy_m')
                                det_log['gps_satellites'] = fix.get('satellites')
                        except Exception:
                            pass
                        self.db.log_detection_event(ts, det_log)
                        self._last_detection_log_ts = ts
                    except Exception:
                        pass

            # LoRa telemetry transmission (selected, real)
            lora_tx_status = self.lora_tx.status.to_dict()
            now = time.time()
            # Attempt init only occasionally when not initialized to avoid flapping/errors spam
            if not lora_tx_status.get("initialized") and (now - self._last_lora_tx) >= max(LORA_TX_INTERVAL_S, 5.0):
                try:
                    self.lora_tx.init()
                except Exception:
                    pass
                lora_tx_status = self.lora_tx.status.to_dict()
            if (now - self._last_lora_tx) >= LORA_TX_INTERVAL_S:
                payload = self._build_lora_payload(ts, sensor_status, thermal, detection)
                ok, meta = self.lora_tx.send_packet(payload)
                lora_tx_status = self.lora_tx.status.to_dict()
                try:
                    self.db.log_lora_transmission(meta.get("timestamp", now), meta.get("seq"), ok, meta.get("bytes", 0), payload, meta)
                except Exception:
                    pass
                self._last_lora_tx = now

            try:
                if (now - self._last_detection_publish_ts) >= 2.0 or not hasattr(self, "_cached_recent_detections"):
                    recent = self.db.recent_detections(limit=20)
                    self._cached_recent_detections = recent
                    self._last_detection_publish_ts = now
                else:
                    recent = self._cached_recent_detections
            except Exception:
                recent = getattr(self, "_cached_recent_detections", [])

            wifi_status = self._get_stable_wifi_status()
            try:
                network_status = self._get_network_status()
            except Exception as e:
                network_status = {
                    "hotspot_ssid": HOTSPOT_SSID,
                    "hotspot_ip": HOTSPOT_IP,
                    "dashboard_url": f"http://{HOTSPOT_IP}:5000",
                    "internet_required": False,
                    "network_health": "unknown",
                    "error": str(e),
                }
            try:
                from app.services.gps_source import gps_status as _gps_status
                gps = _gps_status()
            except Exception:
                gps = {"state": "GPS DISCONNECTED", "fresh": False, "fix": None, "reason": "gps_status_error"}
            state = {
                "type": "system_state",
                "timestamp": ts,
                "device": {"id": DEVICE_ID, "name": DEVICE_NAME},
                "network": network_status,
                "wifi": wifi_status,
                "sensor": sensor_status,
                "thermal": thermal,
                "detection": detection,
                "gps": gps,
                "lora": {
                    "transmitter": lora_tx_status,
                    "receiver": self.lora_rx.status.to_dict(),
                },
                "host": self._get_host_stats(),
                "recent_detections": recent,
            }

            with self._lock:
                self._state = state
            self._publish(state)
            self._stop.wait(interval)

    def _get_client_ip_for_station(self, iface: str | None, station_mac: str | None) -> str | None:
        """Best-effort lookup of a connected client's IP from local DHCP lease info.

        Only used for verified AP clients. Returns None if unavailable (never fabricated).
        """
        if not station_mac:
            return None
        mac = station_mac.strip().lower()
        try:
            import glob
            lease_paths = [
                "/var/lib/misc/dnsmasq.leases",
                "/var/lib/NetworkManager/dnsmasq-*.leases",
                "/var/lib/NetworkManager/dnsmasq-shared.leases",
                "/run/NetworkManager/dnsmasq-*.leases",
            ]
            for pattern in lease_paths:
                for path in glob.glob(pattern):
                    try:
                        with open(path, "r", encoding="utf-8", errors="ignore") as f:
                            for line in f:
                                parts = line.strip().split()
                                # dnsmasq: <expiry> <mac> <ip> <hostname> <clientid>
                                if len(parts) >= 3 and parts[1].lower() == mac:
                                    ip = parts[2]
                                    if ip and ip.count(".") == 3:
                                        return ip
                    except Exception:
                        continue
            # NetworkManager device-specific lease files (best-effort)
            if iface:
                for pattern in [f"/var/lib/NetworkManager/internal-*-{iface}.lease", f"/var/lib/NetworkManager/*{iface}*.lease"]:
                    for path in glob.glob(pattern):
                        try:
                            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                                txt = f.read()
                            # very rough parse
                            m = re.search(r"ADDRESS=(\d+\.\d+\.\d+\.\d+)", txt)
                            if m:
                                return m.group(1)
                        except Exception:
                            continue
        except Exception:
            return None
        return None

    def _probe_wifi_status(self) -> tuple[dict[str, Any], bool]:
        """Raw Wi-Fi/AP probe. Returns (status, reliable).

        Detects whether this device is hosting the AERIS hotspot (RPi hotspot mode)
        or running without hosting it (development/client mode). In hotspot mode,
        "connected" means an actual Wi-Fi client is associated to the AP (verified
        via station/client info when available). In development mode, status remains
        "connecting" while waiting for a real AERIS client connection to the hosted AP.

        Connection display fields (ssid/ip/signal) are exposed ONLY for a verified
        connected AERIS hotspot client; otherwise they are null.
        """
        now = time.time()
        status: dict[str, Any] = {
            "name": "AERIS Local Wi-Fi",
            "active": False,
            "state": "unknown",  # active | inactive | connecting | unknown | not_tested
            "target_ssid": HOTSPOT_SSID,
            "target_ip": HOTSPOT_IP,
            "ssid": None,
            "ip": None,
            "interface": None,
            "mode": None,
            "details": None,
            "connected_clients": None,
            "clients_count_available": False,
            "signal_percent": None,
            "signal_dbm": None,
            "last_checked_ts": now,
            "stale": False,
            "wifi_interface_state": "unknown",  # up | down | unknown
            "ap_state": "inactive",  # active | inactive | unknown
            "laptop_connection_state": "unknown",  # connected | not_connected | unknown
            "operation_mode": "development",  # development | hotspot
            "hosting_ap": False,
            "verified": False,
        }

        try:
            if not shutil.which("nmcli") and not shutil.which("iw"):
                status["state"] = "not_tested"
                status["ap_state"] = "inactive"
                status["operation_mode"] = "development"
                status["details"] = "Development mode: Wi-Fi status tools (nmcli/iw) not available; cannot detect AERIS hotspot/clients"
                return status, True

            nmcli_ok = False
            iw_ok = False
            had_wifi_device = False
            wifi_devs: list[dict[str, str]] = []

            if shutil.which("nmcli"):
                code, out, _ = _run_cmd(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev", "status"])
                if code == 0:
                    nmcli_ok = True
                    for line in out.splitlines():
                        parts = line.split(":")
                        if len(parts) >= 4 and parts[1] == "wifi":
                            had_wifi_device = True
                            wifi_devs.append({
                                "device": parts[0],
                                "state": parts[2],
                                "connection": parts[3] if len(parts) == 4 else ":".join(parts[3:]),
                            })

            # Collect iw interface info (authoritative for AP/managed type and SSID)
            iw_blocks: list[dict[str, Any]] = []
            if shutil.which("iw"):
                code, out, _ = _run_cmd(["iw", "dev"])
                if code == 0 and out:
                    iw_ok = True
                    cur_if = None
                    cur_type = None
                    cur_ssid = None
                    for line in out.splitlines():
                        raw = line.rstrip()
                        m = re.match(r"\s*Interface\s+(\S+)", raw)
                        if m:
                            if cur_if:
                                iw_blocks.append({"interface": cur_if, "type": cur_type, "ssid": cur_ssid})
                            cur_if = m.group(1); cur_type = None; cur_ssid = None
                            continue
                        if re.match(r"\s*Unnamed/non-netdev interface", raw):
                            if cur_if:
                                iw_blocks.append({"interface": cur_if, "type": cur_type, "ssid": cur_ssid})
                            cur_if = None; cur_type = None; cur_ssid = None
                            continue
                        m = re.match(r"\s*type\s+(\S+)", raw)
                        if m and cur_if:
                            cur_type = m.group(1)
                        m = re.match(r"\s*ssid\s+(.+)", raw)
                        if m and cur_if:
                            cur_ssid = m.group(1).strip()
                    if cur_if:
                        iw_blocks.append({"interface": cur_if, "type": cur_type, "ssid": cur_ssid})
                elif not nmcli_ok:
                    iw_ok = False

            # Pick best interface context: prefer AERIS AP-hosting interface, else first wifi device
            ap_blk = None
            for b in iw_blocks:
                b_ssid = (b.get("ssid") or "").lower()
                if b.get("type") == "AP" or (HOTSPOT_SSID.lower() and HOTSPOT_SSID.lower() in b_ssid):
                    ap_blk = b
                    break

            chosen_dev = None
            if ap_blk:
                for d in wifi_devs:
                    if d.get("device") == ap_blk.get("interface"):
                        chosen_dev = d
                        break
            if chosen_dev is None and wifi_devs:
                for d in wifi_devs:
                    conn = (d.get("connection") or "").lower()
                    if HOTSPOT_SSID.lower() in conn or "hotspot" in conn or conn.endswith("ap") or " ap" in f" {conn} ":
                        chosen_dev = d
                        break
                if chosen_dev is None:
                    for d in wifi_devs:
                        if "connected" in (d.get("state") or "").lower():
                            chosen_dev = d
                            break
                if chosen_dev is None:
                    chosen_dev = wifi_devs[0]

            iface = (ap_blk or {}).get("interface") or (chosen_dev or {}).get("device")
            if iface:
                status["interface"] = iface
            conn_name = (chosen_dev or {}).get("connection")
            dev_state = ((chosen_dev or {}).get("state") or "").lower()

            # Interface up/down
            if iface:
                lcode, lout, _ = _run_cmd(["ip", "-o", "link", "show", "dev", iface])
                if lcode == 0 and lout:
                    flags = ""
                    if "<" in lout and ">" in lout:
                        flags = lout.split("<", 1)[1].split(">", 1)[0]
                    status["wifi_interface_state"] = "up" if ("UP" in flags or "state UP" in lout) else "down"
                else:
                    status["wifi_interface_state"] = "unknown"
            elif nmcli_ok and not had_wifi_device:
                status["wifi_interface_state"] = "down"

            # Resolve SSID/mode from nmcli connection when available (internal context only)
            ap_ssid = None
            if iface and conn_name and conn_name not in ("--", ""):
                ccode, cout, _ = _run_cmd(["nmcli", "-t", "-f", "802-11-wireless.mode,802-11-wireless.ssid", "con", "show", conn_name])
                if ccode == 0 and cout:
                    for line in cout.splitlines():
                        if ":" not in line:
                            continue
                        k, v = line.split(":", 1)
                        if k.endswith("mode"):
                            status["mode"] = (v or "").strip() or None
                        if k.endswith("ssid"):
                            ap_ssid = (v or conn_name).strip() or conn_name
                if ap_ssid is None:
                    ap_ssid = conn_name

            # Apply iw block info for selected interface
            sel_blk = None
            if iface:
                for b in iw_blocks:
                    if b.get("interface") == iface:
                        sel_blk = b
                        break
            if sel_blk is None and ap_blk:
                sel_blk = ap_blk
            if sel_blk:
                if sel_blk.get("ssid"):
                    ap_ssid = sel_blk.get("ssid")
                if sel_blk.get("type"):
                    status["mode"] = "ap" if sel_blk.get("type") == "AP" else str(sel_blk.get("type")).lower()

            # Determine if this device is hosting the AERIS AP (hotspot mode)
            ssid_l = (ap_ssid or "").lower()
            is_target_ssid = bool(HOTSPOT_SSID and HOTSPOT_SSID.lower() == ssid_l)
            is_ap_type = (status.get("mode") == "ap") or ((sel_blk or {}).get("type") == "AP")
            ap_hosting = bool(is_ap_type and (is_target_ssid or HOTSPOT_SSID.lower() in ssid_l or "hotspot" in (conn_name or "").lower()))
            if not ap_hosting and dev_state.startswith("connected") and ("hotspot" in (conn_name or "").lower() or (status.get("mode") == "ap" and is_target_ssid)):
                ap_hosting = True

            status["hosting_ap"] = ap_hosting
            status["operation_mode"] = "hotspot" if ap_hosting else "development"
            status["ap_state"] = "active" if ap_hosting and status.get("wifi_interface_state") != "down" else "inactive"

            # Detect actual connected clients when hosting AP
            client_count: int | None = None
            clients_reliable = False
            client_signal_dbm: int | None = None
            station_mac: str | None = None
            if ap_hosting and iface and shutil.which("iw") and status.get("wifi_interface_state") == "up":
                ccode, cout, _ = _run_cmd(["iw", "dev", iface, "station", "dump"])
                if ccode == 0:
                    stations = 0
                    for line in cout.splitlines():
                        ls = line.strip()
                        if line.startswith("Station "):
                            stations += 1
                            if station_mac is None:
                                station_mac = line.split("Station ", 1)[1].strip()
                        if ls.startswith("signal:") and client_signal_dbm is None:
                            try:
                                client_signal_dbm = int(float(ls.split()[1]))
                            except Exception:
                                pass
                    client_count = stations
                    clients_reliable = True
                    status["clients_count_available"] = True
                    status["connected_clients"] = stations
                    status["laptop_connection_state"] = "connected" if stations > 0 else "not_connected"
                else:
                    status["clients_count_available"] = False
                    status["laptop_connection_state"] = "unknown"

            if ap_hosting:
                ap_name = ap_ssid or HOTSPOT_SSID
                if dev_state in ("connecting", "activating") or status.get("wifi_interface_state") == "down":
                    status["state"] = "connecting"
                    status["active"] = False
                    status["details"] = f"Hotspot mode: starting AERIS access point ({ap_name})..."
                elif client_count is not None and client_count > 0:
                    # Verified actual client connected to AERIS hotspot
                    status["state"] = "active"
                    status["active"] = True
                    status["details"] = f"Hotspot mode: client connected to {ap_name}"
                    status["ssid"] = ap_name
                    status["ip"] = self._get_client_ip_for_station(iface, station_mac)  # actual client IP if available
                    status["signal_dbm"] = client_signal_dbm
                elif clients_reliable:
                    status["state"] = "connecting"
                    status["active"] = False
                    status["details"] = f"Hotspot mode: waiting for a laptop/client to connect to {ap_name}"
                else:
                    status["state"] = "connecting"
                    status["active"] = False
                    status["details"] = f"Hotspot mode: AERIS access point active, verifying client connection..."
                # When no verified client connected, do not expose AP/gateway/local network info as client info
                if not (client_count is not None and client_count > 0):
                    status["ssid"] = None
                    status["ip"] = None
                    status["signal_dbm"] = None
                    status["signal_percent"] = None
            else:
                # Development/client mode (e.g. running on laptop now): never report Connected or local network info
                status["operation_mode"] = "development"
                status["ap_state"] = "inactive"
                status["active"] = False
                status["clients_count_available"] = False
                status["connected_clients"] = None
                status["laptop_connection_state"] = "unknown"
                status["state"] = "connecting"
                status["ssid"] = None
                status["ip"] = None
                status["signal_dbm"] = None
                status["signal_percent"] = None
                if nmcli_ok or iw_ok:
                    status["details"] = "Development mode: waiting for actual AERIS client/hotspot connection"
                else:
                    status["details"] = "Development mode: waiting for actual AERIS client/hotspot connection"

            reliable = nmcli_ok or iw_ok
            return status, reliable
        except Exception as e:
            status["details"] = f"Wi-Fi status check error: {e}"
            status["state"] = "unknown"
            status["ap_state"] = "unknown"
            status["wifi_interface_state"] = "unknown"
            status["operation_mode"] = "development"
            status["ssid"] = None
            status["ip"] = None
            status["signal_dbm"] = None
            status["signal_percent"] = None
            return status, False

    def _get_stable_wifi_status(self) -> dict[str, Any]:
        """Return a stability-filtered Wi-Fi/AP status.

        - Development mode (not hosting AERIS AP): stays "connecting" while waiting
          for an actual AERIS hotspot/client context; never reports Connected due to
          a local/client Wi-Fi connection. Clearly marked as development mode.
        - Hotspot mode (hosting AERIS AP): "connecting" while AP is up but waiting
          for an actual connected client; "active/connected" only when client(s)
          are actually detected. Client presence transitions require consecutive
          reliable checks to avoid flapping.
        - Temporary unreliable checks keep the last verified state but mark it
          stale/unverified (never reported as currently verified).
        """
        now = time.time()
        probe, reliable = self._probe_wifi_status()
        probe["last_checked_ts"] = now

        # First observation
        if self._wifi_verified is None:
            if reliable:
                probe["verified"] = True
                # initialize streaks based on initial observed state
                if probe.get("operation_mode") == "hotspot":
                    if probe.get("state") == "active":
                        self._wifi_ap_ok_streak = self.WIFI_STABLE_CHECKS
                        self._wifi_ap_fail_streak = 0
                    elif probe.get("state") == "connecting":
                        self._wifi_ap_ok_streak = 0
                        self._wifi_ap_fail_streak = 0
                    else:
                        self._wifi_ap_ok_streak = 0
                        self._wifi_ap_fail_streak = self.WIFI_STABLE_CHECKS
                else:
                    self._wifi_ap_ok_streak = 0
                    self._wifi_ap_fail_streak = 0
                self._wifi_verified = dict(probe)
                self._wifi_cache = self._wifi_verified
                self._wifi_cache_ts = now
                return dict(probe)
            # unreliable and no history
            probe["stale"] = True
            probe["verified"] = False
            return probe

        verified = dict(self._wifi_verified)

        # Unreliable/temporary check failure: keep last verified state, do not claim current verification
        if not reliable:
            out = dict(verified)
            out["last_checked_ts"] = now
            out["stale"] = True
            out["verified"] = False
            out["details"] = (verified.get("details") or "Wi-Fi status unavailable") + " (last verified state; current check unavailable)"
            out["target_ssid"] = HOTSPOT_SSID
            out["target_ip"] = HOTSPOT_IP
            return out

        op_mode = probe.get("operation_mode", "development")

        # Development mode: stable "connecting" while waiting for actual AERIS hotspot/client context.
        # Never falsely report Connected due to an active local/client Wi-Fi interface.
        # Do not display detected/local network SSID/IP or gateway as client info.
        if op_mode == "development":
            self._wifi_ap_ok_streak = 0
            self._wifi_ap_fail_streak = 0
            out = dict(probe)
            out["operation_mode"] = "development"
            out["hosting_ap"] = False
            out["ap_state"] = "inactive"
            out["active"] = False
            out["state"] = "connecting" if probe.get("state") != "not_tested" else "not_tested"
            out["verified"] = True
            out["stale"] = False
            out["target_ssid"] = HOTSPOT_SSID
            out["target_ip"] = HOTSPOT_IP
            out["ssid"] = None
            out["ip"] = None
            out["signal_dbm"] = None
            out["signal_percent"] = None
            out["laptop_connection_state"] = "unknown"
            out["connected_clients"] = None
            out["clients_count_available"] = False
            self._wifi_verified = dict(out)
            self._wifi_cache = out
            self._wifi_cache_ts = now
            return out

        # Hotspot mode: require consecutive reliable checks for client connected/disconnected transitions
        probe_state = probe.get("state")
        if probe_state == "active" and probe.get("laptop_connection_state") == "connected":
            self._wifi_ap_ok_streak += 1
            self._wifi_ap_fail_streak = 0
        elif probe_state in ("connecting", "inactive") and probe.get("laptop_connection_state") in ("not_connected", "unknown", None):
            self._wifi_ap_fail_streak += 1
            self._wifi_ap_ok_streak = 0
        else:
            # ambiguous observation; don't force a flip
            # decay opposite streak softly by not incrementing, but keep some inertia
            pass

        out = dict(probe)
        out["operation_mode"] = "hotspot"
        out["hosting_ap"] = True
        out["stale"] = False
        out["target_ssid"] = HOTSPOT_SSID
        out["target_ip"] = HOTSPOT_IP

        verified_state = verified.get("state")
        # Transition to Connected only after consecutive verified observations of an actual client
        if self._wifi_ap_ok_streak >= self.WIFI_STABLE_CHECKS:
            out["state"] = "active"
            out["active"] = True
            out["ap_state"] = "active"
            out["verified"] = True
        # Transition away from Connected only after consecutive verified observations without a client / not active
        elif self._wifi_ap_fail_streak >= self.WIFI_STABLE_CHECKS:
            # AP hosting but waiting for client -> Connecting (stable)
            out["state"] = "connecting" if probe.get("ap_state") == "active" or probe.get("hosting_ap") else "inactive"
            out["active"] = False
            out["ap_state"] = "active" if probe.get("ap_state") == "active" or probe.get("hosting_ap") else "inactive"
            out["verified"] = True
        else:
            # In-between: keep last verified state to avoid flapping
            if verified.get("operation_mode") == "hotspot" and verified_state in ("active", "connecting", "inactive"):
                out["state"] = verified_state
                out["active"] = bool(verified_state == "active")
                out["ap_state"] = verified.get("ap_state", out.get("ap_state", "active"))
                out["verified"] = True
                # refresh live details/metrics from probe where available
                if probe.get("details"):
                    out["details"] = probe.get("details")
            else:
                out["state"] = "connecting"
                out["active"] = False
                out["verified"] = True

        # Preserve interface context only; never carry over unrelated/local/AP-gateway/client info when not connected
        if not out.get("interface") and verified.get("interface"):
            out["interface"] = verified.get("interface")
        if not out.get("mode") and verified.get("mode"):
            out["mode"] = verified.get("mode")
        if out.get("wifi_interface_state") == "unknown" and verified.get("wifi_interface_state") in ("up", "down"):
            out["wifi_interface_state"] = verified.get("wifi_interface_state")

        # Only expose SSID/IP/signal for a verified connected AERIS hotspot client
        if not (out.get("state") == "active" and out.get("operation_mode") == "hotspot" and out.get("laptop_connection_state") == "connected"):
            out["ssid"] = None
            out["ip"] = None
            out["signal_dbm"] = None
            out["signal_percent"] = None
        else:
            # Connected: ensure SSID is AERIS hotspot; keep client IP/signal only if actually known
            if not out.get("ssid"):
                out["ssid"] = HOTSPOT_SSID
            # Do not use Pi gateway IP as laptop client IP; leave null if unavailable
            if out.get("ip") == HOTSPOT_IP:
                out["ip"] = None

        self._wifi_verified = dict(out)
        self._wifi_cache = out
        self._wifi_cache_ts = now
        return out

    # ---- Wi-Fi failover / AERIS network management ----

    def _wifi_iface_snapshot(self, iface: str) -> dict[str, Any]:
        """Best-effort snapshot of a Wi-Fi interface for failover decisions."""
        snap: dict[str, Any] = {
            "interface": iface,
            "exists": False,
            "up": False,
            "connected": False,
            "ssid": None,
            "signal_dbm": None,
            "band": None,
            "ipv4": None,
            "state": "unknown",
            "reason": "not_checked",
        }
        if not iface:
            snap["reason"] = "missing_interface"
            return snap
        try:
            code, out, _ = _run_cmd(["ip", "-br", "link", "show", "dev", iface])
            if code != 0 or not out.strip():
                snap["reason"] = "interface_missing"
                return snap
            snap["exists"] = True
            flags = out.splitlines()[0]
            snap["up"] = "UP" in flags or ",UP" in flags or "<UP" in flags
            if not snap["up"]:
                snap["state"] = "down"
                snap["reason"] = "down"
                return snap

            # IP
            c2, out2, _ = _run_cmd(["ip", "-4", "-br", "addr", "show", "dev", iface])
            if c2 == 0 and out2.strip():
                parts = out2.splitlines()[0].split()
                if len(parts) >= 3:
                    snap["ipv4"] = parts[2].split("/")[0]

            # nmcli state
            c3, out3, _ = _run_cmd(["nmcli", "-t", "-f", "DEVICE,STATE,CONNECTION", "dev", "status"])
            conn_name = None
            if c3 == 0:
                for line in out3.splitlines():
                    p = line.split(":")
                    if p and p[0] == iface:
                        dev_state = p[2] if len(p) > 2 else ""
                        conn_name = p[3] if len(p) > 3 else (":".join(p[3:]) if len(p) > 3 else None)
                        snap["connected"] = "connected" in dev_state.lower()
                        snap["state"] = "connected" if snap["connected"] else dev_state.lower() or "disconnected"
                        break

            # iw info for ssid/band/freq
            c4, out4, _ = _run_cmd(["iw", "dev", iface, "info"])
            if c4 == 0 and out4:
                m = re.search(r"ssid\s+(.+)", out4)
                if m:
                    snap["ssid"] = m.group(1).strip()
                m = re.search(r"channel\s+\d+\s+\((\d+)\s+MHz\)", out4)
                if m:
                    freq = int(m.group(1))
                    snap["band"] = "5ghz" if freq > 4000 else "2.4ghz"
                if "type AP" in out4:
                    snap["connected"] = True if snap["up"] else snap["connected"]
                    snap["state"] = "ap" if snap["up"] else snap["state"]

            if snap["connected"]:
                snap["reason"] = "connected"
            elif snap["up"]:
                snap["reason"] = "disconnected"
            return snap
        except Exception as e:
            snap["reason"] = f"error:{e}"
            return snap

    def _evaluate_wifi_failover(self, now: float) -> dict[str, Any]:
        """Evaluate/select primary vs backup Wi-Fi interface.

        Contract used by tests and by runtime monitoring. It only makes system
        changes when explicitly allowed and when safe; tests patch snapshots and
        expect deterministic state transitions.
        """
        mod = sys.modules[__name__]
        cfg_enabled = bool(getattr(mod, "WIFI_FAILOVER_ENABLED", WIFI_FAILOVER_ENABLED))
        primary = str(getattr(mod, "WIFI_PRIMARY_IFACE", WIFI_PRIMARY_IFACE) or "")
        backup = str(getattr(mod, "WIFI_BACKUP_IFACE", WIFI_BACKUP_IFACE) or "")
        hyst = int(getattr(mod, "WIFI_FAILOVER_HYSTERESIS", WIFI_FAILOVER_HYSTERESIS))
        rec = int(getattr(mod, "WIFI_FAILOVER_RECOVERY_CHECKS", WIFI_FAILOVER_RECOVERY_CHECKS))
        backoff = float(getattr(mod, "WIFI_RECONNECT_BACKOFF_S", WIFI_RECONNECT_BACKOFF_S))
        max_backoff = float(getattr(mod, "WIFI_FAILOVER_MAX_BACKOFF_S", WIFI_FAILOVER_MAX_BACKOFF_S))
        allow_changes = bool(getattr(mod, "WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES", WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES))

        st = self._wifi_failover
        st["system_changes_applied"] = False

        if not cfg_enabled:
            st.update({
                "active_interface": primary or None,
                "failover_state": "disabled",
                "failover_reason": "disabled_by_config",
                "backoff_until_ts": 0.0,
            })
            return dict(st)

        # utilities check
        if platform.system() == "Linux":
            if not (shutil.which("nmcli") or shutil.which("iw") or shutil.which("ip")):
                st.update({
                    "active_interface": primary or None,
                    "failover_state": "unavailable",
                    "failover_reason": "network_utilities_unavailable",
                })
                return dict(st)
        else:
            # non-linux: only utilities we rely on in tests are patched; treat missing as unavailable
            if not (shutil.which("nmcli") or shutil.which("iw") or shutil.which("ip")):
                st.update({
                    "active_interface": primary or None,
                    "failover_state": "unavailable",
                    "failover_reason": "network_utilities_unavailable",
                })
                return dict(st)

        if not primary and not backup:
            st.update({"active_interface": None, "failover_state": "unconfigured", "failover_reason": "no_interfaces_configured"})
            return dict(st)
        if not primary or not backup:
            st.update({"active_interface": primary or backup or None, "failover_state": "unconfigured", "failover_reason": "missing_interface_config"})
            return dict(st)

        p = self._wifi_iface_snapshot(primary)
        b = self._wifi_iface_snapshot(backup)
        p_ok = bool(p.get("exists") and p.get("up") and p.get("connected"))
        b_ok = bool(b.get("exists") and b.get("up") and b.get("connected"))

        # initialize active
        if st.get("active_interface") not in (primary, backup):
            st["active_interface"] = primary if p_ok or not b_ok else backup

        active = st.get("active_interface")

        # update streaks
        st["primary_healthy_checks"] = st.get("primary_healthy_checks", 0) + 1 if p_ok else 0
        st["primary_unhealthy_checks"] = st.get("primary_unhealthy_checks", 0) + 1 if not p_ok else 0
        st["backup_healthy_checks"] = st.get("backup_healthy_checks", 0) + 1 if b_ok else 0
        st["backup_unhealthy_checks"] = st.get("backup_unhealthy_checks", 0) + 1 if not b_ok else 0

        # backoff gate
        if now < float(st.get("backoff_until_ts") or 0.0):
            st["failover_state"] = "degraded" if active == primary and not p_ok else st.get("failover_state", "degraded")
            st["failover_reason"] = "backoff_wait"
            st["active_interface"] = active
            return dict(st)

        def _maybe_apply(target_iface: str) -> bool:
            # System changes are opt-in and never performed by tests' default path.
            if not allow_changes:
                return False
            if platform.system() != "Linux":
                return False
            # Safety: never manipulate interfaces if we cannot confirm nmcli.
            if not shutil.which("nmcli"):
                return False
            # Only attempt a gentle reconnect on target; do not bring others down here.
            try:
                _run_cmd(["nmcli", "dev", "connect", target_iface], timeout=5.0)
                st["system_changes_applied"] = True
                return True
            except Exception:
                return False

        # Failover: primary -> backup
        if active == primary:
            if p_ok:
                st["failover_state"] = "primary_active"
                st["failover_reason"] = "primary_healthy"
                st["backoff_until_ts"] = 0.0
                st["backoff_s"] = 0.0
            elif st["primary_unhealthy_checks"] >= max(1, hyst) and b_ok:
                st["active_interface"] = backup
                st["failover_state"] = "backup_active"
                st["failover_reason"] = "primary_unhealthy_backup_healthy"
                st["last_switch_ts"] = now
                st["backoff_until_ts"] = 0.0
                st["backoff_s"] = 0.0
                _maybe_apply(backup)
            else:
                st["failover_state"] = "degraded"
                st["failover_reason"] = "primary_unhealthy_no_backup" if not b_ok else "primary_unhealthy_waiting"
                # backoff when no backup available
                if not b_ok:
                    prev = float(st.get("backoff_s") or 0.0)
                    nxt = backoff if prev <= 0 else min(max_backoff, prev * 2)
                    st["backoff_s"] = nxt
                    st["backoff_until_ts"] = now + nxt
                _maybe_apply(primary)
            return dict(st)

        # Active backup: recover to primary when stable
        if active == backup:
            if b_ok and not (st["primary_healthy_checks"] >= max(1, rec)):
                st["failover_state"] = "backup_active"
                st["failover_reason"] = "backup_active_primary_not_recovered" if p_ok else "backup_active_primary_unhealthy"
            if st["primary_healthy_checks"] >= max(1, rec):
                st["active_interface"] = primary
                st["failover_state"] = "primary_active"
                st["failover_reason"] = "primary_recovered"
                st["last_switch_ts"] = now
                st["last_recovery_ts"] = now
                st["backoff_until_ts"] = 0.0
                st["backoff_s"] = 0.0
                _maybe_apply(primary)
                return dict(st)
            if not b_ok and p_ok:
                # backup died, primary is ok now (even if not enough recovery checks, prefer primary)
                st["active_interface"] = primary
                st["failover_state"] = "primary_active"
                st["failover_reason"] = "backup_unhealthy_primary_available"
                st["last_switch_ts"] = now
                st["last_recovery_ts"] = now
                _maybe_apply(primary)
                return dict(st)
            if not b_ok and not p_ok:
                st["failover_state"] = "degraded"
                st["failover_reason"] = "all_interfaces_unhealthy"
                prev = float(st.get("backoff_s") or 0.0)
                nxt = backoff if prev <= 0 else min(max_backoff, prev * 2)
                st["backoff_s"] = nxt
                st["backoff_until_ts"] = now + nxt
            return dict(st)

        st["failover_state"] = "unknown"
        st["failover_reason"] = "unexpected_state"
        return dict(st)

    def _get_network_status(self) -> dict[str, Any]:
        """Collect real AERIS network/AP/failover status for dashboard/reporting."""
        now = time.time()
        cache_ttl = float(getattr(sys.modules[__name__], "WIFI_STATUS_CACHE_S", WIFI_STATUS_CACHE_S))
        if self._network_cache and (now - self._network_cache_ts) < cache_ttl:
            return dict(self._network_cache)

        primary = str(getattr(sys.modules[__name__], "WIFI_PRIMARY_IFACE", WIFI_PRIMARY_IFACE) or "wlan1")
        backup = str(getattr(sys.modules[__name__], "WIFI_BACKUP_IFACE", WIFI_BACKUP_IFACE) or "wlan0")

        def _iface_info(iface: str) -> dict[str, Any]:
            info: dict[str, Any] = {
                "interface": iface,
                "exists": False,
                "mac": None,
                "state": "missing",
                "ip4": None,
                "ssid": None,
                "mode": None,
                "band": None,
                "channel": None,
                "freq_mhz": None,
                "width_mhz": None,
                "txpower_dbm": None,
                "driver": None,
                "chipset": None,
                "usb_id": None,
                "is_usb": False,
            }
            if not iface:
                return info
            # link/addr
            c, out, _ = _run_cmd(["ip", "-br", "link", "show", "dev", iface])
            if c == 0 and out.strip():
                info["exists"] = True
                parts = out.splitlines()[0].split()
                if len(parts) >= 3:
                    info["mac"] = parts[2]
                    flags = parts[1] if len(parts) > 1 else ""
                    info["state"] = "up" if "UP" in flags else "down"
            else:
                return info
            c, out, _ = _run_cmd(["ip", "-4", "-br", "addr", "show", "dev", iface])
            if c == 0 and out.strip():
                parts = out.splitlines()[0].split()
                if len(parts) >= 3:
                    info["ip4"] = parts[2]
            # iw info
            c, out, _ = _run_cmd(["iw", "dev", iface, "info"])
            if c == 0 and out:
                m = re.search(r"ssid\s+(.+)", out)
                if m: info["ssid"] = m.group(1).strip()
                m = re.search(r"type\s+(\S+)", out)
                if m: info["mode"] = m.group(1).lower()
                m = re.search(r"channel\s+(\d+)\s+\((\d+)\s+MHz\),\s+width:\s+(\d+)\s+MHz", out)
                if m:
                    info["channel"] = int(m.group(1))
                    info["freq_mhz"] = int(m.group(2))
                    info["width_mhz"] = int(m.group(3))
                    info["band"] = "5ghz" if info["freq_mhz"] > 4000 else "2.4ghz"
                m = re.search(r"txpower\s+([\d.]+)\s+dBm", out)
                if m:
                    try: info["txpower_dbm"] = float(m.group(1))
                    except Exception: pass
            # driver/chipset via ethtool -i
            c, out, _ = _run_cmd(["ethtool", "-i", iface])
            if c == 0 and out:
                for line in out.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        k=k.strip().lower(); v=v.strip()
                        if k == "driver": info["driver"] = v
                        if k == "bus-info": info["bus_info"] = v
            # USB mapping
            try:
                devpath = os.path.realpath(f"/sys/class/net/{iface}/device")
                info["sys_device"] = devpath
                if "/usb" in devpath:
                    info["is_usb"] = True
                    # walk up to find idVendor/idProduct
                    p = devpath
                    for _ in range(8):
                        vidf = os.path.join(p, "idVendor")
                        pidf = os.path.join(p, "idProduct")
                        if os.path.exists(vidf) and os.path.exists(pidf):
                            vid = open(vidf).read().strip()
                            pid = open(pidf).read().strip()
                            info["usb_id"] = f"{vid}:{pid}"
                            # product/manufacturer
                            for namef, key in [("product","usb_product"),("manufacturer","usb_manufacturer")]:
                                fp = os.path.join(p, namef)
                                if os.path.exists(fp):
                                    info[key] = open(fp).read().strip()
                            break
                        p = os.path.dirname(p)
            except Exception:
                pass
            # chipset heuristic
            drv = (info.get("driver") or "").lower()
            usb = (info.get("usb_id") or "").lower()
            prod = (info.get("usb_product") or "").lower()
            if usb == "0e8d:7612" or "mt76x2u" in drv or "7612u" in prod:
                info["chipset"] = info.get("chipset") or "MediaTek MT7612U"
            elif "brcmfmac" in drv:
                info["chipset"] = info.get("chipset") or "Broadcom/Cypress brcmfmac (Raspberry Pi built-in)"
            elif drv:
                info["chipset"] = info.get("chipset") or drv
            return info

        pinfo = _iface_info(primary)
        binfo = _iface_info(backup)

        # AP status from primary (or active AP)
        ap_iface = primary if pinfo.get("exists") else backup
        ap_info = pinfo if ap_iface == primary else binfo
        ap_active = bool(ap_info.get("mode") == "ap" and ap_info.get("state") == "up")
        ap_ssid = ap_info.get("ssid") if ap_active else None

        # connected clients
        clients = None
        clients_available = False
        if ap_active and shutil.which("iw"):
            c, out, _ = _run_cmd(["iw", "dev", ap_iface, "station", "dump"])
            if c == 0:
                clients = len(re.findall(r"^Station\s+", out, flags=re.M))
                clients_available = True

        # failover evaluation (read-only; allow_changes comes from config/module)
        try:
            failover = self._evaluate_wifi_failover(now)
        except Exception as e:
            failover = {"failover_state": "error", "failover_reason": str(e)}

        # gateway
        gw = None
        c, out, _ = _run_cmd(["ip", "-4", "route", "show", "default"])
        if c == 0 and out:
            m = re.search(r"default via (\S+)", out)
            if m: gw = m.group(1)

        # network health
        health = "ok"
        if not pinfo.get("exists"):
            health = "degraded_no_primary"
        if ap_active and pinfo.get("exists"):
            health = "ok"
        elif binfo.get("exists") and binfo.get("mode") == "ap":
            health = "degraded_backup"
        elif not ap_active:
            health = "degraded_no_ap"

        status = {
            "timestamp": now,
            "hotspot_ssid": HOTSPOT_SSID,
            "hotspot_ip": HOTSPOT_IP,
            "subnet_cidr": HOTSPOT_SUBNET_CIDR,
            "dashboard_url": f"http://{HOTSPOT_IP}:5000",
            "internet_required": False,
            "primary_interface": primary,
            "backup_interface": backup,
            "active_ap_interface": ap_iface if ap_active else None,
            "alfa": {
                "detected": bool(pinfo.get("exists")),
                "interface": primary,
                "mac": pinfo.get("mac"),
                "usb_id": pinfo.get("usb_id"),
                "chipset": pinfo.get("chipset"),
                "driver": pinfo.get("driver"),
                "usb_product": pinfo.get("usb_product"),
                "is_usb": pinfo.get("is_usb"),
            },
            "backup": {
                "available": bool(binfo.get("exists")),
                "interface": backup,
                "mac": binfo.get("mac"),
                "chipset": binfo.get("chipset"),
                "driver": binfo.get("driver"),
                "mode": binfo.get("mode"),
                "state": binfo.get("state"),
                "ip4": binfo.get("ip4"),
                "connected_ssid": binfo.get("ssid") if binfo.get("mode") == "managed" else None,
            },
            "ap": {
                "active": ap_active,
                "ssid": ap_ssid or HOTSPOT_SSID,
                "interface": ap_iface if ap_active else None,
                "band": ap_info.get("band") if ap_active else None,
                "channel": ap_info.get("channel") if ap_active else None,
                "freq_mhz": ap_info.get("freq_mhz") if ap_active else None,
                "width_mhz": ap_info.get("width_mhz") if ap_active else None,
                "gateway_ip": HOTSPOT_IP,
                "subnet_cidr": HOTSPOT_SUBNET_CIDR,
                "dhcp_enabled": ap_active,  # NM shared provides DHCP
                "clients_connected": clients,
                "clients_count_available": clients_available,
            },
            "gateway": gw,
            "network_health": health,
            "failover": failover,
            "last_successful_recovery": failover.get("last_recovery_ts"),
        }

        self._network_cache = status
        self._network_cache_ts = now
        return dict(status)

    def _build_lora_payload(self, ts: float, sensor_status: dict, thermal: dict, detection: dict) -> dict[str, Any]:
        # Selected telemetry only (no continuous thermal image over LoRa)
        payload: dict[str, Any] = {
            "device": DEVICE_ID,
            "ts": round(ts, 3),
            "sensor_connected": bool(sensor_status.get("connected")),
            "detection": bool(detection.get("person_detected")),
            "detection_type": detection.get("detection_type"),
            "confidence": detection.get("confidence"),
            "status": "ok" if sensor_status.get("connected") else "sensor_disconnected",
        }
        if thermal.get("available"):
            payload["temp"] = {
                "min": thermal.get("min_c"),
                "max": thermal.get("max_c"),
                "avg": thermal.get("avg_c"),
            }
        if sensor_status.get("error"):
            payload["sensor_error"] = str(sensor_status.get("error"))[:80]
        return payload
