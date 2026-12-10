# AERIS Second-Pass QA Report

Generated: 2026-03-11  
Scope: Second-pass quality audit of `docs/AERIS_COMPLETE_DOCUMENTATION/` (no full regeneration).

## 1. Documents Inspected

- **DOCX inspected:** 38/38 (programmatic content/structure inspection via `python-docx`)
- **Supporting files inspected:** `INDEX.md`, `QA_AND_VERIFICATION_REPORT.md`, 3 diagram PNGs
- **Total files in package:** 43

### Programmatic checks performed
- File existence/count check
- DOCX open/read check (all 38 opened)
- Section/paragraph/table/image count scan
- TOC field presence check (XML `w:fldSimple` TOC instruction)
- Header/footer presence check
- PAGE/NUMPAGES field presence check (footer XML)
- Keyword scan for GPS architecture statements (USB serial / NMEA forwarding / wireless)
- Keyword scan for LoRa RX placeholder status
- Spot-check of representative docs in each category (General, Hardware, AI/Detection, Communication/Networking, GPS/Location, Testing/Validation, Installation/Deployment, References)

## 2. Issues Found

| # | Issue | Severity | Evidence |
|---|---|---|---|
| 1 | GPS architecture discrepancy: docs described existing USB-serial GPS forwarding but did not explicitly separate it from the intended final wireless GPS architecture (USB power only; GPS data wireless to RPi). | High | GPS-related docs contained USB-serial/NMEA forwarding statements without the required A/B/C/D separation. |
| 2 | GPS architecture intent could be misread as already implemented wireless in future edits/reviews. | High | No explicit "NOT IMPLEMENTED / PROPOSED" wireless GPS section existed. |
| 3 | Visual PDF render inspection could not be completed (LibreOffice/`soffice` not installed). | Medium | `soffice`/`libreoffice` unavailable on system; only programmatic checks possible. |
| 4 | Some docs are table-heavy and have low paragraph counts (e.g., matrices/manuals). | Low | Programmatic count flagged low paragraph-count docs; content is present via tables but should be reviewed for readability in Word/LibreOffice. |
| 5 | TOC fields require manual update in Word/LibreOffice to render entries. | Low | TOC field is present (`TOC \\o "1-3"`) but not pre-rendered. |

## 3. Issues Fixed

| # | Fix | Files Affected |
|---|---|---|
| 1 | Added explicit **"GPS Architecture Status (Second-Pass Audit)"** section with required separation: **A. Existing implementation**, **B. Intended final architecture**, **C. Missing implementation**, **D. Required changes**, plus status line. | 18 DOCX files (all GPS-affected/architecture/validation/reference docs) |
| 2 | Preserved existing USB-serial implementation statements as "existing implementation" and marked wireless GPS transport as **PROPOSED / NOT IMPLEMENTED** (no misrepresentation). | Same 18 DOCX files |
| 3 | Re-ran programmatic validation after edits (DOCX open/read check). | 38/38 DOCX pass open/read after patch |

### GPS-updated DOCX files (18)
- `General/AERIS_Project_Overview.docx`
- `General/AERIS_System_Architecture.docx`
- `General/AERIS_Technical_Specifications.docx`
- `General/AERIS_System_Workflow_and_Data_Flow.docx`
- `General/AERIS_Project_Requirements_and_Limitations.docx`
- `Hardware/AERIS_Raspberry_Pi_5_Documentation.docx`
- `Hardware/AERIS_GPS_NEO6M_Documentation.docx`
- `Hardware/AERIS_ESP32_C3_SuperMini_Documentation.docx`
- `GPS_and_Location/AERIS_GPS_NEO6M_Integration.docx`
- `GPS_and_Location/AERIS_ESP32_C3_GPS_Communication.docx`
- `Installation_and_Deployment/AERIS_Hardware_Assembly_and_Connection_Guide.docx`
- `Installation_and_Deployment/AERIS_Software_Installation_and_Configuration.docx`
- `Installation_and_Deployment/AERIS_Offline_Deployment_Guide.docx`
- `Installation_and_Deployment/AERIS_Troubleshooting_Manual.docx`
- `Testing_and_Validation/AERIS_System_Integration_Testing.docx`
- `Testing_and_Validation/AERIS_Hardware_Software_Traceability_Matrix.docx`
- `Testing_and_Validation/AERIS_Complete_System_Validation_Report.docx`
- `References/AERIS_Technical_References_and_Manufacturer_Datasheets.docx`

## 4. Remaining Issues / Limits

- **Visual layout not fully verified in rendered PDF form** because LibreOffice is not available in this environment. Table overflow/page-break aesthetics should be visually reviewed in Word/LibreOffice on a desktop.
- TOC entries must be refreshed in Word/LibreOffice (Update Field).
- Font substitution may occur if **Bricolage Grotesque** is not installed on the viewing machine.
- Some documents are concise/table-driven; they are technically populated but may benefit from desktop visual polish.
- No physical-hardware test evidence was added (by design; no fabricated results).

## 5. GPS Architecture Status (Final Second-Pass Position)

- **A. Existing implementation (CODE-VERIFIED):** NEO-6M -> ESP32-C3 UART (GPIO20/21, 9600) -> ESP32 forwards NMEA over USB serial -> Raspberry Pi reads `/dev/ttyACM*`/`/dev/ttyUSB*` via `app/services/gps_source.py` and parses NMEA via `app/services/nmea.py`.
- **B. Intended architecture (REQUIRED):** USB provides ESP32-C3 power only; GPS data must NOT use USB to Raspberry Pi; ESP32-C3 and Raspberry Pi 5 must communicate wirelessly; GPS data transmitted wirelessly to Raspberry Pi.
- **C. Missing implementation:** No wireless GPS transport implemented in repo (no ESP32 wireless GPS TX path, no RPi wireless GPS RX/ingest service, no wireless protocol/message schema/config/tests).
- **D. Required changes:** Define wireless transport/protocol, update ESP32 firmware for wireless GPS TX (USB power only), add RPi wireless receiver ingestion into GPS pipeline, add config/health/reconnect handling, and perform physical latency/loss/reconnect tests.

**Conclusion:** Existing implementation is **USB-serial NMEA forwarding**. Intended wireless GPS architecture is **NOT IMPLEMENTED** and remains a required change.

## 6. LoRa RX Status

- **TX (implemented):** `app/communication/lora_transmitter.py` implements SX127x register configuration and packet transmission via SPI/GPIO (`spidev`, `lgpio`) with TX-done polling.
- **RX (not implemented / placeholder):** `app/communication/lora_receiver.py` is an explicit placeholder/status surface; no real packet reception, RSSI/SNR capture, or RX IRQ handling is implemented.
- Documentation/validation materials classify LoRa RX as **NOT IMPLEMENTED / PLACEHOLDER** and do not claim RX field performance.

## 7. Visual Formatting Status

- **Programmatic structure checks:** PASS (headers/footers present, TOC field present, PAGE/NUMPAGES fields present, images embedded in architecture/workflow/assembly docs).
- **Rendered visual inspection (PDF/pages):** **NOT COMPLETED** (LibreOffice unavailable). No rendered-page defects could be confirmed or fixed in this environment.
- **Risk areas for desktop review:** wide tables in matrix/spec documents, TOC field refresh, font fallback when Bricolage Grotesque is missing.

## 8. Final Recommendations

1. Install Bricolage Grotesque on the documentation workstation and refresh TOC fields in Word/LibreOffice.
2. Perform a desktop visual pass (Word/LibreOffice) for table wrapping/page breaks on matrix-heavy docs.
3. Implement the wireless GPS transport (ESP32 TX + RPi RX service) before updating docs from "intended/proposed" to "implemented".
4. Add a pinned Python dependency manifest (`requirements.txt`) for reproducible deployment.
5. Execute physical test plans and fill blank result tables with measured evidence (no fabricated values).

## 9. Declaration

Documentation is **not declared fully field-verified**. The second pass confirms document presence, programmatic DOCX integrity, and corrected GPS architecture status separation. Visual PDF rendering and physical hardware validation remain pending due to tool/environment and hardware constraints.
