# AERIS Documentation Inventory & Verification Status

**Audit:** real_hardware_audit_20261210  
**Date:** 2026-12-10 (Asia/Manila, +08:00)  
**Repository:** /home/piaeris/Documents/aeris-project  
**Git commit:** f033d08 (main)

## Scope
All existing documentation/test evidence files under `docs/` (excluding `node_modules` and `website/node_modules`) plus key config/scripts/tests referenced for verification.

## Inventory (docs/)

| Path | Type | Status | Notes |
|---|---|---|---|
| docs/AERIS_COMPLETE_DOCUMENTATION/INDEX.md | Markdown index | VERIFIED (updated) | Index exists; reflects 38 DOCX deliverables. Needs status reconciliation with real audit (this audit adds evidence). |
| docs/AERIS_COMPLETE_DOCUMENTATION/QA_AND_VERIFICATION_REPORT.md | Markdown QA report | VERIFIED (updated by this audit addendum) | Prior report dated 2026-03-11; updated with 2026-12-10 real hardware audit summary. |
| docs/AERIS_COMPLETE_DOCUMENTATION/SECOND_PASS_QA_REPORT.md | Markdown QA report | PARTIALLY VERIFIED | Historical QA pass; not revalidated line-by-line in this run. |
| docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Project_Overview.docx | DOCX | PARTIALLY VERIFIED | Claims align broadly; hardware model names require confirmation (see discrepancies). |
| docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_System_Architecture.docx | DOCX | PARTIALLY VERIFIED | Architecture generally matches code; LoRa RX placeholder, GPS wireless path exists. |
| docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Technical_Specifications.docx | DOCX | PARTIALLY VERIFIED | Specs need real measured values where available; some remain pending. |
| docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_System_Workflow_and_Data_Flow.docx | DOCX | PARTIALLY VERIFIED | Workflow matches observed API/service pipeline. |
| docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Project_Requirements_and_Limitations.docx | DOCX | PARTIALLY VERIFIED | Must include observed limitations (no GPS fix indoors, no labeled AI accuracy, LoRa no RX endpoint). |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_Raspberry_Pi_5_Documentation.docx | DOCX | VERIFIED (hardware present) | RPi5 confirmed by OS/kernel/CPU. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_Adafruit_AMG8833_Documentation.docx | DOCX | VERIFIED (hardware present) | AMG8833 detected at 0x69, live frames read. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_LoRa_SX1278_Documentation.docx | DOCX | PARTIALLY VERIFIED | SX127x chipset version 0x12 reported by running service; TX OK counter 382. No on-air RX/RSSI/SNR/range proof. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_ALFA_AWUS036ACM_Documentation.docx | DOCX | DISCREPANCY FOUND | Actual USB device detected: MediaTek MT7612U (VID:PID 0e8d:7612), driver mt76x2u, product string "Wireless" — not enumerated as "ALFA AWUS036ACM". Chipset is consistent with AWUS036ACM family but exact model branding not confirmed by USB descriptor. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_GPS_NEO6M_Documentation.docx | DOCX | PARTIALLY VERIFIED | NMEA stream received via ESP32 USB serial; no satellite fix during audit (indoors). Physical NEO-6M module/wiring not visually inspected. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_ESP32_C3_SuperMini_Documentation.docx | DOCX | VERIFIED (USB presence) | Espressif USB JTAG/serial debug unit (303a:1001) detected as /dev/ttyACM0; NMEA forwarding observed. |
| docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_Human_Detection_System.docx | DOCX | PARTIALLY VERIFIED | Code confirms heuristic thermal-region detection, not biometric/ML human ID. |
| docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_AMG8833_Thermal_Integration.docx | DOCX | VERIFIED | Live API/DB evidence confirms real AMG8833 integration. |
| docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_AI_Detection_Accuracy_Testing_and_Evaluation.docx | DOCX | BLOCKED (no labeled ground truth) | Must not contain fabricated accuracy. Real audit: no labeled dataset collected; metrics cannot be computed. |
| docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_Detection_Performance_and_Latency.docx | DOCX | NOT TESTED | No controlled end-to-end latency measurement performed with timestamped stimulus/response. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_Communication_Architecture.docx | DOCX | PARTIALLY VERIFIED | TX implemented; RX placeholder. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_RSSI_SNR_and_Range_Testing.docx | DOCX | BLOCKED | No second endpoint/field range test. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_Packet_Delivery_and_Latency_Evaluation.docx | DOCX | BLOCKED | No second endpoint/ACK test. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_WiFi_Network_Architecture.docx | DOCX | PARTIALLY VERIFIED | AP active on wlan1 5GHz ch36; wlan0 connected to external internet network (ZTE_5G_TeamBarcelona). |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_ALFA_WiFi_Adapter_Integration.docx | DOCX | PARTIALLY VERIFIED / DISCREPANCY | Adapter works as AP; USB identity is MediaTek MT7612U 0e8d:7612, not explicitly branded AWUS036ACM in descriptor. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_WiFi_Failover_and_Connectivity_Testing.docx | DOCX | BLOCKED | Controlled failover not executed; backup iface currently used as managed client uplink. |
| docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_GPS_NEO6M_Integration.docx | DOCX | PARTIALLY VERIFIED | NMEA flow verified; no fix. |
| docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_ESP32_C3_GPS_Communication.docx | DOCX | VERIFIED (USB serial path) | ESP32 USB serial present; NMEA sentences received by Pi service. |
| docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_GPS_Accuracy_and_Positioning_Testing.docx | DOCX | BLOCKED | No outdoor fix; no accuracy/TTFF measurement. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/*.docx | DOCX | PARTIALLY VERIFIED | Not fully re-executed; service/config observed live. |
| docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/*.docx | DOCX | PARTIALLY VERIFIED / UPDATED BY EVIDENCE | This audit provides real evidence; many physical tests remain blocked. |
| docs/AERIS_COMPLETE_DOCUMENTATION/References/AERIS_Technical_References_and_Manufacturer_Datasheets.docx | DOCX | PARTIALLY VERIFIED | References not re-audited externally. |
| docs/test_evidence/ai_detection_accuracy_20261210_191219/* | Evidence | VERIFIED (historical) | Prior evidence run exists. |
| docs/test_evidence/real_hardware_audit_20261210/* | Evidence | VERIFIED | This audit's raw evidence and reports. |

## Key Discrepancies Found
1. **Wi-Fi adapter model naming:** Docs say "ALFA AWUS036ACM". Actual USB descriptor shows `MediaTek Inc. MT7612U 802.11a/b/g/n/ac Wireless Adapter` (VID:PID 0e8d:7612), driver `mt76x2u`. Chipset may match AWUS036ACM, but exact branded model not confirmed by system enumeration.
2. **`app/main.py` comment:** says "Raspberry Pi 4B local server" while project/hardware is Raspberry Pi 5 (minor code comment inconsistency).
3. **Stale pycache artifact:** `app/sensors/__pycache__/mlx90640.*.pyc` exists (no source file). Not a runtime source-of-truth issue but indicates old artifact.
4. **Internet uplink active:** wlan0 connected to `ZTE_5G_TeamBarcelona` (192.168.1.19) during audit; offline-only claim not fully validated in this state.
5. **Automated tests failing:** 56 tests, 11 failures, 12 errors (code/tests drift).
6. **GPS no fix:** NMEA stream active but no satellite fix (indoor). 
7. **LoRa RX not implemented / no peer test:** only TX path evidenced.
