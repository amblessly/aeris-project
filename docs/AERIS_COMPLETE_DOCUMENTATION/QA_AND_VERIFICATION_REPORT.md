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
