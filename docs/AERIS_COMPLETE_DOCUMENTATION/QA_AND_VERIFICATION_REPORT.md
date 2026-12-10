# AERIS Documentation QA and Verification Report

Generated: 2026-03-11

## 1. Documentation Quality Assurance

| Check | Result | Notes |
|---|---|---|
| All 38 requested DOCX documents exist | PASS | 38 `.docx` files generated under `docs/AERIS_COMPLETE_DOCUMENTATION/`. |
| All DOCX files open correctly | PASS | Programmatic open check with `python-docx` succeeded for all 38 files. |
| Consistent fonts/styles | PASS | Generator applied Bricolage Grotesque as primary font across Normal/Heading styles; consistent heading hierarchy and margins. |
| Website typography inspected | PASS | `website/tailwind.config.js`, `website/src/index.css`, `website/index.html` use Bricolage Grotesque. |
| Table of contents field present | PASS | TOC field (`TOC \\o "1-3"`) inserted in each DOCX; user must update field in Word/LibreOffice to render entries. |
| Page numbers present | PASS | Footer includes PAGE/NUMPAGES fields. |
| Diagrams included/readable | PASS | PNG diagrams generated in `Diagrams/` and embedded in architecture/workflow/assembly docs. |
| No fabricated test results | PASS | Test-result tables left blank / marked PENDING PHYSICAL TESTING; no invented RSSI/SNR/GPS accuracy/AI accuracy values. |
| No Raspberry Pi 4B as main computer | PASS | Docs consistently reference Raspberry Pi 5. (Source note: `app/main.py` contains an old comment mentioning 4B; not changed because task is documentation-only.) |
| No MLX90640 as actual sensor | PASS | Only explicit clarification "not MLX90640" appears in AMG8833 hardware status row. |
| Filename/title consistency | PASS | File names match requested deliverables. |

## 2. Hardware and Software Verification (Source Audit)

| Area | Status | Evidence |
|---|---|---|
| Raspberry Pi 5 as target | VERIFIED (inventory/config) | User-confirmed inventory; scripts/service target RPi deployment. |
| AMG8833 real thermal read | IMPLEMENTED | `app/sensors/amg8833.py` uses Adafruit_AMG88xx, validates 64-pixel frames. |
| Thermal-region heuristic detection | IMPLEMENTED | `app/sensors/thermal_processing.py` background delta + connected components. |
| Non-biometric clarification | VERIFIED IN CODE | Detection note states "not human identification". |
| FastAPI/WebSocket local API | IMPLEMENTED | `app/dashboard/routes.py` (`/api/status`, `/api/thermal/latest`, `/api/location/local`, `/ws`). |
| SQLite logging | IMPLEMENTED | `app/storage/database.py` (thermal_readings, detection_events, lora_transmissions). |
| LoRa SX127x TX | IMPLEMENTED (hardware-dependent) | `app/communication/lora_transmitter.py` (SPI/GPIO/register TX). |
| LoRa RX | NOT IMPLEMENTED | `app/communication/lora_receiver.py` placeholder. |
| GPS NMEA parsing | IMPLEMENTED | `app/services/nmea.py`, `app/services/gps_source.py`. |
| ESP32-C3 GPS bridge | IMPLEMENTED | `firmware/esp32c3-gps/esp32c3-gps.ino`, `main.py` (UART read, USB serial forward). |
| GPS transport ESP32->RPi | VERIFIED FROM CODE | USB serial NMEA forwarding; no direct UART-to-Pi GPIO path in code. |
| Wi-Fi AP scripts | IMPLEMENTED | `scripts/setup_hotspot_nmcli.sh`, `scripts/aeris-network-monitor.sh`, `scripts/aeris.service`. |
| ALFA AWUS036ACM as primary AP (intent) | CONFIGURED | Config/scripts target `wlan1`/`aeris-ap-alfa`; physical device/driver verification pending. |
| Offline dashboard/map design | IMPLEMENTED/PARTIAL | Local API + PMTiles route; requires local map assets. |

## 3. Pending Physical Tests

- AMG8833 live I2C detection, frame stability, and heat-response test on Raspberry Pi 5.
- End-to-end detection latency measurement (physical event to dashboard update).
- Detection accuracy/precision/recall/F1 evaluation with labeled ground-truth scenarios.
- SX1278 SPI init and TX confirmation on actual wired hardware.
- LoRa RSSI/SNR/range/packet delivery/latency field measurements with a real receiver.
- NEO-6M + ESP32-C3 GPS fix acquisition, TTFF, and position accuracy tests.
- ALFA AWUS036ACM USB/driver/AP-mode verification on Raspberry Pi OS.
- Hotspot client connectivity and real failover/recovery behavior.
- Full offline deployment test (no WAN) including local map assets.
- Power stability/brownout test with all peripherals attached.

## 4. Missing Information Requiring Confirmation

- Exact Raspberry Pi 5 board revision/RAM/storage media used in deployment.
- Physical wiring photo/schematic confirming AMG8833 and SX1278 pin connections.
- Actual ALFA AWUS036ACM chipset/USB VID:PID/driver on the deployed Pi (`lsusb`, `ethtool -i`).
- Exact NEO-6M breakout board variant and voltage regulator/logic details.
- Exact ESP32-C3 SuperMini board vendor/pin labeling (clone variants differ).
- Confirmed LoRa antenna type and legal operating frequency/power for deployment location.
- Presence and completeness of offline PMTiles/font assets in `data/maps` on deployment device.
- Python dependency manifest (no pinned `requirements.txt` in repo root).
- Whether any external LoRa receiver node exists for RX/PDR/latency testing.
- Real measured Wi-Fi client capacity/range and AP stability for ALFA adapter on site.

## 5. Font/Design Note

- Website font detected: **Bricolage Grotesque** (Google Fonts import in `website/index.html`; Tailwind `fontFamily.sans` and CSS `body` use Bricolage Grotesque).
- DOCX documents are styled to use **Bricolage Grotesque** as the primary font name for consistency with the website's visual identity.
- If Bricolage Grotesque is not installed on the machine opening the DOCX files, Word/LibreOffice may substitute an available font. For exact visual fidelity, install Bricolage Grotesque locally.


## 2026-12-10 Real Hardware Audit Addendum (evidence-backed)

**Audit ID:** `real_hardware_audit_20261210`  
**Repo/commit:** `/home/piaeris/Documents/aeris-project` @ `f033d08` (main)  
**Evidence folder:** `docs/test_evidence/real_hardware_audit_20261210/`

### What was physically detected/tested (real)
- **Raspberry Pi 5** confirmed (Debian 13 trixie, kernel 6.18.65+rpt-rpi-2712, Cortex-A76 aarch64, 4GB RAM). AERIS service active on port 5000.
- **AMG8833** confirmed on I2C bus 1 address 0x69; live 8x8 frames read via running service (`connected=true`, 64 valid pixels, real min/max/avg temps, DB logging present).
- **LoRa SX127x**: service reported initialized (chip version 0x12, 433.0 MHz, SF7/BW125/CR4/5) and 382 TX packets sent OK / 0 failed. No second receiver/RSSI/SNR/range proof.
- **Wi-Fi adapter**: USB `0e8d:7612 MediaTek Inc. MT7612U` (mt76x2u) on wlan1, AP active (`AERIS-GroundStation`, 5GHz ch36). **Naming discrepancy:** USB descriptor does not show "ALFA AWUS036ACM" brand string.
- **ESP32-C3 USB serial** present (`/dev/ttyACM0`); GPS NMEA stream received (5045 sentences, 0 checksum failures) but **no GNSS fix** (indoor / waiting for fix).
- **Dashboard/API** returned real live data.

### Automated tests
- `python3 -m unittest discover -s tests -p 'test_*.py'`: **56 tests, 11 failures, 12 errors, exit 1** (FAILED; code/test drift). See `unittest_output.txt`.

### AI/human-detection accuracy
- Method is **heuristic thermal-region detection** (not trained ML, not biometric ID).
- **No defensible accuracy/precision/recall/F1/confusion matrix reported** because no labeled ground-truth dataset was collected. This is intentionally left BLOCKED (no fabricated metrics).

### Blocked / not tested
- GPS outdoor fix/TTFF/accuracy (no fix indoors).
- LoRa on-air RX/RSSI/SNR/range/latency (no second endpoint).
- Wi-Fi client throughput and controlled failover drill.
- AMG8833 physical disconnect/recovery.
- Full offline-only validation (wlan0 had internet uplink during audit).

### Key discrepancies/risks
- Wi-Fi adapter branding mismatch (MT7612U generic descriptor vs AWUS036ACM name in docs).
- `app/main.py` comment still says "Raspberry Pi 4B".
- Stale `app/sensors/__pycache__/mlx90640.*.pyc` artifact exists.
- High Pi temperature (~85C) observed.
- External internet uplink active on wlan0 during audit.


## 2026-12-10 Remediation Addendum (post-audit)

- New evidence folder: `docs/test_evidence/remediation_20261210_2025/` (previous folder preserved).
- Corrected test-matrix count: `test_matrix.csv` has **25 rows** (not 20). Corrected rollup: VERIFIED-class 16, PARTIALLY VERIFIED 1, BLOCKED 4, NOT TESTED-class 3, FAILED 1.
- Unit tests re-run after fixes: **56 ran, 0 failures, 0 errors, exit 0** (`remediation_20261210_2025/unittest_postfix_full.txt`).
- Fixes applied (safe/minimal): DB ack/id/migration API (`app/storage/database.py`), `DataManager._build_health()` (`app/services/data_manager.py`), stale thermal test contract aligned to actual AMG8833 implementation (`tests/test_thermal_pipeline.py`), Pi 4B comment drift fixed in active code/config/scripts, stale `mlx90640` pycache removed.
- Hardware recheck: temp **86.2°C**, throttled **0xe0006** (thermal/power concern remains). GPS still no fix (NMEA active). Wi-Fi adapter still enumerates as MediaTek MT7612U 0e8d:7612 (mt76x2u) — retail brand/model unconfirmed.
- AI accuracy: labeled ground-truth samples remain **0**. No defensible accuracy score. Empty trial template added (`remediation_20261210_2025/ai_detection_trial_template.csv`).
