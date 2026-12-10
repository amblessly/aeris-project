# AERIS Final Real-Data Audit Report

**Audit ID:** real_hardware_audit_20261210  
**Date:** 2026-12-10 20:12:34+08:00 to 20:13:xx +08:00 (Asia/Manila)  
**Repository:** /home/piaeris/Documents/aeris-project  
**Git:** f033d08 (main)

## 1. Repository/Documentation Reviewed
- Total documentation files found under `docs/` (excluding `node_modules`): **62** (see `DOCUMENTATION_INVENTORY.md` and file listing).
- Core project docs reviewed: 38 DOCX files in `docs/AERIS_COMPLETE_DOCUMENTATION/` + INDEX.md + QA reports + prior evidence run.
- Code/config inspected: `app/*`, `scripts/*`, `config/*`, `firmware/esp32c3-gps/*`, `tests/*`, `.env` (keys only; no secrets exposed).

## 2. Real Hardware Detected (This Audit)
| Component | Detected | Evidence |
|---|---|---|
| Raspberry Pi 5 (Cortex-A76, Debian 13) | YES | `system_snapshot.txt` |
| AMG8833 at I2C 0x69 | YES | `hardware_inspection.txt`, live API |
| LoRa SX127x (chip 0x12 via service) | YES (service init/TX counters) | `api_status.json` |
| MediaTek MT7612U Wi-Fi USB adapter (0e8d:7612, mt76x2u) | YES | `lsusb`, `hardware_inspection.txt` |
| ESP32-C3 USB JTAG/serial (303a:1001, /dev/ttyACM0) | YES | `hardware_inspection.txt` |
| GPS NEO-6M (NMEA stream via ESP32 serial) | PARTIAL (NMEA seen, no fix) | `api_location_local.json` |
| AERIS service/dashboard (port 5000) | YES | `service_status.txt`, API captures |

## 3. Tests Run / Results
- **Automated software tests:** `python3 -m unittest discover -s tests -p 'test_*.py'`  
  - Ran: 56, Passed: 33, Failures: 11, Errors: 12, Exit: 1. **FAILED** (code/tests drift). Evidence: `unittest_output.txt`.
- **Hardware/API observational tests:** 25 recorded test cases in `test_matrix.csv` (corrected 2026-12-10 remediation).  
  - VERIFIED-class: 16 (includes verified with qualifiers)  
  - PARTIALLY VERIFIED: 1  
  - BLOCKED: 4  
  - NOT TESTED-class: 3  
  - FAILED: 1

## 4. Key Verified Findings (Evidence-Backed)
- AMG8833 is live and producing real 8x8 frames (64 valid pixels, no invalid pixels) at capture time.
- Detection method is heuristic thermal-region detection, not trained AI and not biometric identification.
- LoRa transmitter initialized (chip 0x12) and service reports 382 successful TX sends, 0 failed.
- Wi-Fi AP is active on wlan1 (MediaTek MT7612U) at 5GHz channel 36 with SSID AERIS-GroundStation.
- ESP32 serial GPS bridge is connected and forwarding NMEA (5045 sentences, 0 checksum failures) but no GNSS fix.
- Dashboard/API endpoints return real local data.

## 5. Blocked / Not Tested (Honest)
- Human-detection accuracy/precision/recall/F1/confusion matrix: **BLOCKED** (no labeled ground-truth dataset).
- GPS fix/TTFF/accuracy: **BLOCKED** (no outdoor fix during audit).
- LoRa on-air reception/RSSI/SNR/range/latency: **BLOCKED** (no second receiver/endpoint).
- Wi-Fi throughput and controlled failover drill: **NOT TESTED/BLOCKED**.
- AMG8833 disconnect/recovery physical test: **NOT TESTED**.
- Full offline-only validation: **PARTIALLY VERIFIED** (wlan0 had internet uplink).

## 6. Discrepancies / Risks
- Docs name ALFA AWUS036ACM; actual USB descriptor shows MediaTek MT7612U (0e8d:7612). Chipset compatible but branding not confirmed by enumeration.
- `app/main.py` comment references "Raspberry Pi 4B" (code comment stale).
- Stale `__pycache__` file `mlx90640.*.pyc` exists under `app/sensors/__pycache__` (no source).
- Pi temperature high (~85C) at audit time; thermal throttling risk.
- wlan0 connected to external SSID (`ZTE_5G_TeamBarcelona`) during "offline" system; this affects offline-claim validation.
- Automated tests are failing (11 failures, 12 errors) indicating code/test drift.
- `HOTSPOT_PASSWORD` not set in runtime config (password_configured false) — operational/security config gap (do not expose secrets).

## 7. Documents Updated in This Audit
- `docs/AERIS_COMPLETE_DOCUMENTATION/QA_AND_VERIFICATION_REPORT.md` (appended real-audit addendum)
- `docs/AERIS_COMPLETE_DOCUMENTATION/INDEX.md` (appended real-audit addendum)
- `docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_AI_Detection_Accuracy_Testing_and_Evaluation.docx` (addendum appended via script)
- `docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Complete_System_Validation_Report.docx` (addendum appended)
- `docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Hardware_Test_Run_and_Validation.docx` (addendum appended)
- `docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_ALFA_WiFi_Adapter_Integration.docx` (addendum appended)
- `docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_GPS_Accuracy_and_Positioning_Testing.docx` (addendum appended)
- `docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_RSSI_SNR_and_Range_Testing.docx` (addendum appended)
- `docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_Packet_Delivery_and_Latency_Evaluation.docx` (addendum appended)

## 8. Required Next Physical Actions
1. Perform labeled human-detection trials (empty/human, varied distances/ambient) and save trial-level CSV/JSON.
2. Take GPS outdoors for fix/TTFF/accuracy test; record NMEA and fix logs.
3. Provide second LoRa endpoint for on-air RX/RSSI/SNR/latency/range tests (authorized frequency only).
4. Run controlled Wi-Fi client and failover tests; measure throughput/latency with documented method.
5. Fix failing unit tests or update tests to match current intended behavior (after review).
6. Resolve Wi-Fi adapter naming in docs (use actual VID/PID/driver and confirm branded model physically).

## 9. Final Statement
This audit prioritizes truthful, evidence-backed status. Real hardware evidence was collected where available. No sensor readings, GPS fixes, LoRa reception metrics, or AI accuracy metrics were fabricated.
