# AERIS Remediation Report (2026-12-10)

## Scope
Follow-up to `docs/test_evidence/real_hardware_audit_20261210/`. Focus: fix actionable software/test/doc drift, recheck live hardware, produce corrected evidence.

## 1. Previous Audit Verification / Count Corrections

### Test matrix count inconsistency (corrected)
- Previous FINAL_AUDIT_REPORT stated: "20 recorded test cases ... VERIFIED: 12 | PARTIALLY VERIFIED: 3 | BLOCKED: 5 | NOT TESTED: 3 | FAILED: 1" (totals 24, inconsistent).
- Actual `test_matrix.csv` rows: **25**.
- Actual status breakdown from CSV:
  - VERIFIED: 11
  - VERIFIED (HIGH TEMP WARNING): 1
  - VERIFIED (CODE INSPECTION): 1
  - VERIFIED (service-level): 1
  - VERIFIED (serial/NMEA path): 1
  - VERIFIED (API/code inspection): 1  (total verified-class: 16)
  - PARTIALLY VERIFIED: 1
  - BLOCKED: 4
  - NOT TESTED: 2
  - NOT TESTED (ESP32 currently connected via USB; Wi-Fi bridge not active): 1
  - FAILED: 1
- Corrected rollup (by class): **VERIFIED-class 16, PARTIALLY VERIFIED 1, BLOCKED 4, NOT TESTED 3, FAILED 1 = 25 rows**.

### Documentation inventory count reconciliation
- Prior report said "86 documentation files found under docs/". At that time it was accurate for `docs/` (all files).
- Current `docs/` file count (after this remediation added new evidence): **91 files**.
- Honest classification for this remediation run (see `DOCUMENTATION_REVIEW_STATUS.csv`):
  - Found: 91
  - Inventoried: 91
  - Reviewed/opened: 33
  - Content-audited against source/evidence: 33
  - Updated (existing docs): 13
- Not all 86/91 were fully opened/content-audited. Listing/inventory is not the same as review.

## 2. Software Fixes Applied

### A. Database API (genuine missing implementation / contract)
- `app/storage/database.py`
  - `log_detection_event()` now returns inserted row id (`int`).
  - Added `acknowledged` / `acknowledged_at` schema columns.
  - Added migration-safe `_ensure_detection_ack_columns()` for legacy DBs.
  - Added `acknowledge_detection(event_id)` (idempotent, preserves original timestamp).
  - `recent_detections()` now includes `acknowledged` / `acknowledged_at`.

### B. Health model (genuine missing implementation)
- `app/services/data_manager.py`
  - Added `_build_health(state, now_ts)` pure helper returning subsystem statuses (`sensor/thermal/detection/lora/network/gps`) and overall status.

### C. Stale thermal pipeline tests (outdated contract aligned to actual AMG8833 implementation)
- `tests/test_thermal_pipeline.py`
  - Rewrote tests that assumed obsolete MLX90640/old-state behavior (768px, `_mlx`, `_connect_adafruit`, recovering/connecting states, `thermal_presence`) to match current AMG8833 implementation (8x8/64px, `initializing/connected/disconnected`, `thermal_object`, strict invalid-frame rejection, invalid heatmap values = `None`).
  - Fixed broken patch target (`app.services.data_manager.gps_status` did not exist).
  - Kept meaningful assertions (validation, failure threshold, recovery, stats, state transitions).

## 3. Documentation/Drift Fixes

### D. Raspberry Pi 4B stale references (active code/config/scripts)
- `app/main.py`: "Raspberry Pi 4B" -> "Raspberry Pi 5" (comment only).
- `app/__init__.py`: package docstring updated to Pi 5.
- `app/services/gps_source.py`: comment updated to Pi 5.
- `scripts/setup_hotspot_nmcli.sh`: comment updated to Pi 5.
- `config/aeris-groundstation.env.example`: header updated to Pi 5.
- Preserved historical note in INDEX ("not Raspberry Pi 4B").

### E. Stale MLX90640 cache artifact
- Confirmed no active MLX90640 source/import in `app/` runtime paths.
- Removed stale bytecode only:
  - `app/sensors/__pycache__/mlx90640.cpython-312.pyc`
  - `app/sensors/__pycache__/mlx90640.cpython-313.pyc`
- AMG8833 remains active sensor (`app/sensors/amg8833.py`, config `AERIS_AMG8833_*`, API reports AMG8833).

## 4. Hardware Recheck (2026-12-10)
- Temp/throttling (post-fix): `temp=86.2'C`, `throttled=0xe0006` (currently throttled/arm-freq-capped; under-voltage/freq-cap/throttle occurred since boot). Evidence: `postfix_temp_check.txt`.
- GPS: still `WAITING FOR GPS FIX` (ESP32 serial connected, NMEA active, checksum failures 0). Evidence: `api_location_local_postfix.json`.
- Wi-Fi adapter identity: still enumerated as MediaTek MT7612U (`0e8d:7612`), driver `mt76x2u`, wlan1 AP active 5GHz ch36. Retail brand/model not confirmed by descriptor. Evidence: previous `hardware_inspection.txt` + current API status.
- LoRa: service-side TX evidence remains (see API status snapshot). No RX/air proof.

## 5. Tests
- Before: 56 ran, 11 failures, 12 errors, exit 1.
- After: 56 ran, 0 failures, 0 errors, exit 0.
- Evidence: `UPDATED_TEST_RESULTS.md`, `unittest_postfix_full.txt`.

## 6. AI Detection Readiness
- No independently labeled ground-truth samples collected/verified. Sample count remains **0**.
- No defensible accuracy score available.
- Empty trial template created: `ai_detection_trial_template.csv` (no fabricated rows).
