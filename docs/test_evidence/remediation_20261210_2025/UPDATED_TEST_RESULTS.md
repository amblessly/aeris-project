# Updated Test Results (Remediation)

## Command
```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Before (2026-12-10 previous audit, evidence: docs/test_evidence/real_hardware_audit_20261210/unittest_output.txt)
- Ran: 56
- Passed: 33 (implied)
- Failures: 11
- Errors: 12
- Exit code: 1
- Status: FAILED

## After (2026-12-10 remediation, evidence: docs/test_evidence/remediation_20261210_2025/unittest_postfix_full.txt)
- Ran: 56
- Passed: 56
- Failures: 0
- Errors: 0
- Exit code: 0
- Status: PASS

## Root causes fixed
1. **DB API drift (genuine missing implementation / contract mismatch):** `Database.log_detection_event()` did not return inserted event ID; `recent_detections()` lacked `acknowledged`/`acknowledged_at`; no `acknowledge_detection()`; no migration for ack columns on legacy DBs.
   - Fix: added id return, ack columns + migration-safe `_ensure_detection_ack_columns()`, `acknowledge_detection()` (idempotent), and ack fields in `recent_detections()`.
   - Files: `app/storage/database.py`
2. **Missing health model helper (genuine missing implementation expected by tests):** `DataManager._build_health()` not implemented.
   - Fix: added pure status-derivation `_build_health(state, now_ts)` with subsystem statuses (sensor/thermal/detection/lora/network/gps) matching test contract.
   - Files: `app/services/data_manager.py`
3. **Stale thermal pipeline tests (outdated test contract):** tests were written for an MLX90640/old state-machine contract (768 pixels, `_mlx`, `_connect_adafruit`, `connecting/recovering/unavailable`, `thermal_presence`) while active implementation is AMG8833 8x8 (64 pixels, `initializing/connected/disconnected`, `thermal_object`, strict invalid-frame rejection, heatmap invalids returned as `None`). One DataManager test patched nonexistent `app.services.data_manager.gps_status`.
   - Fix: updated `tests/test_thermal_pipeline.py` to match actual AMG8833 contract while keeping meaningful assertions (dimension/NaN rejection, failure threshold disconnect, recovery, stats, state transitions, heatmap invalid=None, thermal_object label).
   - Files: `tests/test_thermal_pipeline.py`
   - Note: this was a test-contract alignment to the real AMG8833 implementation; not a weakening to hide defects.

## Remaining test-related issues
- None in this suite. All 56 pass.
- Physical hardware verification is NOT proven by these unit tests (mocks used in unit tests where appropriate).
