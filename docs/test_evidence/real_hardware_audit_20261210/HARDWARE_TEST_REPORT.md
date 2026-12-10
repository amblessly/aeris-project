# AERIS Hardware-by-Hardware Deep Testing Report

**Audit ID:** real_hardware_audit_20261210  
**Date/Time:** 2026-12-10 20:12:34+08:00 (Asia/Manila)  
**Tester:** OpenCode agent (automated evidence collection)  
**Repo:** /home/piaeris/Documents/aeris-project (commit f033d08, main)

## Safety/Scope Notes
- Tests were read-only/observational where possible. No destructive commands were run.
- No credentials were exposed. No fake data was generated.
- LoRa RF transmission was already being performed by the running service; no new RF configuration was changed.
- GPS outdoor fix test not performed (indoor environment / no controlled sky-view move during audit).

## 1) Raspberry Pi 5

| Field | Result |
|---|---|
| Model/CPU | ARM Cortex-A76 (4 cores), aarch64 |
| OS | Debian GNU/Linux 13 (trixie) |
| Kernel | 6.18.65+rpt-rpi-2712 #1 SMP PREEMPT Debian 1:6.18.65-1+rpt1 (2026-11-27) |
| RAM | 4.0Gi total (1.9Gi used at snapshot) |
| Storage | 58G mmcblk0p2, 24G used, 33G avail (42%) |
| Temp | 85.1'C (`vcgencmd`); 84.8C (API host stats) **HIGH - thermal risk** |
| Uptime | 13 min at snapshot |
| AERIS service | `aeris.service` active/running (enabled), uvicorn on 0.0.0.0:5000 |
| Network monitor | `aeris-network-monitor.service` active/running (enabled) |
| Alfa hotplug | `aeris-alfa-hotplug.service` inactive/dead (enabled) |
| Regdom | `aeris-regdom.service` active/exited (enabled) |

**Status:** VERIFIED (with thermal warning).  
**Evidence:** `system_snapshot.txt`, `service_status.txt`, `api_system.json`.

## 2) AMG8833 Adafruit Thermal Camera

| Field | Result |
|---|---|
| I2C bus/device | `/dev/i2c-1` present; `i2cdetect` shows 0x69 |
| Driver (runtime) | Adafruit_AMG88xx |
| Resolution | 8x8 (64 pixels) |
| Live status | connected=true, frames_read=2194, invalid_pixels=0, frame_age_s=0.0 |
| Sample frame (API) | min=17.0C max=22.25C avg=20.02C timestamp=2026-12-10T20:13:34+08:00 |
| DB evidence | `thermal_readings` count=17878; latest rows contain real 8x8 frame JSON |

**Status:** VERIFIED (live real sensor data observed).  
**Not tested:** physical disconnect/reconnect recovery during this audit.  
**Evidence:** `hardware_inspection.txt`, `api_thermal_latest.json`, `api_status.json`, `db_snapshot.json`.

## 3) Human-Detection / AI Detection (Pipeline)

| Field | Result |
|---|---|
| Actual method | Heuristic thermal-region detection (background EMA + delta threshold + connected components), NOT trained ML, NOT biometric human identification |
| Code evidence | `app/sensors/thermal_processing.py`, `app/ai/human_detection.py` |
| Live output | available=true, person_detected=false, detection_type=none, confidence=0.0, background_ready=true, regions=[] |
| Labeled evaluation | NOT performed (no ground-truth labeled dataset collected) |

**Status:** VERIFIED for method/pipeline presence; BLOCKED for defensible accuracy metrics.  
**Evidence:** `api_status.json`, `ai_detection_evaluation.json`, code files.

## 4) LoRa SX1278 / Ra-02 (SX127x)

| Field | Result |
|---|---|
| SPI devices | `/dev/spidev0.0`, `/dev/spidev0.1` present |
| Service-reported init | initialized=true, chipset_version=18 (0x12) |
| Config (reported) | 433.0 MHz, SF7, BW125000, CR4/5, TX power 17 dBm, preamble/sync/CRC as configured |
| TX counters (running service) | packets_sent_ok=382, packets_sent_failed=0, last_tx_ok=true |
| Receiver | not available / not implemented in environment |
| On-air RX/RSSI/SNR/range/latency | NOT MEASURED (no second endpoint) |

**Status:** PARTIALLY VERIFIED (SPI/init/TX counter evidence from running service). BLOCKED for on-air delivery/range/RSSI/SNR/latency.  
**Evidence:** `api_status.json`, `hardware_inspection.txt`.

## 5) Wi-Fi / Alfa USB Adapter

| Field | Result |
|---|---|
| USB detection | `0e8d:7612 MediaTek Inc. MT7612U 802.11a/b/g/n/ac Wireless Adapter` |
| Driver | mt76x2u |
| MAC | 00:c0:ca:bf:80:26 |
| Interface/AP | wlan1 AP mode, SSID `AERIS-GroundStation`, 5180 MHz (ch 36), 20 MHz, txpower 20 dBm |
| Connected clients | 0 (at capture) |
| Backup interface | wlan0 (brcmfmac) connected as managed client to `ZTE_5G_TeamBarcelona` (192.168.1.19/24) |

**Status:** VERIFIED for adapter presence + AP operation. PARTIALLY VERIFIED for networking behavior.  
**Discrepancy:** USB descriptor does not expose "ALFA AWUS036ACM" brand string; docs name should be qualified with actual detected VID/PID/driver.  
**Not tested:** client throughput, reconnect/failover under controlled conditions.  
**Evidence:** `hardware_inspection.txt`, `api_network.json`.

## 6) GPS NEO-6M + ESP32 SuperMini C3

| Field | Result |
|---|---|
| ESP32 USB device | Espressif USB JTAG/serial debug unit (303a:1001), /dev/ttyACM0 |
| Serial NMEA path | connected=true, provider nmea-serial, 9600 baud, sentences_seen=5045, checksum_failures=0, last_sentence_age_s=0.2 |
| GPS module status (from API) | connected=true, status=nmea_active |
| Fix | WAITING FOR GPS FIX, fix=null, has_fix=false, fresh=false |
| Wireless ESP32 bridge | esp32_not_connected / no Wi-Fi reports |

**Status:** PARTIALLY VERIFIED (ESP32 serial bridge + NMEA stream). BLOCKED for satellite fix/accuracy/TTFF (no outdoor fix).  
**Evidence:** `hardware_inspection.txt`, `api_location_local.json`, `api_status.json`, `api_gps_wireless.json`.

## 7) Dashboard & End-to-End Integration

| Field | Result |
|---|---|
| Local API | `/api/status`, `/api/thermal/latest`, `/api/system`, `/api/network`, `/api/detections`, `/api/location/local` responded |
| Real data | Thermal frame from AMG8833, GPS status from serial source, LoRa TX counters from service, Wi-Fi state from system |
| Simulated telemetry | No simulation flag observed in config; code paths use real sensor/GPS/LoRa status objects |
| Offline operation | NOT fully validated (wlan0 had active internet uplink to ZTE_5G_TeamBarcelona) |

**Status:** PARTIALLY VERIFIED.  
**Evidence:** API JSON captures, `code_integrity_scan.txt`, `api_network.json`.

## Blocked/Not-Tested Summary
- AMG8833 physical disconnect/recovery (not tested).
- Labeled human-detection accuracy evaluation (blocked: no ground-truth labels/samples).
- LoRa on-air RX/RSSI/SNR/range/latency (blocked: no second endpoint).
- Wi-Fi client throughput/failover drill (not tested/blocked by setup).
- GPS outdoor fix/TTFF/accuracy (blocked: no fix indoors).
- Full offline-only validation (partially blocked: internet uplink active).
