# AERIS AI/Thermal Detection Accuracy — Physical Test & Validation Report

**Date (system):** 2026-12-10T19:12:19+08:00 (from Raspberry Pi system clock)  
**Host:** raspberrypi (Raspberry Pi 5, aarch64, Linux 6.18.65+rpt-rpi-2712)  
**Operator/agent:** OpenCode agent (automated inspection + live evidence collection)  
**Human test participant:** NONE confirmed/coordinated during this session  
**Workspace:** `/home/piaeris/Documents/aeris-project`  
**Git commit:** `b1233a3 initial commit` (dirty: `firmware/esp32c3-gps/esp32c3-gps.ino`, `firmware/esp32c3-gps/main.py` modified; no detection-source changes observed)

## 1. Scope and Rules Compliance

This run performed **actual hardware/software inspection and live sensor evidence collection** on the connected Raspberry Pi 5 system. No sensor readings were simulated. No fake detection events were generated. No accuracy/latency results were fabricated. No detection algorithm or source code was modified. No services were restarted and no packages were installed.

**Critical limitation:** Controlled ground-truth human-presence/absence/position/distance tests (TC-01–TC-13 as requested) require an **authorized human test participant** and controlled scene labeling. No authorized human participant was coordinated during this session, and the agent cannot visually confirm scene ground truth. Therefore TC-01–TC-10/TC-12–TC-13 are **BLOCKED (not executed)**; TC-11 is **PARTIAL (live consistency observation only, unlabeled)**; TC-14 was **NOT EXECUTED** (field test not safe/possible to run autonomously).

## 2. Actual Hardware & System Inspection (Verified)

| Component | Status | Evidence |
|---|---|---|
| Raspberry Pi 5 | VERIFIED | `system_snapshot.txt` (Linux raspberrypi 6.18.65+rpt-rpi-2712, aarch64) |
| AMG8833 thermal sensor (I2C) | VERIFIED CONNECTED | `/dev/i2c-1` present; `i2cdetect -y 1` shows device at `0x69`; API reports connected/0x69/8x8 |
| AMG8833 driver/library (runtime) | VERIFIED | System Python 3.13.5; `Adafruit_AMG88xx` and `Adafruit_GPIO` import OK (`time_and_env_inspection.txt`) |
| ESP32-C3 SuperMini (GPS bridge firmware present in repo) | REPO/CONFIG PRESENT; PHYSICAL RUNTIME NOT FULLY VERIFIED | Firmware exists (`firmware/esp32c3-gps/`); no live USB serial device evidence captured beyond `/dev/ttyAMA10` system device; no ESP32 GPS ingest validation performed |
| NEO-6M GPS module | NOT VERIFIED LIVE FIX | `/api/status` GPS state not the focus; no serial NMEA fix evidence collected in this run; GPS not required for AMG8833 detection tests |
| SX1278 LoRa module | PARTIALLY VERIFIED (service/config/log presence) | LoRa config present (`.env` has pin overrides: NSS=24 RESET=23 DIO0=18); DB has `lora_transmissions` (45516 rows) indicating historical/logged transmissions; no live RF transmission test performed |
| ALFA AWUS036ACM Wi-Fi adapter | VERIFIED PRESENT/ACTIVE (network role) | `api_status.json`/network shows ALFA detected on wlan1 (MediaTek MT7612U, mt76x2u, 00:c0:ca:bf:80:26) hosting AERIS AP |

**Notes:** Hardware verification focused on AMG8833 per instructions. Other components were checked non-intrusively via system/API/DB evidence; no invasive probing performed.

## 3. Software / Detection Implementation Inspection (Verified)

Source files inspected (hashes recorded in `code_hashes.json`):
- `app/sensors/amg8833.py` — AMG8833 I2C init/read/validation, 8x8 frame, process lock, reconnect/backoff.
- `app/sensors/thermal_processing.py` — per-pixel EMA background, warm-mask heuristic (delta + absolute + bg delta), 4-neighborhood connected components, region stats/confidence, `detection_type="thermal_object"`, note: "not human identification".
- `app/ai/human_detection.py` — wrapper returning `detect_human_presence()` result; unavailable when no frame.
- `app/services/data_manager.py` — polling loop, logs thermal readings each cycle, logs detection events when `person_detected` and >=2s since last detection log; publishes state via WS/API.
- `app/storage/database.py` — SQLite tables `thermal_readings`, `detection_events`, `lora_transmissions`.
- `app/dashboard/routes.py` — `/api/status`, `/api/thermal/latest`, `/api/detections`, WS, dashboard.

**Implementation matches documented heuristic thermal-region detection (not biometric human identification):** YES (code-level confirmation). The system labels detections as `thermal_object` and includes explicit note "General thermal-region detection from real AMG8833 readings; not human identification."

## 4. Pre-Test Hardware/Runtime Validation

| Check | Result | Evidence |
|---|---|---|
| Sensor connected | PASS | `i2cdetect` 0x69; API connected=true |
| Actual temperature frames received | PASS | `api_thermal_latest.json`, `live_frame_samples_12x1s.json` (8x8 real frames) |
| Readings not frozen | PASS | 12 samples over ~12s showed changing timestamps/values (`live_frame_samples_12x1s.json`) |
| Invalid/missing sensor values | PASS (none observed) | `valid_pixels=64`, `invalid_pixels=0` in live samples/status |
| Detection service running | PASS | `aeris.service` active; uvicorn PID 1007 listening on :5000 (`service_status.txt`) |
| Database writable / logging active | PASS | DB counts increased historically; recent detection rows present (`db_snapshot.json`) |
| System time synchronization | OBSERVED / CAUTION | `timedatectl`: NTP synchronized=yes, but system clock is 2026-12-10 (future relative to real-world calendar at time of authoring context) (`time_and_env_inspection.txt`). Timestamps are internally consistent but absolute date should be treated with caution. |
| Software version / git commit / config recorded | PASS | `system_snapshot.txt`, `config_snapshot_sanitized.json`, `code_hashes.json` |

## 5. Live Sensor Evidence (Real Readings)

### 5.1 Live API sample (at inspection)
- Sensor: AMG8833 @ 0x69, 8x8, connected, driver `Adafruit_AMG88xx`, refresh_hz configured 5.0
- Frame: valid 64/64 pixels, no invalid pixels
- Example frame (from `api_thermal_latest.json`): min 15.5°C, max 22.5°C, avg 19.34°C (ambient room-like values)
- Live detection (at capture): `person_detected=true`, `detection_type=thermal_object`, confidence 0.596, 1 region (4 px, max 24.5°C, mean 23.81°C, delta 2.26°C). **Ground truth for this moment was NOT confirmed by a human observer; cannot be classified as TP/FP.**

### 5.2 12 real samples over ~12 seconds (`live_frame_samples_12x1s.json`)
- All samples: connected=true, 8x8, no error, frame_age_s=0.0
- Observed min/max/avg ranges across samples: min 11.0–14.75°C, max 20.25–24.75°C, avg 17.82–20.14°C
- Detection toggled: 11/12 samples reported `person_detected=true` (thermal_object), 1/12 reported `false` (sample #4). **No ground-truth label available.**
- Frame timestamps changed across samples, confirming non-frozen real readings.

### 5.3 DB/log evidence
- `thermal_readings`: 251,272 rows
- `detection_events`: 19,652 rows
- `lora_transmissions`: 45,516 rows
- Recent detections (IDs 19650–19652) occurred during inspection window and contain real frame-derived stats/regions.

### 5.4 Actual poll/log rate (measured from DB)
From last 60 `thermal_readings` rows (`thermal_poll_rate_from_db.json`):
- avg interval: 0.5612 s (~1.782 Hz)
- min interval: 0.3047 s
- max interval: 1.7265 s
- **Finding:** Actual logged loop rate (~1.78 Hz) is lower than configured `AMG8833_POLL_HZ=5.0`. This is an observed performance finding (likely due to per-loop DB/logging/LoRa/network/GPS work).

## 6. TC-01 to TC-14 Execution Status (Honest)

| TC | Test | Status | Trials executed | Notes |
|---|---|---|---:|---|
| TC-01 | Empty-scene baseline (no target) | BLOCKED | 0 | Needs authorized human to confirm empty scene |
| TC-02 | Human presence - near distance | BLOCKED | 0 | Needs authorized human participant |
| TC-03 | Human presence - medium distance | BLOCKED | 0 | Needs authorized human participant |
| TC-04 | Human presence - far distance | BLOCKED | 0 | Needs authorized human participant |
| TC-05 | Human position - center FOV | BLOCKED | 0 | Needs authorized human participant |
| TC-06 | Human position - edge/corner FOV | BLOCKED | 0 | Needs authorized human participant |
| TC-07 | Human entering/leaving/partial FOV | BLOCKED | 0 | Needs authorized human participant |
| TC-08 | Different environmental temperature | BLOCKED | 0 | Needs controlled environment + participant |
| TC-09 | Non-human warm object | BLOCKED | 0 | Needs physical object placement + ground truth |
| TC-10 | Repeated detection trials (same condition) | BLOCKED | 0 | Depends on controlled setup |
| TC-11 | Detection consistency over time | PARTIAL | 12 (unlabeled live samples) | Real live samples collected; no ground-truth label |
| TC-12 | False-positive evaluation | BLOCKED | 0 | Needs confirmed empty/non-human ground truth |
| TC-13 | False-negative evaluation | BLOCKED | 0 | Needs confirmed human-present ground truth |
| TC-14 | Safe field testing | NOT EXECUTED | 0 | Not safe/possible to run autonomously |

## 7. Technical Verification Tests Actually Executed

| ID | Test | Result | Evidence |
|---|---|---|---|
| TV-01 | I2C bus availability | PASS | hardware_inspection.txt |
| TV-02 | AMG8833 address (0x69) | PASS | hardware_inspection.txt, api_thermal_latest.json |
| TV-03 | Sensor connection status | PASS | api_status.json |
| TV-04 | Actual 8x8 frame availability | PASS | api_thermal_latest.json, live_frame_samples_12x1s.json |
| TV-05 | Readings not frozen / valid | PASS | live_frame_samples_12x1s.json, thermal_poll_rate_from_db.json |
| TV-06 | Poll frequency configured vs observed | PARTIAL/FINDING | thermal_poll_rate_from_db.json (config 5Hz, observed ~1.78Hz) |
| TV-07 | Detection processing status | PASS | api_status.json, live_frame_samples_12x1s.json |
| TV-08 | Detection event generation/logging | PASS (mechanism observed) | db_snapshot.json |
| TV-09 | API/dashboard connectivity | PASS | service_status.txt, api_*.json |
| TV-10 | DB logging/writability | PASS | db_snapshot.json |
| TV-11 | Frame-to-API staleness proxy | PASS (proxy) | live_frame_samples_12x1s.json (frame_age_s=0.0) |
| TV-12 | Code matches heuristic thermal-region method | PASS (code inspection) | source files + code_hashes.json |

## 8. Accuracy / Confusion Matrix (NOT COMPUTED - no controlled ground truth)

No accuracy, precision, recall, F1, false-positive rate, or false-negative rate is reported because **no controlled, ground-truth-labeled trials were executed**.

| Metric | Value |
|---|---|
| TP | NOT MEASURED |
| TN | NOT MEASURED |
| FP | NOT MEASURED |
| FN | NOT MEASURED |
| Accuracy | NOT MEASURED |
| Precision | NOT MEASURED |
| Recall | NOT MEASURED |
| F1 | NOT MEASURED |

**Reason:** Human presence/absence and warm-object ground truth must be confirmed by an authorized human participant for each trial. The agent did not observe scene ground truth and will not fabricate labels.

## 9. Findings / Limitations

1. **AMG8833 hardware is working and producing real 8x8 thermal data** (verified live via I2C + API + DB).
2. **Detection pipeline is active** and logging real `thermal_object` events; implementation explicitly states it is **not human identification**.
3. **Observed loop/log rate (~1.78 Hz)** is below configured poll rate (5 Hz). Not a correctness failure by itself, but a measured performance characteristic to note.
4. **Current live detections during inspection were unlabeled** (warm region seen; no confirmed human ground truth) — cannot be used as accuracy evidence.
5. **System clock is synchronized but dated 2026-12-10** (system-reported); timestamps are consistent but absolute calendar date is questionable.
6. **Controlled accuracy testing blocked** without an authorized human participant and controlled setup.
7. No code/config/service changes were made.

## 10. Evidence Index (this folder)

- `REPORT.md` (this report)
- `test_matrix_tc01_tc14.csv` / `test_matrix_tc01_tc14.json`
- `technical_verification.json`
- `system_snapshot.txt`
- `hardware_inspection.txt`
- `other_hardware_inspection.txt`
- `service_status.txt`
- `time_and_env_inspection.txt`
- `config_snapshot_sanitized.json` (secrets redacted)
- `code_hashes.json`
- `api_status.json`, `api_thermal_latest.json`, `api_detections.json`, `api_system.json`
- `db_snapshot.json`
- `thermal_poll_rate_from_db.json`
- `live_frame_samples_12x1s.json`
- `recent_detection_analysis.json`

## 11. Required Next Steps (to complete TC-01–TC-13 legitimately)

1. Coordinate an **authorized human test participant** and confirm safe, controlled indoor test setup.
2. Confirm scene ground truth for every trial (empty / human present / non-human warm object), with distance/position/ambient notes.
3. Run TC-01–TC-13 with >=3 trials each (recommend >=10), recording real API/DB outputs and timestamps per trial.
4. Only then compute TP/TN/FP/FN/Accuracy/Precision/Recall/F1 from labeled trials.
5. Perform TC-14 only in safe, authorized field conditions.

**No claims of detection accuracy are made in this report.**
