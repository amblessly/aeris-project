# AERIS Complete Documentation Index

Generated: 2026-03-11  
Project: AERIS (Aerial Environmental Reconnaissance and Intelligence System)

This index covers the complete AERIS documentation rebuild generated from the current `aeris-project` repository audit.

## Documentation Index

| No. | Filename | Title | Description | Completion Status | Last Updated | Related Documents |
|---:|---|---|---|---|---|---|
| 1 | `General/AERIS_Project_Overview.docx` | AERIS Project Overview | Project background, problem statement, objectives, scope, features, users, and description. | Complete | 2026-03-11 | 02,03,04,05 |
| 2 | `General/AERIS_System_Architecture.docx` | AERIS System Architecture | Hardware/software architecture, communication, data flow, and diagrams. | Complete | 2026-03-11 | 01,03,04,06-11 |
| 3 | `General/AERIS_Technical_Specifications.docx` | AERIS Technical Specifications | Hardware/software specs, interfaces, dependencies, operating requirements. | Complete | 2026-03-11 | 01,02,06-11 |
| 4 | `General/AERIS_System_Workflow_and_Data_Flow.docx` | AERIS System Workflow and Data Flow | End-to-end workflow from sensing to dashboard/telemetry. | Complete | 2026-03-11 | 02,12-15,16-18,22-24 |
| 5 | `General/AERIS_Project_Requirements_and_Limitations.docx` | AERIS Project Requirements and Limitations | Functional/non-functional requirements, limitations, future improvements. | Complete | 2026-03-11 | 01,25-32,37 |
| 6 | `Hardware/AERIS_Raspberry_Pi_5_Documentation.docx` | Raspberry Pi 5 Documentation | RPi 5 role, specs, interfaces, setup, testing, troubleshooting. | Complete (physical verification pending) | 2026-03-11 | 02,30,33,36 |
| 7 | `Hardware/AERIS_Adafruit_AMG8833_Documentation.docx` | Adafruit AMG8833 Documentation | AMG8833 specs, I2C wiring, integration, testing. | Complete (physical verification pending) | 2026-03-11 | 12,13,26,36 |
| 8 | `Hardware/AERIS_LoRa_SX1278_Documentation.docx` | LoRa SX1278 (Ra-02) Documentation | SX1278 specs, SPI/GPIO config, TX integration, tests. | Complete (physical verification pending) | 2026-03-11 | 16-18,36 |
| 9 | `Hardware/AERIS_ALFA_AWUS036ACM_Documentation.docx` | ALFA AWUS036ACM Documentation | USB Wi-Fi adapter specs, AP integration, driver checks. | Complete (physical verification pending) | 2026-03-11 | 19-21,36 |
| 10 | `Hardware/AERIS_GPS_NEO6M_Documentation.docx` | GPS NEO-6M Documentation | NEO-6M specs, UART wiring via ESP32, testing. | Complete (physical verification pending) | 2026-03-11 | 22-24,36 |
| 11 | `Hardware/AERIS_ESP32_C3_SuperMini_Documentation.docx` | ESP32-C3 SuperMini Documentation | ESP32-C3 role, firmware, GPS bridge, USB serial to RPi. | Complete (physical verification pending) | 2026-03-11 | 22,23,36 |
| 12 | `AI_and_Detection/AERIS_Human_Detection_System.docx` | AERIS Human Detection System | Thermal-region heuristic pipeline; non-biometric clarification. | Complete | 2026-03-11 | 07,13,14,15 |
| 13 | `AI_and_Detection/AERIS_AMG8833_Thermal_Integration.docx` | AERIS AMG8833 Thermal Integration | Sensor-to-API/dashboard thermal integration details. | Complete | 2026-03-11 | 07,12,25 |
| 14 | `AI_and_Detection/AERIS_AI_Detection_Accuracy_Testing_and_Evaluation.docx` | AI/Thermal Detection Accuracy Testing and Evaluation | Accuracy/precision/recall/F1/confusion matrix templates; no fabricated results. | Complete (results pending physical testing) | 2026-03-11 | 12,15,35 |
| 15 | `AI_and_Detection/AERIS_Detection_Performance_and_Latency.docx` | Detection Performance and Latency | Latency points, configured timing, measurement templates. | Complete (results pending physical testing) | 2026-03-11 | 12,14,29 |
| 16 | `Communication_and_Networking/AERIS_LoRa_Communication_Architecture.docx` | LoRa Communication Architecture | SX1278 config, payload, TX workflow, limitations. | Complete | 2026-03-11 | 08,17,18 |
| 17 | `Communication_and_Networking/AERIS_LoRa_RSSI_SNR_and_Range_Testing.docx` | LoRa RSSI, SNR, and Range Testing | Field test plan and blank measurement templates. | Complete (results pending physical testing) | 2026-03-11 | 08,16,18,35 |
| 18 | `Communication_and_Networking/AERIS_LoRa_Packet_Delivery_and_Latency_Evaluation.docx` | LoRa Packet Delivery and Latency Evaluation | PDR/loss/latency procedure and templates. | Complete (results pending physical testing) | 2026-03-11 | 16,17,35 |
| 19 | `Communication_and_Networking/AERIS_WiFi_Network_Architecture.docx` | Wi-Fi Network Architecture | AP/network design, SSID/IP config, interface roles. | Complete | 2026-03-11 | 09,20,21 |
| 20 | `Communication_and_Networking/AERIS_ALFA_WiFi_Adapter_Integration.docx` | ALFA Wi-Fi Adapter Integration | Driver/AP setup checklist and integration evidence. | Complete (physical verification pending) | 2026-03-11 | 09,19,21 |
| 21 | `Communication_and_Networking/AERIS_WiFi_Failover_and_Connectivity_Testing.docx` | Wi-Fi Failover and Connectivity Testing | Monitor behavior, safety limits, test cases. | Complete (results pending physical testing) | 2026-03-11 | 19,20,35 |
| 22 | `GPS_and_Location/AERIS_GPS_NEO6M_Integration.docx` | GPS NEO-6M Integration | NEO-6M->ESP32->RPi data path and API states. | Complete | 2026-03-11 | 10,11,23,24 |
| 23 | `GPS_and_Location/AERIS_ESP32_C3_GPS_Communication.docx` | ESP32-C3 GPS Communication | Firmware bridge and USB serial NMEA transport confirmation. | Complete | 2026-03-11 | 10,11,22 |
| 24 | `GPS_and_Location/AERIS_GPS_Accuracy_and_Positioning_Testing.docx` | GPS Accuracy and Positioning Testing | TTFF/accuracy/stability procedures and templates. | Complete (results pending physical testing) | 2026-03-11 | 10,22,35 |
| 25 | `Testing_and_Validation/AERIS_Software_Testing_and_Validation.docx` | Software Testing and Validation | Existing repo tests and software validation plan. | Complete | 2026-03-11 | 27-29,35 |
| 26 | `Testing_and_Validation/AERIS_Hardware_Test_Run_and_Validation.docx` | Hardware Test Run and Validation | Hardware bench/field validation matrix. | Complete (results pending physical testing) | 2026-03-11 | 06-11,35 |
| 27 | `Testing_and_Validation/AERIS_System_Integration_Testing.docx` | System Integration Testing | Cross-subsystem integration tests. | Complete (results pending physical testing) | 2026-03-11 | 25,28,35 |
| 28 | `Testing_and_Validation/AERIS_Functional_Testing.docx` | Functional Testing | Functional test cases for core features. | Complete (results pending physical testing) | 2026-03-11 | 25,27,35 |
| 29 | `Testing_and_Validation/AERIS_Performance_and_Latency_Evaluation.docx` | Performance and Latency Evaluation | Performance/latency metrics and templates. | Complete (results pending physical testing) | 2026-03-11 | 15,25,35 |
| 30 | `Installation_and_Deployment/AERIS_Raspberry_Pi_5_Installation_Guide.docx` | Raspberry Pi 5 Installation Guide | RPi prep, dependencies, service installation. | Complete | 2026-03-11 | 31-34 |
| 31 | `Installation_and_Deployment/AERIS_Hardware_Assembly_and_Connection_Guide.docx` | Hardware Assembly and Connection Guide | Logical wiring overview and safety checks. | Complete (physical confirmation pending) | 2026-03-11 | 06-11,30 |
| 32 | `Installation_and_Deployment/AERIS_Software_Installation_and_Configuration.docx` | Software Installation and Configuration | Env config, service startup, smoke checks. | Complete | 2026-03-11 | 30,34 |
| 33 | `Installation_and_Deployment/AERIS_Offline_Deployment_Guide.docx` | Offline Deployment Guide | Offline-first deployment checklist and validation. | Complete | 2026-03-11 | 19,30,32 |
| 34 | `Installation_and_Deployment/AERIS_Troubleshooting_Manual.docx` | Troubleshooting Manual | Common faults and diagnostics. | Complete | 2026-03-11 | 30-33 |
| 35 | `Testing_and_Validation/AERIS_Testing_Master_Matrix.docx` | Testing Master Matrix | Centralized test matrix across all components. | Complete (actual results pending) | 2026-03-11 | 14-18,21,24-29,36,37 |
| 36 | `Testing_and_Validation/AERIS_Hardware_Software_Traceability_Matrix.docx` | Hardware-Software Traceability Matrix | Maps hardware to software/config/tests. | Complete | 2026-03-11 | 06-11,35,37 |
| 37 | `Testing_and_Validation/AERIS_Complete_System_Validation_Report.docx` | Complete System Validation Report | Overall readiness, verified items, pending tests, risks. | Complete | 2026-03-11 | 35,36,38 |
| 38 | `References/AERIS_Technical_References_and_Manufacturer_Datasheets.docx` | Technical References and Manufacturer Datasheets | Official references and repository evidence index. | Complete | 2026-03-11 | 01-37 |

**Total documents:** 38

## Folder Structure

```text
docs/AERIS_COMPLETE_DOCUMENTATION/
├── General/
├── Hardware/
├── AI_and_Detection/
├── Communication_and_Networking/
├── GPS_and_Location/
├── Testing_and_Validation/
├── Installation_and_Deployment/
├── References/
├── Diagrams/
└── INDEX.md
```

## Key Audit Notes

- Main computer documented as **Raspberry Pi 5** (not Raspberry Pi 4B).
- Thermal sensor documented as **Original Adafruit AMG8833** (not MLX90640).
- GPS path documented as **NEO-6M -> ESP32-C3 SuperMini -> Raspberry Pi 5 (USB serial NMEA)** based on code/firmware evidence.
- LoRa receiver is a **placeholder** in code; LoRa TX is implemented. No fabricated RSSI/SNR/range/latency/accuracy results are included.
- Thermal detection is **heuristic thermal-region detection**, not biometric human identification.
- Website typography inspected: primary font is **Bricolage Grotesque** (`website/tailwind.config.js`, `website/src/index.css`, `website/index.html`). DOCX files use Bricolage Grotesque as the primary font name; if not installed on the viewing system, Word/LibreOffice may fall back to an available sans-serif font.



## 2026-12-10 Real Hardware Audit Addendum

A real-hardware audit was performed on 2026-12-10 (PST, +08:00) on the running Raspberry Pi system. Evidence-backed artifacts were added under:

- `docs/test_evidence/real_hardware_audit_20261210/` (raw API/command/db captures, test matrix, AI evaluation, hardware/final audit reports)

**Important status corrections (evidence-based):**
- AMG8833: VERIFIED live (0x69, real 8x8 frames, DB logging).
- RPi5/AERIS service: VERIFIED running.
- LoRa SX127x: PARTIALLY VERIFIED (service init + TX counters; no on-air RX/RSSI/SNR/range).
- Wi-Fi: VERIFIED AP active; adapter enumerates as MediaTek MT7612U (0e8d:7612, mt76x2u) — branding/name should be qualified.
- GPS: PARTIALLY VERIFIED (ESP32 serial + NMEA stream) but BLOCKED for fix/accuracy (no satellite fix indoors).
- AI detection accuracy metrics: **BLOCKED / NOT COMPUTED** (no labeled ground-truth dataset; no fabricated accuracy).
- Automated unit tests: **FAILED** (56 ran, 11 failures, 12 errors).

See `docs/test_evidence/real_hardware_audit_20261210/FINAL_AUDIT_REPORT.md`.


## 2026-12-10 Remediation Addendum
- Remediation evidence: `docs/test_evidence/remediation_20261210_2025/`
- Corrected test-matrix total: 25 rows (VERIFIED-class 16, PARTIALLY VERIFIED 1, BLOCKED 4, NOT TESTED-class 3, FAILED 1).
- Automated tests after remediation: 56 ran, 0 failures, 0 errors, exit 0.
- AI accuracy remains BLOCKED (0 independently labeled samples). No defensible accuracy score.
