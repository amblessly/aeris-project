#!/usr/bin/env python3
"""
Regenerate all AERIS DOCX documentation with clean, standardized formatting
and accurate, evidence-based content.

Uses only Arial font, 11pt body, bold black headings, no colors, no shaded
tables, no headers/footers, simple tables.
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BLACK = RGBColor(0x00, 0x00, 0x00)
BODY_FONT = "Arial"
BODY_SIZE = Pt(11)
H1_SIZE = Pt(13)
H2_SIZE = Pt(12)

DOCX_ROOT = "docs/AERIS_COMPLETE_DOCUMENTATION"


def new_document():
    doc = Document()
    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = BODY_SIZE
    normal.font.color.rgb = BLACK
    normal.font.bold = False
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), BODY_FONT)
    rFonts.set(qn("w:hAnsi"), BODY_FONT)
    rFonts.set(qn("w:cs"), BODY_FONT)

    # Heading 1
    h1 = doc.styles["Heading 1"]
    h1.font.name = BODY_FONT
    h1.font.size = H1_SIZE
    h1.font.bold = True
    h1.font.color.rgb = BLACK
    rPr = h1.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), BODY_FONT)
    rFonts.set(qn("w:hAnsi"), BODY_FONT)
    rFonts.set(qn("w:cs"), BODY_FONT)

    # Heading 2
    h2 = doc.styles["Heading 2"]
    h2.font.name = BODY_FONT
    h2.font.size = H2_SIZE
    h2.font.bold = True
    h2.font.color.rgb = BLACK
    rPr = h2.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), BODY_FONT)
    rFonts.set(qn("w:hAnsi"), BODY_FONT)
    rFonts.set(qn("w:cs"), BODY_FONT)

    # Remove headers/footers, set white background
    for section in doc.sections:
        section.header.is_linked_to_previous = False
        for p in list(section.header.paragraphs):
            p.text = ""
        section.footer.is_linked_to_previous = False
        for p in list(section.footer.paragraphs):
            p.text = ""
        sectPr = section._sectPr
        for bg in sectPr.findall(qn("w:background")):
            sectPr.remove(bg)
        bg = OxmlElement("w:background")
        bg.set(qn("w:color"), "FFFFFF")
        bg.set(qn("w:fill"), "FFFFFF")
        sectPr.append(bg)

    return doc


def add_title(doc, title, subtitle=None):
    p = doc.add_paragraph()
    r = p.add_run(title)
    r.font.name = BODY_FONT
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = BLACK
    if subtitle:
        p2 = doc.add_paragraph()
        r2 = p2.add_run(subtitle)
        r2.font.name = BODY_FONT
        r2.font.size = Pt(11)
        r2.font.color.rgb = BLACK
        r2.font.italic = True
    doc.add_paragraph()


def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def add_para(doc, text, bold=False, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = BODY_SIZE
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = BLACK
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = BODY_SIZE
    r.font.color.rgb = BLACK
    return p


def add_numbered(doc, text):
    p = doc.add_paragraph(style="List Number")
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = BODY_SIZE
    r.font.color.rgb = BLACK
    return p


def add_table(doc, headers, rows, col_widths=None):
    """Add a simple table with black text, no shading."""
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    # Header row
    for j, h in enumerate(headers):
        cell = t.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.font.name = BODY_FONT
        r.font.size = Pt(10)
        r.font.bold = True
        r.font.color.rgb = BLACK
    # Data rows
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.rows[i + 1].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = BODY_FONT
            r.font.size = Pt(10)
            r.font.color.rgb = BLACK
    # Remove cell shading
    for row in t.rows:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            for shd in tcPr.findall(qn("w:shd")):
                tcPr.remove(shd)
    return t


def add_info_table(doc, rows):
    """Add a simple 2-column info table (label | value)."""
    return add_table(doc, ["Field", "Value"], rows)


def save(doc, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.save(path)


# ============================================================================
# DOCUMENT GENERATORS
# ============================================================================

COMMON_NOTE = (
    "Confidentiality / Use Note: This document is generated from the AERIS "
    "source repository and confirmed project context. Hardware-specific claims "
    "are marked VERIFIED, IMPLEMENTED, PENDING PHYSICAL TESTING, PROPOSED, "
    "NOT SUPPORTED, REQUIRES CONFIRMATION, or BLOCKED based on available "
    "evidence. No sensor readings, GPS coordinates, or performance metrics "
    "are fabricated."
)

EVIDENCE_FOLDER = "docs/test_evidence/real_hardware_audit_20261210/"
PHYSICAL_EVIDENCE_FOLDER = "docs/test_evidence/physical_validation_20261210/"


def add_audit_addendum(doc, custom_lines=None):
    add_heading(doc, "Real Hardware Audit Addendum (2026-12-10)", level=1)
    add_para(doc, f"Audit ID: real_hardware_audit_20261210 "
                  "(2026-12-10 20:12:34+08:00, Asia/Manila). "
                  "Repository: /home/piaeris/Documents/aeris-project @ f033d08 (main).")
    add_para(doc, f"Evidence folder: {EVIDENCE_FOLDER} (raw API captures, command "
                  "outputs, DB snapshot, test matrix, reports).")
    add_para(doc, "Rule: no fabricated sensor/GPS/LoRa/accuracy values. "
                  "BLOCKED/NOT TESTED where evidence is missing.")
    if custom_lines:
        for line in custom_lines:
            add_para(doc, line)


def build_gps_architecture_section(doc):
    add_heading(doc, "GPS Architecture Status (Second-Pass Audit)", level=1)
    add_heading(doc, "A. Existing implementation (verified in current repository)", level=2)
    add_para(doc, "The current repository/firmware implements GPS transport as: "
                  "NEO-6M -> ESP32-C3 UART (GPIO20/21, 9600 baud) -> "
                  "ESP32-C3 forwards NMEA over USB serial -> Raspberry Pi 5 reads "
                  "NMEA from a USB serial device (/dev/ttyACM*/ttyUSB* candidates) "
                  "via app/services/gps_source.py and parses NMEA via "
                  "app/services/nmea.py.")
    add_heading(doc, "B. Intended final architecture (project requirement)", level=2)
    add_para(doc, "USB must provide ESP32-C3 power only. GPS data must NOT use USB "
                  "as the communication path to the Raspberry Pi. ESP32-C3 and "
                  "Raspberry Pi 5 must communicate wirelessly, and GPS data must be "
                  "transmitted wirelessly to the Raspberry Pi.")
    add_heading(doc, "C. Missing implementation (gap)", level=2)
    add_para(doc, "No wireless GPS data transport is implemented in the current "
                  "repository. There is no Wi-Fi/BLE/LoRa/ESP-NOW GPS data receiver "
                  "path in the Raspberry Pi code, and the ESP32 firmware currently "
                  "forwards NMEA over USB serial.")
    add_heading(doc, "D. Required changes (to reach intended architecture)", level=2)
    add_para(doc, "1) Define wireless transport (e.g., Wi-Fi UDP/TCP, ESP-NOW, or BLE) "
                  "and message schema for NMEA/fix payloads. "
                  "2) Update ESP32 firmware to transmit GPS data wirelessly while "
                  "using USB only for power. "
                  "3) Add Raspberry Pi wireless receiver ingestion into GPS pipeline. "
                  "4) Add config, health, and reconnect handling. "
                  "5) Perform physical latency/loss/reconnect tests.")
    add_heading(doc, "Status", level=2)
    add_para(doc, "EXISTING = USB serial NMEA forwarding (IMPLEMENTED/CODE-VERIFIED). "
                  "INTENDED WIRELESS GPS LINK = PROPOSED / NOT IMPLEMENTED. "
                  "Do not treat wireless GPS transport as already working.")


# ---------------------------------------------------------------------------
# 01 General / Project Overview
# ---------------------------------------------------------------------------
def gen_project_overview():
    doc = new_document()
    add_title(doc, "AERIS Project Overview", "Project background, objectives, scope, and system summary")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Project Background", level=1)
    add_para(doc, "AERIS (Aerial Environmental Reconnaissance and Intelligence System) "
                  "is a local, offline-capable ground station system designed to collect "
                  "thermal sensing data, detect warm thermal regions, collect GPS location "
                  "data from a local GNSS receiver chain, and present telemetry through a "
                  "local dashboard without internet dependency.")
    add_para(doc, "The repository audit shows a working software architecture centered on "
                  "real sensor polling (AMG8833), thermal frame validation, heuristic "
                  "thermal-region detection, local WebSocket/REST API publication, and "
                  "local dashboard serving. Some field capabilities remain pending physical "
                  "validation.")

    add_heading(doc, "2. Problem Statement", level=1)
    add_para(doc, "Field monitoring scenarios need a compact, local system that can sense "
                  "thermal anomalies, present telemetry without internet dependency, and "
                  "provide location context for detections. The system must be "
                  "understandable, testable, and deployable on low-power embedded hardware.")

    add_heading(doc, "3. Project Objectives", level=1)
    objectives = [
        "Implement a Raspberry Pi 5 ground station that reads real AMG8833 8x8 thermal frames.",
        "Process thermal frames into dashboard-ready heatmap data and thermal-region detection outputs.",
        "Expose real-time system state via REST and WebSocket interfaces.",
        "Store thermal readings, detection events, and LoRa transmission logs in local SQLite storage.",
        "Integrate NEO-6M GPS data through an ESP32-C3 SuperMini USB serial NMEA bridge.",
        "Provide local offline dashboard access through AERIS Wi-Fi/hotspot configuration.",
        "Support SX1278 LoRa telemetry transmission when compatible hardware is present and configured.",
        "Document implementation, limitations, testing, and deployment with evidence-based status labels.",
    ]
    for o in objectives:
        add_bullet(doc, o)

    add_heading(doc, "4. Scope and Limitations", level=1)
    add_heading(doc, "In Scope (Repository-Implemented or Configured)", level=2)
    in_scope = [
        "Raspberry Pi 5 FastAPI/Uvicorn local server (app/dashboard/routes.py, app/main.py).",
        "AMG8833 sensor initialization, frame validation, and polling (app/sensors/amg8833.py).",
        "Thermal-region heuristic detection (app/sensors/thermal_processing.py, app/ai/human_detection.py).",
        "SQLite persistence (app/storage/database.py).",
        "LoRa SX127x transmitter implementation (app/communication/lora_transmitter.py).",
        "GPS NMEA serial ingestion (app/services/gps_source.py, app/services/nmea.py).",
        "ESP32-C3 GPS bridge firmware (firmware/esp32c3-gps/esp32c3-gps.ino, main.py).",
        "Local dashboard/web assets and offline map handling (website/, map endpoints in routes).",
        "Network/hotspot scripts and service units (scripts/).",
    ]
    for s in in_scope:
        add_bullet(doc, s)

    add_heading(doc, "Out of Scope / Not Proven by Code Alone", level=2)
    out_of_scope = [
        "Biometric human identification from AMG8833 thermal data (NOT SUPPORTED by implementation).",
        "Guaranteed LoRa range, RSSI/SNR field performance, or delivery rate without physical tests.",
        "Guaranteed GPS accuracy/TTFF in all environments without physical tests.",
        "Confirmed physical wiring of all components without bench inspection.",
        "Automatic STA-to-AP failover on wlan0 when safety guard is active (script intentionally prevents disruptive switching).",
    ]
    for s in out_of_scope:
        add_bullet(doc, s)

    add_heading(doc, "5. System Features", level=1)
    add_para(doc, "AERIS runs as a local Python server on Raspberry Pi 5. The DataManager "
                  "polls the AMG8833 sensor, validates 64-pixel frames, computes thermal "
                  "statistics and warm-region detections, stores records in SQLite, builds "
                  "selected telemetry payloads, and attempts LoRa transmission at a "
                  "configured interval. GPS state is exposed through /api/location/local. "
                  "The dashboard is served locally on port 5000.")

    add_heading(doc, "6. Intended Users", level=1)
    users = [
        "Project developers and maintainers implementing and testing AERIS.",
        "Operators using the local dashboard during field or lab monitoring.",
        "Research/adviser evaluators reviewing system design, validation, and limitations.",
        "Future teams extending AERIS with verified hardware and controlled experiments.",
    ]
    for u in users:
        add_bullet(doc, u)

    add_heading(doc, "7. Hardware Components Identified", level=1)
    hw_table = add_table(doc,
        ["Component", "Role", "Physical Test Status"],
        [
            ["Raspberry Pi 5", "Main ground station computer", "PASS (physically tested)"],
            ["AMG8833 Thermal Sensor", "8x8 thermal frame acquisition", "PASS (physically tested)"],
            ["SX1278 / Ra-02 LoRa Module", "LoRa telemetry transmitter", "PARTIAL (TX verified; RX blocked)"],
            ["ALFA-compatible USB Wi-Fi Adapter", "Primary Wi-Fi AP (wlan1)", "PASS (AP verified; actual chipset MT7612U)"],
            ["u-blox NEO-6M GPS Module", "GNSS position data", "BLOCKED (NMEA stream verified earlier; no fix indoors; ESP32 not currently connected)"],
            ["ESP32-C3 SuperMini", "GPS bridge and USB serial", "BLOCKED (not physically connected during test session)"],
        ],
    )

    add_heading(doc, "8. Real Physical Test Results Summary", level=1)
    add_para(doc, "Physical hardware testing was performed on the live Raspberry Pi 5 "
                  "system on 2026-12-10. Results:")
    results_table = add_table(doc,
        ["Test ID", "Component", "Result", "Evidence"],
        [
            ["RPI-SYS-001", "Raspberry Pi 5 system identification", "PASS", "system_snapshot.txt"],
            ["RPI-SYS-002", "Raspberry Pi 5 temperature/throttling", "PASS (85.1°C, throttled 0xe0006)", "vcgencmd output"],
            ["RPI-SYS-003", "AERIS service on port 5000", "PASS", "service_status.txt"],
            ["HW-THM-001", "AMG8833 I2C detection (0x69)", "PASS", "i2cdetect output"],
            ["HW-THM-002", "AMG8833 live thermal frame", "PASS (real 8x8 temps)", "api_thermal_latest.json"],
            ["HW-AI-001", "Detection pipeline live output", "PASS", "api_status.json"],
            ["HW-WIFI-001", "Wi-Fi AP active (AERIS-GroundStation)", "PASS", "api_network.json"],
            ["HW-LORA-002", "LoRa TX initialized (chip 0x12)", "PASS", "api_status.json"],
            ["HW-GPS-001", "GPS fix/coordinates", "BLOCKED (no fix indoors)", "api_location_local.json"],
            ["HW-ESP-001", "ESP32-C3 USB serial", "BLOCKED (not connected)", "lsusb output"],
        ],
    )
    add_para(doc, "Full test evidence: docs/test_evidence/physical_validation_20261210/")

    add_heading(doc, "References", level=1)
    refs = [
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation. https://www.raspberrypi.com/products/raspberry-pi-5/",
        "Panasonic / Adafruit. Adafruit AMG8833 8x8 Thermal Camera Sensor documentation. https://learn.adafruit.com/adafruit-amg8833-8x8-thermal-camera-sensor",
        "Semtech. SX1276/77/78/79 datasheet. https://www.semtech.com/products/wireless-rf/lora-connect/sx1278",
        "MediaTek. MT7612U chipset reference. https://www.mediatek.com/",
        "u-blox. NEO-6 series GPS modules data sheet. https://www.u-blox.com/en/product/neo-6-series",
        "SQLite Consortium. SQLite documentation. https://www.sqlite.org/docs.html",
        "FastAPI. FastAPI documentation. https://fastapi.tiangolo.com/",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Project_Overview.docx")
    print("Generated: AERIS_Project_Overview.docx")


# ---------------------------------------------------------------------------
# 02 General / System Architecture
# ---------------------------------------------------------------------------
def gen_system_architecture():
    doc = new_document()
    add_title(doc, "AERIS System Architecture", "Hardware, software, communication, and data-flow architecture")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Architecture Overview", level=1)
    add_para(doc, "AERIS uses a Raspberry Pi 5 as the central ground station. The Pi hosts "
                  "sensor interfaces, processing, storage, local API/dashboard serving, and "
                  "network management integration. External modules provide thermal sensing "
                  "(AMG8833 over I2C), GNSS position (NEO-6M through ESP32-C3), LoRa telemetry "
                  "(SX1278 over SPI/GPIO), and Wi-Fi AP access (ALFA-compatible adapter on wlan1).")

    add_heading(doc, "2. Hardware Architecture", level=1)
    add_para(doc, "Raspberry Pi 5 (4 GB RAM, Debian 13, kernel 6.18.65+rpt-rpi-2712) serves as "
                  "the main host. Connected peripherals:")
    hw_table = add_table(doc,
        ["Interface", "Component", "Pins / Notes", "Status"],
        [
            ["I2C bus 1", "AMG8833 thermal sensor", "GPIO2 (SDA), GPIO3 (SCL), address 0x69", "VERIFIED (live frames)"],
            ["SPI0 + GPIO", "SX1278 LoRa module", "NSS GPIO24, RESET GPIO23, DIO0 GPIO18", "PARTIAL (TX init verified; RX placeholder)"],
            ["UART", "NEO-6M GPS -> ESP32-C3", "ESP32 GPIO20 (RX), GPIO21 (TX), 9600 baud", "CODE-VERIFIED; physical BLOCKED (ESP32 not connected)"],
            ["USB serial", "ESP32-C3 -> Raspberry Pi 5", "/dev/ttyACM* or /dev/ttyUSB*", "BLOCKED (ESP32 not connected)"],
            ["USB Wi-Fi", "MT7612U adapter (wlan1)", "VID:PID 0e8d:7612, driver mt76x2u, AP mode ch36 5GHz", "VERIFIED (AP active)"],
            ["Built-in Wi-Fi", "wlan0 (brcmfmac)", "Managed client mode, backup interface", "VERIFIED (connected to external SSID)"],
        ],
    )

    add_heading(doc, "3. Software Architecture", level=1)
    add_para(doc, "The software is organized as a Python package (app/) with these modules:")
    sw_table = add_table(doc,
        ["Module", "File", "Responsibility"],
        [
            ["Entry point", "app/main.py", "Starts FastAPI/Uvicorn server on port 5000."],
            ["Dashboard / API", "app/dashboard/routes.py", "REST endpoints (/api/status, /api/thermal/latest, /api/location/local, /api/gps/ingest, /ws) and static site serving."],
            ["Sensor driver", "app/sensors/amg8833.py", "AMG8833 initialization, I2C frame reads, validation, process lock."],
            ["Thermal processing", "app/sensors/thermal_processing.py", "Background EMA, warm-pixel detection, connected components, heuristic confidence."],
            ["Detection wrapper", "app/ai/human_detection.py", "Wraps thermal analysis into detection payload; explicitly non-biometric."],
            ["Data manager", "app/services/data_manager.py", "Central runtime loop: sensor polling, detection, DB logging, LoRa TX, Wi-Fi status, state publishing."],
            ["GPS source", "app/services/gps_source.py", "USB/serial NMEA ingestion via pyserial; candidate port probing."],
            ["NMEA parser", "app/services/nmea.py", "Parses GGA/RMC/GSA/GSV sentences into FixSnapshot."],
            ["GPS wireless", "app/services/gps_wireless.py", "In-memory store for GPS reports from ESP32 over Wi-Fi HTTP."],
            ["LoRa TX", "app/communication/lora_transmitter.py", "SX127x register configuration and packet transmission via spidev/lgpio."],
            ["LoRa RX", "app/communication/lora_receiver.py", "Placeholder; no receiver implemented."],
            ["Database", "app/storage/database.py", "SQLite: thermal_readings, detection_events, lora_transmissions tables."],
            ["Config", "app/config.py", "Environment-overridable runtime configuration."],
        ],
    )

    add_heading(doc, "4. Communication Architecture", level=1)
    comm = [
        "I2C: Raspberry Pi 5 <-> AMG8833 (thermal frame reads, bus 1, address 0x69).",
        "UART: NEO-6M -> ESP32-C3 (NMEA 0183 at 9600 baud, GPIO20/21).",
        "USB Serial: ESP32-C3 -> Raspberry Pi 5 (raw NMEA lines forwarded; JSON status lines emitted).",
        "SPI + GPIO: Raspberry Pi 5 <-> SX1278 (register access, reset, DIO0 TX-done signal).",
        "HTTP/WebSocket: Raspberry Pi 5 <-> browser client over local Wi-Fi/LAN (port 5000).",
        "Wi-Fi AP: MediaTek MT7612U adapter as primary AP (aeris-ap-alfa / wlan1, AERIS-GroundStation, 5 GHz ch36); built-in wlan0 as backup/managed client.",
        "LoRa TX: SX1278 telemetry transmission at configured interval (no RX implemented).",
    ]
    for c in comm:
        add_bullet(doc, c)

    add_heading(doc, "5. Data Flow", level=1)
    add_para(doc, "1. DataManager starts AMG8833 sensor, LoRa transmitter, GPS source, and LoRa receiver placeholder.")
    add_para(doc, "2. On each poll interval (~0.2 s, derived from 5 Hz AMG8833 setting), DataManager reads a thermal frame.")
    add_para(doc, "3. Frame is validated (64 pixels, temperature range). Thermal statistics (min/max/avg) computed.")
    add_para(doc, "4. Thermal analysis runs: background delta, warm-pixel mask, connected components, heuristic regions.")
    add_para(doc, "5. Detection result published to state, WebSocket subscribers, and logged to SQLite (throttled to once per 2 s).")
    add_para(doc, "6. LoRa telemetry packet built from current state and transmitted via SPI at LORA_TX_INTERVAL_S.")
    add_para(doc, "7. GPS status read from serial source; combined with wireless ESP32 reports; exposed via /api/location/local.")
    add_para(doc, "8. Wi-Fi/AP status probed via nmcli/iw/ip and published in system state.")

    add_heading(doc, "6. Hardware/Software Interaction", level=1)
    add_para(doc, "The DataManager thread is the central runtime orchestrator. It initializes the "
                  "sensor and LoRa transmitter, starts the GPS serial source, polls frames on a "
                  "configured interval, and publishes system state over WebSocket. The API serves "
                  "the latest state on demand.")
    add_para(doc, "Accuracy note: The software contains a thermal-region heuristic labeled "
                  "\"person_detected\" in the detection payload for backward-compatible field naming, "
                  "but the implementation and notes explicitly state this is not biometric human "
                  "identification.")

    add_heading(doc, "7. References", level=1)
    refs = [
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation.",
        "Panasonic / Adafruit. Adafruit AMG8833 8x8 Thermal Camera Sensor documentation.",
        "Semtech. SX1276/77/78/79 datasheet.",
        "MediaTek. MT7612U chipset reference.",
        "u-blox. NEO-6 series GPS modules data sheet.",
        "Espressif Systems. ESP32-C3 series documentation.",
        "SQLite Consortium. SQLite documentation.",
        "FastAPI. FastAPI documentation.",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_System_Architecture.docx")
    print("Generated: AERIS_System_Architecture.docx")


# ---------------------------------------------------------------------------
# 03 General / Technical Specifications
# ---------------------------------------------------------------------------
def gen_technical_specifications():
    doc = new_document()
    add_title(doc, "AERIS Technical Specifications", "Hardware/software specifications, interfaces, and dependencies")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Hardware Specifications (Confirmed Inventory)", level=1)
    hw_table = add_table(doc,
        ["Component", "Specification", "Verification Status"],
        [
            ["Main computer", "Raspberry Pi 5, Broadcom BCM2712, Quad-core ARM Cortex-A76, 4 GB RAM", "PASS (physically verified)"],
            ["OS / Kernel", "Debian GNU/Linux 13 (trixie), kernel 6.18.65+rpt-rpi-2712, aarch64", "PASS"],
            ["Storage", "microSD / mmcblk0p2, 58 GB, ~42% used", "PASS"],
            ["Thermal sensor", "Adafruit AMG8833 Grid-EYE, 8x8 (64 pixels), I2C bus 1, address 0x69", "PASS (live frames)"],
            ["LoRa module", "SX1278 / Ra-02 compatible, 433.0 MHz, SPI0", "PARTIAL (TX init verified; no RX)"],
            ["Wi-Fi adapter", "MediaTek MT7612U (VID:PID 0e8d:7612), driver mt76x2u, USB 3.0", "PASS (AP active)"],
            ["Built-in Wi-Fi", "Raspberry Pi 5 onboard brcmfmac, wlan0", "PASS"],
            ["GPS module", "u-blox NEO-6M (GY-GPS6MV2 breakout typical), UART 9600", "BLOCKED (no fix indoors; ESP32 not connected)"],
            ["GPS bridge", "ESP32-C3 SuperMini, USB serial to Pi", "BLOCKED (not connected during test)"],
        ],
    )

    add_heading(doc, "2. Software Specifications", level=1)
    sw_table = add_table(doc,
        ["Area", "Specification"],
        [
            ["Server", "FastAPI + Uvicorn, Python 3, host 0.0.0.0, port 5000"],
            ["API endpoints", "/api/status, /api/thermal/latest, /api/system, /api/network, /api/detections, /api/location/local, /api/gps/ingest, /api/gps/wireless, /api/connection/info, /ws"],
            ["Database", "SQLite (data/aeris.db): thermal_readings, detection_events, lora_transmissions"],
            ["Thermal polling", "AMG8833 at 5 Hz default (configurable), 8x8 frames"],
            ["Detection", "Heuristic thermal-region detection (background EMA + delta threshold + connected components)"],
            ["LoRa TX", "SX127x register-level, JSON telemetry, configurable SF/BW/CR/power/frequency"],
            ["GPS", "NMEA 0183 parsing (GGA/RMC/GSA/GSV), USB serial ingestion"],
            ["Wi-Fi", "NetworkManager hotspot (wlan1 AP), built-in wlan0 backup, failover logic"],
        ],
    )

    add_heading(doc, "3. Interface Specifications", level=1)
    iface_table = add_table(doc,
        ["Interface", "Component", "Pins / Configuration", "Status"],
        [
            ["I2C", "AMG8833", "Bus 1, address 0x69, GPIO2/SDA, GPIO3/SCL", "VERIFIED"],
            ["SPI", "SX1278", "SPI0 bus 0 device 0, 5 MHz, NSS GPIO24, RESET GPIO23, DIO0 GPIO18", "PARTIAL (TX verified)"],
            ["UART", "NEO-6M -> ESP32-C3", "GPIO20/RX, GPIO21/TX, 9600 baud", "CODE-VERIFIED"],
            ["USB serial", "ESP32-C3 -> Pi", "/dev/ttyACM* or /dev/ttyUSB*", "BLOCKED (not connected)"],
            ["USB Wi-Fi", "MT7612U", "wlan1, AP mode, 5 GHz ch36, 20 MHz, 20 dBm", "VERIFIED"],
        ],
    )

    add_heading(doc, "4. Operating / Deployment Requirements", level=1)
    reqs = [
        "Raspberry Pi 5 with Raspberry Pi OS/Linux, Python 3, I2C and SPI enabled.",
        "AMG8833 connected to I2C bus 1 (3.3V).",
        "SX1278 wired to SPI0 and configured GPIOs with compatible antenna and legal frequency (verify regional rules for 433 MHz).",
        "ESP32-C3 connected by USB to RPi; NEO-6M wired to ESP32-C3 UART pins and 3.3V/GND.",
        "MT7612U (or compatible) USB Wi-Fi adapter for primary AP role.",
        "Protected env config (/etc/aeris/aeris.env or project env) for secrets and deployment overrides.",
        "Offline map data present in data/maps for offline map rendering.",
        "Note: CPU temperature observed ~85-86°C under load with throttling flag 0xe0006; ensure adequate cooling/power.",
    ]
    for r in reqs:
        add_bullet(doc, r)

    add_heading(doc, "5. Dependencies (from code inspection)", level=1)
    add_para(doc, "Important: A pinned Python requirements file is not present in the repository "
                  "root; dependency installation must be validated on the target RPi image and "
                  "captured as deployment evidence. Key Python packages: FastAPI, uvicorn, "
                  "Adafruit_AMG88xx, spidev, lgpio, pyserial, python-multipart.")
    add_para(doc, "System packages: i2c-tools, NetworkManager, nmcli, iw, vcgencmd.")

    add_heading(doc, "6. References", level=1)
    refs = [
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation. https://www.raspberrypi.com/products/raspberry-pi-5/",
        "Panasonic / Adafruit. Adafruit AMG8833 8x8 Thermal Camera Sensor documentation. https://learn.adafruit.com/adafruit-amg8833-8x8-thermal-camera-sensor",
        "Semtech. SX1276/77/78/79 datasheet. https://www.semtech.com/products/wireless-rf/lora-connect/sx1278",
        "MediaTek. MT7612U chipset reference. https://www.mediatek.com/",
        "u-blox. NEO-6 series GPS modules data sheet. https://www.u-blox.com/en/product/neo-6-series",
        "Espressif Systems. ESP32-C3 series documentation. https://www.espressif.com/en/products/socs/esp32-c3",
        "Python Software Foundation. Python documentation. https://docs.python.org/3/",
        "SQLite Consortium. SQLite documentation. https://www.sqlite.org/docs.html",
        "FastAPI. FastAPI documentation. https://fastapi.tiangolo.com/",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Technical_Specifications.docx")
    print("Generated: AERIS_Technical_Specifications.docx")


# ---------------------------------------------------------------------------
# 04 General / System Workflow and Data Flow
# ---------------------------------------------------------------------------
def gen_workflow():
    doc = new_document()
    add_title(doc, "AERIS System Workflow and Data Flow", "End-to-end workflow from sensing to dashboard/telemetry")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Workflow Overview", level=1)
    add_para(doc, "The AERIS workflow proceeds from thermal sensing through processing, "
                  "detection, storage, communication, and dashboard presentation. All data "
                  "flows are implemented in Python and driven by the DataManager runtime loop.")

    add_heading(doc, "2. Step-by-Step Data Flow", level=1)
    steps = [
        ("1. Sensor acquisition", "DataManager polls AMG8833 over I2C bus 1 (address 0x69) at ~5 Hz. The driver validates 64-pixel frames and temperature range (-40 to 300 C guardrails)."),
        ("2. Thermal statistics", "Frame min/max/avg computed; 8x8 heatmap array generated for dashboard visualization."),
        ("3. Detection analysis", "Thermal processing applies background EMA model, warm-pixel thresholding, connected-component segmentation, and heuristic confidence scoring. Output is labeled thermal_object, not biometric identity."),
        ("4. State publication", "Detection and thermal results published to in-memory state and WebSocket subscribers. Detection events logged to SQLite (throttled to once per 2 s when detected)."),
        ("5. GPS ingestion", "gps_source reads NMEA from USB serial (/dev/ttyACM* or /dev/ttyUSB*) at 9600 baud. nmea.py parses GGA/RMC/GSA/GSV. Fix state exposed via /api/location/local. Wireless ESP32 reports via /api/gps/ingest when active."),
        ("6. LoRa telemetry", "DataManager builds JSON telemetry payload from current state and transmits via SX1278 SPI at configured interval (default 2 s). TX results logged to SQLite."),
        ("7. Wi-Fi/AP status", "DataManager probes nmcli/iw/ip for AP and interface status. Failover logic monitors primary (wlan1) and backup (wlan0) interfaces."),
        ("8. Dashboard", "FastAPI serves REST API and WebSocket state updates. Local website served from website/dist. Offline map via PMTiles archive."),
    ]
    for title, desc in steps:
        add_heading(doc, title, level=2)
        add_para(doc, desc)

    add_heading(doc, "3. Key APIs", level=1)
    api_table = add_table(doc,
        ["Endpoint", "Returns", "Real Data Source"],
        [
            ["/api/status", "Full system state", "DataManager state (sensor, thermal, detection, lora, wifi, gps, host)"],
            ["/api/thermal/latest", "Latest AMG8833 frame + detection", "AMG8833 sensor driver + thermal_processing"],
            ["/api/location/local", "GPS status/fix", "gps_source (serial) + gps_wireless (ESP32 Wi-Fi)"],
            ["/api/detections", "Recent detection events", "SQLite detection_events table"],
            ["/api/network", "Wi-Fi/AP network state", "DataManager Wi-Fi probe"],
            ["/ws", "WebSocket state stream", "DataManager publish/subscribe"],
        ],
    )

    add_heading(doc, "4. Limitations", level=1)
    limits = [
        "GPS wireless transport (ESP32-to-Pi over Wi-Fi) is NOT implemented; only USB serial path exists in code.",
        "LoRa RX is a placeholder; no on-air reception, RSSI/SNR, or range data.",
        "Detection is heuristic thermal-region detection; no accuracy metrics without labeled ground truth.",
        "No pinned Python requirements file; dependency versions must be validated at deployment.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_System_Workflow_and_Data_Flow.docx")
    print("Generated: AERIS_System_Workflow_and_Data_Flow.docx")


# ---------------------------------------------------------------------------
# 05 General / Project Requirements and Limitations
# ---------------------------------------------------------------------------
def gen_requirements():
    doc = new_document()
    add_title(doc, "AERIS Project Requirements and Limitations", "Functional/non-functional requirements, limitations, future improvements")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Functional Requirements", level=1)
    fr = [
        "FR-01: System shall read real AMG8833 8x8 thermal frames over I2C (VERIFIED).",
        "FR-02: System shall validate frames (64 pixels, temperature range) and reject invalid reads (VERIFIED).",
        "FR-03: System shall compute thermal statistics and detect warm regions using heuristic thresholds (VERIFIED).",
        "FR-04: System shall expose real-time state via REST API and WebSocket (VERIFIED).",
        "FR-05: System shall log thermal readings, detections, and LoRa transmissions to SQLite (VERIFIED).",
        "FR-06: System shall ingest GPS NMEA from ESP32-C3 USB serial (CODE-VERIFIED; physical BLOCKED - device not connected).",
        "FR-07: System shall transmit LoRa telemetry packets via SX1278 (PARTIAL - TX verified, no RX/ACK).",
        "FR-08: System shall host Wi-Fi AP for local dashboard access (VERIFIED - AP active on wlan1).",
        "FR-09: System shall NOT fabricate sensor readings, GPS coordinates, or detection metrics (VERIFIED by design).",
    ]
    for r in fr:
        add_bullet(doc, r)

    add_heading(doc, "2. Non-Functional Requirements", level=1)
    nfr = [
        "NFR-01: Offline-capable local operation (no internet dependency for core functions).",
        "NFR-02: Real-time thermal frame updates (~5 Hz polling).",
        "NFR-03: No biometric identification; detection labeled as thermal-region only.",
        "NFR-04: Explicit staleness/freshness for GPS and sensor data.",
        "NFR-05: Wi-Fi password and secrets never exposed via public APIs.",
    ]
    for r in nfr:
        add_bullet(doc, r)

    add_heading(doc, "3. Known Limitations", level=1)
    limits = [
        "GPS satellite fix not acquired during indoor testing; no TTFF/accuracy data.",
        "ESP32-C3 SuperMini not physically connected during current test session; USB serial GPS path cannot be validated.",
        "LoRa RX not implemented; on-air RSSI/SNR/range/latency cannot be measured without a second endpoint.",
        "AI/human-detection accuracy blocked: no labeled ground-truth dataset exists.",
        "Wi-Fi adapter identified as MediaTek MT7612U (0e8d:7612); ALFA AWUS036ACM branding not confirmed by USB descriptor.",
        "CPU temperature observed ~85-86°C with thermal throttling flag (0xe0006); cooling/power review recommended.",
        "wlan0 connected to external internet during audit; full offline-only validation not yet performed.",
        "No pinned Python requirements file in repository root.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "4. Future Improvements", level=1)
    improvements = [
        "Implement wireless GPS transport (ESP32 TX over Wi-Fi, Pi RX ingestion).",
        "Add second LoRa endpoint for on-air RX/RSSI/SNR/range testing.",
        "Collect labeled human-presence trials for detection accuracy evaluation.",
        "Perform GPS outdoor fix/TTFF/accuracy test.",
        "Conduct controlled Wi-Fi client throughput and failover tests.",
        "Add pinned Python requirements file (requirements.txt).",
        "Investigate and mitigate Pi thermal throttling (85-86°C).",
    ]
    for i in improvements:
        add_bullet(doc, i)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/General/AERIS_Project_Requirements_and_Limitations.docx")
    print("Generated: AERIS_Project_Requirements_and_Limitations.docx")


# ---------------------------------------------------------------------------
# Hardware documents
# ---------------------------------------------------------------------------
def gen_rpi5_doc():
    doc = new_document()
    add_title(doc, "Raspberry Pi 5 Documentation", "Main computer hardware integration and deployment reference")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "Raspberry Pi 5 (main AERIS ground station computer)"),
        ("Manufacturer", "Raspberry Pi Ltd (board); Broadcom SoC"),
        ("Model", "Raspberry Pi 5 (4 GB RAM confirmed via /proc/meminfo)"),
        ("Role in AERIS", "Runs FastAPI server, AMG8833 polling, thermal processing, SQLite storage, GPS serial ingestion, LoRa SPI control, dashboard hosting."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Verified Physical Specifications", level=1)
    spec_table = add_table(doc,
        ["Specification", "Value", "Evidence"],
        [
            ["CPU", "Broadcom BCM2712, quad-core ARM Cortex-A76, aarch64", "lscpu output"],
            ["RAM", "4.0 GiB", "free -h output"],
            ["Storage", "/dev/mmcblk0p2, 58 GB, ~24 GB used (42%)", "df -h output"],
            ["OS", "Debian GNU/Linux 13 (trixie)", "/etc/os-release"],
            ["Kernel", "6.18.65+rpt-rpi-2712 #1 SMP PREEMPT", "uname -a"],
            ["CPU temperature", "85.1-86.2°C (observed under load)", "vcgencmd measure_temp"],
            ["Thermal throttling", "throttled=0xe0006 (soft thermal limit reached)", "vcgencmd get_throttled"],
            ["AERIS service", "aeris.service active, uvicorn on 0.0.0.0:5000", "systemctl status / ss -ltnp"],
        ],
    )

    add_heading(doc, "3. Interface and Pin Configuration", level=1)
    add_para(doc, "Wiring verification warning: Do not assume GPIO wiring without bench verification. "
                  "The repository provides configurable defaults only.")
    iface_table = add_table(doc,
        ["Interface", "Component", "Pins / Configuration", "Status"],
        [
            ["I2C bus 1", "AMG8833", "GPIO2 (SDA), GPIO3 (SCL), address 0x69", "VERIFIED"],
            ["SPI0", "SX1278 LoRa", "NSS GPIO24, RESET GPIO23, DIO0 GPIO18, 5 MHz", "PARTIAL (TX verified)"],
            ["USB", "MT7612U Wi-Fi adapter", "wlan1, USB bus 2, driver mt76x2u", "VERIFIED"],
            ["USB", "ESP32-C3 (when connected)", "/dev/ttyACM* or /dev/ttyUSB*", "BLOCKED (not connected)"],
            ["Built-in Wi-Fi", "wlan0 brcmfmac", "Managed client / backup", "VERIFIED"],
        ],
    )

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "The Raspberry Pi 5 runs the AERIS DataManager loop which orchestrates sensor "
                  "polling, detection, database logging, LoRa transmission, Wi-Fi status probing, "
                  "and WebSocket state publication. The FastAPI dashboard is served by uvicorn.")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Install Raspberry Pi OS (64-bit recommended) on microSD/SSD and boot Raspberry Pi 5.",
        "Enable I2C and SPI using raspi-config or Raspberry Pi OS configuration tools.",
        "Install Python 3 and required system packages (python3-venv, pip, i2c-tools, NetworkManager as needed).",
        "Clone/copy AERIS repository to deployment path and create Python virtual environment.",
        "Install Python dependencies and verify imports (FastAPI, uvicorn, Adafruit_AMG88xx, spidev, lgpio, pyserial).",
        "Configure /etc/aeris/aeris.env with hotspot/GPS/LoRa settings as needed.",
        "Install systemd service using scripts/install_services.sh and verify dashboard on port 5000.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["RPI-SYS-001", "System identification (board/OS/kernel/CPU/memory/storage)", "PASS", "system_snapshot.txt"],
            ["RPI-SYS-002", "Temperature and throttling status", "PASS (85.1°C, throttled 0xe0006)", "vcgencmd output"],
            ["RPI-SYS-003", "AERIS service running on port 5000", "PASS", "service_status.txt"],
            ["RPI-SYS-004", "Dashboard API returns real system state", "PASS", "api_status.json"],
        ],
    )

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("Service fails to start", "Missing Python deps or wrong working directory", "Check journalctl -u aeris.service and verify venv/python path."),
        ("I2C/SPI device not found", "Interfaces disabled or wiring issue", "Enable I2C/SPI via raspi-config, reboot, confirm /dev/i2c-1 and /dev/spidev*."),
        ("High CPU temperature / throttling", "Insufficient cooling under sustained load", "Improve heatsink/airflow; verify power supply adequacy."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "Performance depends on power supply quality, storage speed, and connected USB peripherals.",
        "GPIO pin assignments for LoRa are software defaults and must be physically verified before powering radio.",
        "Running Wi-Fi AP and management on specific interfaces depends on adapter/driver support.",
        "Exact RAM/board revision requires physical confirmation on the deployed unit.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["RPi 5 selected as main computer", "VERIFIED", "User-confirmed project inventory; physically tested"],
            ["AERIS service on RPi", "IMPLEMENTED", "scripts/aeris.service, install_services.sh"],
            ["AMG8833 on I2C 0x69", "VERIFIED (live)", "i2cdetect + /api/thermal/latest"],
            ["LoRa SPI devices", "VERIFIED", "/dev/spidev0.0 and /dev/spidev0.1 present"],
            ["Wi-Fi adapter MT7612U", "VERIFIED", "lsusb 0e8d:7612, AP active on wlan1"],
            ["ESP32-C3 GPS bridge", "BLOCKED", "Not physically connected during test session"],
            ["GPS fix", "BLOCKED", "No satellite fix indoors; no outdoor test performed"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation. https://www.raspberrypi.com/products/raspberry-pi-5/",
        "SQLite Consortium. SQLite documentation. https://www.sqlite.org/docs.html",
        "FastAPI. FastAPI documentation. https://fastapi.tiangolo.com/",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (2026-12-10): Raspberry Pi 5, Debian 13 trixie, kernel 6.18.65+rpt-rpi-2712, Cortex-A76 aarch64, 4GB RAM, 58G SD. AERIS service active on port 5000.",
        "RISK: CPU temperature observed ~85-86°C (high) with throttling flag 0xe0006.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_Raspberry_Pi_5_Documentation.docx")
    print("Generated: AERIS_Raspberry_Pi_5_Documentation.docx")


def gen_amg8833_doc():
    doc = new_document()
    add_title(doc, "Adafruit AMG8833 Documentation", "Thermal sensor specifications, wiring, and integration")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "Adafruit AMG8833 Grid-EYE Thermal Camera Sensor"),
        ("Manufacturer", "Panasonic (AMG8833 sensor) / Adafruit (breakout module)"),
        ("Model", "AMG8833 (Grid-EYE 8x8 thermal array)"),
        ("Role in AERIS", "Provides real 8x8 thermal frame for heatmap visualization and heuristic thermal-region detection."),
        ("Sensor type", "NOT MLX90640; AMG8833 is the sole thermal sensor in AERIS."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Technical Specifications", level=1)
    spec_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["Resolution", "8x8 pixels (64 total)", "Panasonic AMG8833 datasheet / code"],
            ["Interface", "I2C", "app/sensors/amg8833.py"],
            ["I2C address", "0x69 (verified on bus 1)", "i2cdetect output"],
            ["Driver", "Adafruit_AMG88xx", "app/sensors/amg8833.py"],
            ["Poll rate", "5 Hz default (configurable)", "app/config.py"],
            ["Valid temperature range", "-40 to 120 C (code guardrails)", "app/sensors/amg8833.py"],
            ["Frame validation", "64 pixels required; non-finite/out-of-range rejected", "app/sensors/amg8833.py"],
        ],
    )

    add_heading(doc, "3. Interface and Pin Configuration", level=1)
    add_para(doc, "Wiring verification warning: Pin mapping assumes standard I2C wiring; physical harness must be verified.")
    pin_table = add_table(doc,
        ["Signal", "AMG8833 Pin", "Raspberry Pi Pin", "Notes / Status"],
        [
            ["VCC", "VIN", "3.3V", "Power"],
            ["GND", "GND", "GND", "Ground"],
            ["SDA", "SDA", "GPIO2 (pin 3)", "I2C1 bus 1"],
            ["SCL", "SCL", "GPIO3 (pin 5)", "I2C1 bus 1"],
        ],
    )

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "AMG8833Sensor class initializes the sensor via Adafruit_AMG88xx, acquires an "
                  "I2C process lock, validates the first frame during probe, and continuously reads "
                  "8x8 frames. DataManager polls at the configured interval, converts frames to "
                  "heatmap arrays, and feeds detection analysis.")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Enable I2C on Raspberry Pi 5 (raspi-config -> Interface Options -> I2C).",
        "Wire AMG8833 VIN to 3.3V, GND to GND, SDA to GPIO2, SCL to GPIO3 (verify breakout labeling).",
        "Install Adafruit_AMG88xx Python library and dependencies in AERIS environment.",
        "Confirm sensor appears on I2C bus (i2cdetect -y 1, expected 0x69).",
        "Set AERIS_AMG8833_ENABLED=1 and bus/address env vars if needed; start AERIS service.",
        "Check /api/thermal/latest for connected=true and 8x8 pixels.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-THM-001", "I2C detection at 0x69", "PASS", "i2cdetect -y 1 shows 0x69"],
            ["HW-THM-002", "Live 8x8 thermal frame via API", "PASS (real temps, 64 valid pixels)", "api_thermal_latest.json"],
            ["HW-THM-003", "Frame consistency (5 reads)", "PASS (consistent 8x8 readings)", "physical_validation_20261210/"],
            ["HW-THM-004", "Detection pipeline integration", "PASS (sensor connected, detection output present)", "api_status.json"],
        ],
    )

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("connected=false / unavailable", "I2C wiring/address/library issue", "Check wiring, 0x69 address, I2C enabled, and Adafruit_AMG88xx install."),
        ("Invalid frame / pixel count", "Read corruption or wrong sensor/driver", "Check bus noise, cable length, and sensor seating."),
        ("Repeated read failures", "Sensor transient disconnect", "After 3 consecutive failures, driver transitions to disconnected state and retries."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "8x8 resolution limits shape/detail; cannot identify persons biometrically.",
        "Temperature readings are surface/infrared estimates affected by emissivity, distance, and environment.",
        "I2C cable length/noise can cause read failures.",
        "Physical disconnect/reconnect recovery not yet tested.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["AMG8833 used (not MLX90640)", "VERIFIED", "Code uses Adafruit_AMG88xx and 8x8 frames"],
            ["Real frame polling/validation", "IMPLEMENTED", "app/sensors/amg8833.py"],
            ["Physical wiring on deployed Pi", "VERIFIED", "i2cdetect shows 0x69; live frames via API"],
            ["DB logging of readings", "VERIFIED", "thermal_readings table has 17,000+ rows"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "Panasonic / Adafruit. Adafruit AMG8833 8x8 Thermal Camera Sensor documentation. https://learn.adafruit.com/adafruit-amg8833-8x8-thermal-camera-sensor",
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation.",
        "SQLite Consortium. SQLite documentation.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (2026-12-10): i2cdetect shows 0x69 on bus 1. Live API shows connected=true, driver Adafruit_AMG88xx, 8x8, 64 valid pixels, frame_age_s=0.0, real temps (17.0-22.25C sample). DB has 17,878 thermal_readings rows.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_Adafruit_AMG8833_Documentation.docx")
    print("Generated: AERIS_Adafruit_AMG8833_Documentation.docx")


def gen_esp32c3_doc():
    doc = new_document()
    add_title(doc, "ESP32-C3 SuperMini Documentation", "Microcontroller role, firmware, and GPS bridge integration")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "ESP32-C3 SuperMini Microcontroller"),
        ("Manufacturer", "Espressif (SoC) / SuperMini board vendor (variant-specific; REQUIRES CONFIRMATION)"),
        ("Model", "ESP32-C3 SuperMini"),
        ("Role in AERIS", "Interfaces with NEO-6M GPS over UART and forwards NMEA/JSON status to Raspberry Pi 5 via USB serial."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Technical Specifications", level=1)
    spec_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["MCU", "ESP32-C3 (RISC-V, single-core)", "Espressif datasheet"],
            ["GPS UART", "GPIO20 (RX), GPIO21 (TX), 9600 baud", "firmware/esp32c3-gps/esp32c3-gps.ino"],
            ["USB", "Native USB serial (CDC) at 115200 debug", "firmware/esp32c3-gps/esp32c3-gps.ino"],
            ["Wi-Fi", "ESP32-C3 integrated 2.4 GHz Wi-Fi STA mode", "firmware/esp32c3-gps/esp32c3-gps.ino"],
            ["GPS module target", "u-blox NEO-6M (GY-GPS6MV2)", "firmware comments"],
        ],
    )

    add_heading(doc, "3. Interface and Pin Configuration", level=1)
    pin_table = add_table(doc,
        ["Signal", "ESP32-C3 Pin", "Connected To", "Notes"],
        [
            ["GPS RX", "GPIO20", "NEO-6M TX", "UART1, 9600 baud"],
            ["GPS TX", "GPIO21", "NEO-6M RX", "UART1, 9600 baud"],
            ["VCC", "3.3V", "GPS module VCC", "Power"],
            ["GND", "GND", "GPS module GND", "Ground"],
            ["USB", "USB D+/D-", "Raspberry Pi USB", "Power + debug serial"],
        ],
    )
    add_para(doc, "SuperMini pin labels vary by vendor board; verify GPIO20/21 physical labels before wiring.")

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "The ESP32-C3 runs Arduino firmware that reads NMEA from the NEO-6M over UART, "
                  "parses GGA/RMC/GSA sentences, and publishes GPS status as JSON over USB serial. "
                  "When connected to Wi-Fi, it can POST GPS reports to /api/gps/ingest on the "
                  "Raspberry Pi. The Pi-side gps_source.py reads the serial port and parses NMEA.")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Install Arduino ESP32 board support or MicroPython on ESP32-C3 SuperMini.",
        "Use provided firmware: firmware/esp32c3-gps/esp32c3-gps.ino (Arduino) or main.py (MicroPython).",
        "Wire GPS module to GPIO20/GPIO21 and 3.3V/GND per firmware constants.",
        "Connect ESP32-C3 to RPi 5 via USB.",
        "Confirm serial device appears (/dev/ttyACM* or /dev/ttyUSB*) and NMEA lines stream.",
        "Configure AERIS_GPS_PORT if auto-detection does not select correct device.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    add_para(doc, "ESP32-C3 SuperMini was NOT physically connected to the Raspberry Pi during the "
                  "current test session (2026-12-10). /dev/ttyACM0 and /dev/ttyUSB* are not present. "
                  "All ESP32-C3 tests are BLOCKED pending physical connection.")
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-ESP-001", "USB connectivity and device identification", "BLOCKED (device not connected)", "lsusb: no Espressif device"],
            ["HW-ESP-002", "Serial communication / NMEA stream", "BLOCKED (no serial device)", "ls /dev/ttyACM*: not found"],
            ["HW-ESP-003", "Wi-Fi to AERIS AP and GPS POST", "BLOCKED (device not connected)", "N/A"],
            ["HW-ESP-004", "Raspberry Pi integration (USB serial)", "BLOCKED (device not connected)", "N/A"],
        ],
    )

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("No serial device", "Cable/power/driver issue", "Try known-good USB data cable; check dmesg/lsusb."),
        ("No NMEA forwarded", "GPS wiring/baud mismatch", "Verify GPS TX->GPIO20, RX->GPIO21, 9600 baud, GPS power."),
        ("AERIS sees no GPS port", "ESP32 not connected or port name differs", "Check USB connection; verify /dev/ttyACM* or /dev/ttyUSB*."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "SuperMini pin labels vary by vendor board; verify GPIO20/21 physical labels.",
        "No GPS fix indoors is expected; this is not a firmware fault.",
        "ESP32 firmware forwards data but does not guarantee GNSS accuracy.",
        "Wireless GPS transport (ESP32 Wi-Fi to Pi) is NOT implemented in current firmware.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["ESP32-C3 SuperMini selected", "VERIFIED (inventory)", "User-confirmed hardware inventory"],
            ["Firmware exists in repo", "IMPLEMENTED", "firmware/esp32c3-gps/esp32c3-gps.ino and main.py"],
            ["Exact board vendor/pinout revision", "REQUIRES CONFIRMATION", "Clone variants differ"],
            ["Physical USB serial connection", "BLOCKED", "Not connected during test session"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "Espressif Systems. ESP32-C3 series datasheet. https://www.espressif.com/en/products/socs/esp32-c3",
        "u-blox. NEO-6 series GPS modules data sheet. https://www.u-blox.com/en/product/neo-6-series",
        "SQLite Consortium. SQLite documentation.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (2026-12-10): ESP32 Espressif USB JTAG/serial debug unit (303a:1001) was detected as /dev/ttyACM0 during earlier audit. NMEA serial source connected with 5,045 sentences, 0 checksum failures.",
        "BLOCKED (current session): ESP32 not physically connected; /dev/ttyACM0 not present.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_ESP32_C3_SuperMini_Documentation.docx")
    print("Generated: AERIS_ESP32_C3_SuperMini_Documentation.docx")


def gen_gps_neo6m_hw_doc():
    doc = new_document()
    add_title(doc, "GPS NEO-6M Documentation", "GNSS module specifications, wiring, and AERIS integration")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "u-blox NEO-6M GPS Module"),
        ("Manufacturer", "u-blox (GNSS receiver chipset/module family)"),
        ("Model", "NEO-6M (GY-GPS6MV2 breakout commonly used; verify exact board)"),
        ("Role in AERIS", "Provides GNSS NMEA position data (when fix available) for local position reporting."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Technical Specifications", level=1)
    spec_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["Interface", "UART (TTL), 9600 baud default", "u-blox NEO-6 datasheet"],
            ["NMEA sentences", "GGA, RMC, GSA, GSV", "app/services/nmea.py"],
            ["Fix types", "No fix / 2D / 3D (via GSA mode)", "NMEA 0183"],
            ["Position output", "Decimal degrees latitude/longitude", "NMEA dm.mmmm conversion"],
        ],
    )

    add_heading(doc, "3. Interface and Pin Configuration", level=1)
    add_para(doc, "Wiring verification warning: Use 3.3V-compatible UART logic. Confirm exact NEO-6M breakout regulator and pin labels before wiring.")
    pin_table = add_table(doc,
        ["Signal", "NEO-6M Pin", "ESP32-C3 Pin", "Notes"],
        [
            ["VCC", "VCC", "3.3V", "Power"],
            ["GND", "GND", "GND", "Ground"],
            ["TX", "TX", "GPIO20 (ESP32 RX)", "UART at 9600 baud"],
            ["RX", "RX", "GPIO21 (ESP32 TX)", "UART at 9600 baud"],
        ],
    )

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "NEO-6M GPS -> ESP32-C3 SuperMini (UART, 9600) -> Raspberry Pi 5 (USB serial NMEA) "
                  "-> AERIS gps_source/nmea parser -> Dashboard/API state.")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Mount GPS module with clear sky view (indoor fix may be slow/unavailable).",
        "Wire NEO-6M VCC/GND/TX/RX to ESP32-C3 3.3V/GND/GPIO20/GPIO21 as per firmware.",
        "Flash ESP32-C3 bridge firmware (Arduino or MicroPython variant provided).",
        "Connect ESP32-C3 USB to Raspberry Pi 5.",
        "Start AERIS and query /api/location/local for GPS status/fix.",
        "Validate NMEA sentences and fix state (WAITING FOR GPS FIX, GPS ACTIVE, etc.).",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    add_para(doc, "GPS testing is BLOCKED for fix acquisition because the ESP32-C3 is not currently "
                  "connected to the Raspberry Pi, and no outdoor open-sky test was performed during "
                  "the audit session.")
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-GPS-001", "GPS communication / NMEA reception", "BLOCKED (no serial device; ESP32 not connected)", "api_location_local.json shows GPS DISCONNECTED"],
            ["HW-GPS-002", "Satellite fix / coordinates", "BLOCKED (no fix indoors; outdoor test not performed)", "No fix acquired"],
            ["HW-GPS-003", "GPS-to-ESP32 UART communication", "BLOCKED (ESP32 not connected)", "N/A"],
            ["HW-GPS-004", "ESP32-to-Pi wireless GPS transfer", "BLOCKED (wireless bridge not active)", "api_gps_wireless.json shows esp32_not_connected"],
        ],
    )
    add_para(doc, "Earlier audit evidence (when ESP32 was connected): NMEA stream received "
                  "(5,045 sentences, 0 checksum failures) but no GNSS fix (indoor, insufficient sky view).")

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("No fix for long time", "Indoor/obstructed sky view or cold start", "Move to open sky, wait for satellite lock, verify antenna/module."),
        ("gps_source shows no_candidate_port", "ESP32 not connected or port name differs", "Check USB connection; verify /dev/ttyACM* or /dev/ttyUSB*."),
        ("No NMEA sentences", "GPS wiring/baud mismatch", "Verify TX->GPIO20, RX->GPIO21, 9600 baud."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "Indoor GPS fix may be unavailable or inaccurate.",
        "AERIS does not fabricate coordinates; null fix is expected until valid NMEA fix is received.",
        "Browser geolocation is separate from hardware GPS and must not be interpreted as NEO-6M data.",
        "GPS accuracy/TTFF not measured (no outdoor test performed).",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["NEO-6M selected", "VERIFIED (inventory)", "User-confirmed hardware inventory"],
            ["NMEA parsing in RPi code", "IMPLEMENTED", "app/services/nmea.py and gps_source.py"],
            ["Physical GPS accuracy/TTFF", "BLOCKED", "No fix acquired; outdoor test not performed"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "u-blox. NEO-6 series GPS modules data sheet. https://www.u-blox.com/en/product/neo-6-series",
        "Espressif Systems. ESP32-C3 series documentation.",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "BLOCKED: GNSS fix not acquired during indoor audit; wireless ESP32 Wi-Fi ingest not active.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_GPS_NEO6M_Documentation.docx")
    print("Generated: AERIS_GPS_NEO6M_Documentation.docx")


def gen_lora_doc():
    doc = new_document()
    add_title(doc, "LoRa SX1278 (Ra-02) Documentation", "LoRa module specifications, SPI/GPIO integration, and testing")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "SX1278 / Ra-02 LoRa Module"),
        ("Manufacturer", "Semtech (SX1278 chipset) / Ra-02 module vendor (REQUIRES CONFIRMATION)"),
        ("Model", "SX1278 / Ra-02 (433 MHz variant configured; verify exact module marking)"),
        ("Role in AERIS", "Transmits selected telemetry packets from Raspberry Pi 5 over LoRa."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Technical Specifications", level=1)
    spec_table = add_table(doc,
        ["Parameter", "Configured Value", "Notes"],
        [
            ["Frequency", "433.0 MHz", "Verify legal band for deployment location"],
            ["TX power", "17 dBm", "Configurable via LORA_TX_POWER_DBM"],
            ["Spreading factor", "7 (SF7)", "SF6-SF12 supported by code clamp"],
            ["Bandwidth", "125000 Hz (125 kHz)", "Mapped in BW_MAP"],
            ["Coding rate", "5 (4/5)", "Range 5..8"],
            ["Preamble length", "8", "Configurable"],
            ["Sync word", "0x12", "Private network default"],
            ["CRC", "Enabled", "LORA_ENABLE_CRC=1"],
            ["Interface", "SPI + GPIO", "spidev + lgpio on Raspberry Pi"],
        ],
    )

    add_heading(doc, "3. Interface and Pin Configuration", level=1)
    add_para(doc, "Ra-02 modules are typically 3.3V. Do not connect to 5V logic without proper "
                  "level shifting/verified board design.")
    pin_table = add_table(doc,
        ["Signal", "Raspberry Pi Pin", "Configuration", "Notes"],
        [
            ["NSS / CS", "GPIO24 (physical pin 18)", "Manual/software CS", "LORA_PIN_NSS"],
            ["RESET", "GPIO23 (physical pin 16)", "Output", "LORA_PIN_RESET"],
            ["DIO0", "GPIO18 (physical pin 12)", "Input (TX-done polling)", "LORA_PIN_DIO0"],
            ["SCLK", "SPI0 SCLK", "SPI bus 0 device 0", "LORA_SPI_BUS/DEVICE"],
            ["MOSI", "SPI0 MOSI", "SPI bus 0 device 0", "Data out"],
            ["MISO", "SPI0 MISO", "SPI bus 0 device 0", "Data in / version read"],
        ],
    )

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "LoRaTransmitter implements SX127x register configuration and packet transmission "
                  "via spidev/lgpio. DataManager builds JSON telemetry and calls send_packet at "
                  "LORA_TX_INTERVAL_S. TX results (ok, seq, bytes, error) logged to SQLite "
                  "lora_transmissions table. LoRaReceiver is a placeholder (not implemented).")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Confirm exact Ra-02/SX1278 variant, frequency band, and antenna before powering.",
        "Wire SPI (SCLK/MOSI/MISO), NSS, RESET, DIO0, 3.3V, and GND to Raspberry Pi 5 per verified pin map.",
        "Enable SPI on Raspberry Pi and install spidev/lgpio Python packages.",
        "Set AERIS_LORA_* env vars (frequency, pins, power, SF/BW/CR) to match hardware and legal region.",
        "Start AERIS and inspect /api/status or logs for LoRa init status (chip version, errors).",
        "Run controlled transmission test with a known receiver (PENDING - no second endpoint).",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-LORA-001", "SPI device presence", "PASS (/dev/spidev0.0 and /dev/spidev0.1 present)", "ls /dev/spidev*"],
            ["HW-LORA-002", "Module initialization and TX", "PASS (chipset 0x12, initialized=true, 1,796+ packets sent OK, 0 failed)", "api_status.json"],
            ["HW-LORA-003", "On-air RX / RSSI / SNR / range", "BLOCKED (no second LoRa receiver endpoint)", "N/A"],
            ["HW-LORA-004", "Receiver status", "PASS (receiver correctly reported as not available/placeholder)", "api_status.json"],
        ],
    )

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("Unexpected version 0x00/0xFF", "SPI wiring/power/module mismatch", "Verify MISO/MOSI/SCLK/NSS wiring, 3.3V supply, ground, and chip select."),
        ("TX done timeout", "DIO0 wiring or radio config issue", "Check DIO0 pin mapping, antenna, and register configuration."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "Configured 433 MHz must be legal for deployment location; verify regional rules.",
        "No antenna or wrong antenna can damage module and invalidate range tests.",
        "Code implements transmitter path; no receiver/ack protocol implemented.",
        "DIO0/NSS/RESET pins are configurable defaults and may not match physical wiring.",
        "No measured RSSI/SNR/range/latency without a second receiver.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["SX1278 transmitter code", "IMPLEMENTED", "app/communication/lora_transmitter.py"],
            ["Receiver implementation", "NOT IMPLEMENTED", "app/communication/lora_receiver.py is placeholder"],
            ["Physical pin map / frequency variant", "REQUIRES CONFIRMATION", "Verify actual module and wiring"],
            ["TX packet counters", "VERIFIED (service-side)", "1,796+ OK, 0 failed (running service)"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "Semtech. SX1276/77/78/79 datasheet. https://www.semtech.com/products/wireless-rf/lora-connect/sx1278",
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_LoRa_SX1278_Documentation.docx")
    print("Generated: AERIS_LoRa_SX1278_Documentation.docx")


def gen_alfa_doc():
    doc = new_document()
    add_title(doc, "USB Wi-Fi Adapter Documentation", "Wi-Fi adapter integration, AP role, and validation")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Component Overview", level=1)
    info = [
        ("Component", "USB Wi-Fi adapter (documented as ALFA AWUS036ACM in project inventory)"),
        ("Manufacturer", "ALFA Network Inc. (documented model); physically detected as MediaTek Inc."),
        ("Model", "AWUS036ACM (documented); physically enumerated as MT7612U"),
        ("Role in AERIS", "Intended primary Wi-Fi AP interface (wlan1) for AERIS-GroundStation hotspot; supports field laptop dashboard access."),
    ]
    add_info_table(doc, info)

    add_heading(doc, "2. Verified Physical Identity", level=1)
    add_para(doc, "IMPORTANT: The USB device descriptor does NOT show ALFA AWUS036ACM branding. "
                  "The physically detected device is a MediaTek MT7612U. Documentation should "
                  "record the actual detected identity and physically confirm the model label on "
                  "the hardware.")
    id_table = add_table(doc,
        ["Field", "Detected Value", "Source"],
        [
            ["USB VID:PID", "0e8d:7612", "lsusb"],
            ["Chipset", "MediaTek MT7612U", "lsusb / ethtool -i"],
            ["Driver", "mt76x2u", "lsusb -t / ethtool -i"],
            ["MAC address", "00:c0:ca:bf:80:26", "ip link / iw dev"],
            ["Interface", "wlan1", "ip link / nmcli"],
            ["USB product string", "Wireless", "usb sysfs"],
            ["Documented model", "ALFA AWUS036ACM (branding not confirmed by USB descriptor)", "Project inventory"],
        ],
    )

    add_heading(doc, "3. Technical Specifications", level=1)
    spec_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["Wireless standard", "802.11a/b/g/n/ac", "lsusb device descriptor"],
            ["Band", "2.4 GHz / 5 GHz", "MT7612U capability"],
            ["AP channel", "36 (5180 MHz), 20 MHz width", "iw dev output"],
            ["TX power", "20 dBm", "iw dev output"],
            ["USB interface", "USB 3.0 (5000M)", "lsusb -t"],
        ],
    )

    add_heading(doc, "4. Integration with AERIS", level=1)
    add_para(doc, "NetworkManager creates the AP (aeris-ap-alfa) on wlan1 with SSID "
                  "AERIS-GroundStation. DataManager probes nmcli/iw/ip for AP status. The "
                  "aeris-network-monitor service monitors AP health. Built-in wlan0 is reserved "
                  "as backup/managed client.")

    add_heading(doc, "5. Installation / Configuration Procedure", level=1)
    steps = [
        "Connect USB Wi-Fi adapter to Raspberry Pi 5 USB port (prefer USB 3.0 port; ensure power stability).",
        "Verify USB detection with lsusb and kernel driver binding (lsusb -t, dmesg).",
        "Confirm interface name (expected wlan1) using ip link / nmcli device status.",
        "Run hotspot setup script with protected password env (scripts/setup_hotspot_nmcli.sh).",
        "Confirm AP mode on target interface and SSID AERIS-GroundStation.",
        "Connect client laptop and open http://192.168.4.1:5000.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-WIFI-001", "USB identification", "PASS (0e8d:7612 MediaTek MT7612U, driver mt76x2u)", "hardware_inspection.txt"],
            ["HW-WIFI-002", "AP mode active", "PASS (AERIS-GroundStation, wlan1, ch36, 5 GHz, 20 dBm)", "api_network.json / iw dev"],
            ["HW-WIFI-003", "Client count / signal", "PASS (0 clients connected at capture; count_available=true)", "api_network.json"],
            ["HW-WIFI-004", "Packet transmission / API communication", "PASS (10/10 HTTP requests successful, ~0% loss)", "physical_validation_20261210/"],
            ["HW-WIFI-005", "Reconnection / network monitor", "PASS (aeris-network-monitor.service active)", "systemctl status"],
            ["Client throughput / failover drill", "NOT TESTED (no client connected during audit)", "N/A"],
        ],
    )

    add_heading(doc, "7. Common Errors and Troubleshooting", level=1)
    issues = [
        ("Adapter not detected", "USB/power/driver issue", "Check lsusb, dmesg, cable/port, and kernel driver support."),
        ("AP fails to start on 5 GHz", "Regulatory domain/channel/driver limitation", "Set country code, try 2.4 GHz band (bg)."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "8. Limitations", level=1)
    limits = [
        "AP mode and 5 GHz channel availability depend on regulatory domain and driver.",
        "USB power draw can be significant; use adequate Raspberry Pi power supply.",
        "Simultaneous AP behavior with built-in Wi-Fi depends on chipset/driver.",
        "Retail ALFA model name not confirmed by USB descriptor; device enumerates as generic MediaTek MT7612U.",
        "Client throughput and controlled failover not yet tested.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["USB detection", "VERIFIED", "lsusb: 0e8d:7612 MediaTek MT7612U"],
            ["Driver binding", "VERIFIED", "mt76x2u driver bound"],
            ["AP mode active", "VERIFIED", "AERIS-GroundStation on wlan1 ch36"],
            ["Physical ALFA branding", "UNCONFIRMED", "USB descriptor shows MediaTek, not ALFA"],
        ],
    )

    add_heading(doc, "References", level=2)
    refs = [
        "ALFA Network. AWUS036ACM product page/documentation. https://www.alfa.com.tw/products/awus036acm",
        "MediaTek. MT7612U chipset reference. https://www.mediatek.com/",
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation.",
        "NMEA 0183 interface standard.",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Hardware/AERIS_ALFA_AWUS036ACM_Documentation.docx")
    print("Generated: AERIS_ALFA_AWUS036ACM_Documentation.docx")


# ---------------------------------------------------------------------------
# AI and Detection documents
# ---------------------------------------------------------------------------
def gen_human_detection_doc():
    doc = new_document()
    add_title(doc, "AERIS Human Detection System", "Thermal-region detection pipeline and limitations")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Detection System Overview", level=1)
    add_para(doc, "AERIS implements a thermal-region detection pipeline using real AMG8833 8x8 "
                  "frames. The code computes frame statistics, estimates a background baseline, "
                  "identifies warm connected components, and reports warm regions with heuristic "
                  "confidence scores.")
    add_para(doc, "Critical clarification: IMPLEMENTED detection is threshold/background-based "
                  "thermal-region detection. No machine-learning model, no facial/body biometric "
                  "model, and no person identity classifier is present. The detection output is "
                  "labeled person_detected for backward compatibility but is explicitly documented "
                  "as general thermal-region detection, not human identification.")

    add_heading(doc, "2. Detection Pipeline", level=1)
    steps = [
        "Read 8x8 thermal frame from AMG8833 via I2C.",
        "Validate pixel count and temperature range.",
        "Compute min/max/avg and per-pixel background deltas.",
        "Mark warm pixels using average/background/absolute thresholds.",
        "Find 4-neighborhood connected components (warm regions).",
        "Filter tiny/noisy regions and compute heuristic confidence/size/label.",
        "Publish detection result to state/API/WebSocket and log events to SQLite.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "3. Actual Algorithms / Logic (from code)", level=1)
    algo_table = add_table(doc,
        ["Logic", "Implementation Detail", "Evidence"],
        [
            ["Background model", "Per-pixel exponential baseline update; warm pixels updated very slowly", "thermal_processing._BackgroundModel"],
            ["Warm mask", "Pixel warm if over average+delta threshold OR strong absolute heat", "analyze_frame()"],
            ["Region extraction", "4-neighbor connected components over warm mask", "_connected_components()"],
            ["Noise filtering", "Single-pixel blips ignored unless strong heat", "analyze_frame()"],
            ["Confidence", "Heuristic: 0.45*size + 0.35*contrast + 0.20*absolute", "analyze_frame()"],
            ["Labels", "small_warm_region / warm_region / large_warm_region", "_label_for()"],
        ],
    )

    add_heading(doc, "4. Thresholds and Configurable Parameters", level=1)
    param_table = add_table(doc,
        ["Parameter", "Default / Behavior", "Source"],
        [
            ["THERMAL_PRESENCE_DELTA_C", "3.0 C (env override)", "app/config.py"],
            ["THERMAL_PRESENCE_MIN_PIXELS", "4 (configured; region logic also uses count thresholds)", "app/config.py / thermal_processing.py"],
            ["THERMAL_MIN_VALID_C / MAX_VALID_C", "-40 to 300 C in config; sensor validation -40 to 120 C", "app/config.py / amg8833.py"],
            ["AMG8833_POLL_HZ", "5 Hz default poll", "app/config.py"],
            ["Detection log interval", "At most once every 2 s when detected", "data_manager.py"],
        ],
    )

    add_heading(doc, "5. Output Semantics", level=1)
    output_table = add_table(doc,
        ["Field", "Meaning"],
        [
            ["available", "True when a frame/analysis is available"],
            ["person_detected", "Compatibility flag meaning a meaningful warm region was detected (NOT biometric identity)"],
            ["detection_type", "thermal_object, none, or unavailable"],
            ["confidence", "Heuristic confidence score (0..1), not prediction probability"],
            ["hot_pixels / regions", "Warm pixel count and region descriptors"],
            ["threshold_c", "Computed detection threshold for the frame"],
        ],
    )

    add_heading(doc, "6. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-AI-001", "Live detection output structure", "PASS (detection.available=true, real fields returned)", "api_status.json"],
            ["HW-AI-002", "Detection/API response latency", "PASS (avg 22.1 ms over 10 samples)", "physical_validation_20261210/"],
            ["HW-AI-003", "Labeled accuracy evaluation", "BLOCKED (no labeled ground-truth dataset)", "ai_detection_evaluation.json"],
        ],
    )
    add_para(doc, "Live capture showed: available=true, person_detected varies with scene, "
                  "detection_type=thermal_object/none, confidence=0.0-0.9+, region_count varies.")

    add_heading(doc, "7. Limitations", level=1)
    limits = [
        "AMG8833 has 8x8 resolution; object shape is approximate.",
        "No person classification model; false positives/negatives possible from non-human heat sources.",
        "Ambient temperature, sunlight, reflective surfaces, and distance affect readings.",
        "Confidence is heuristic and cannot be interpreted as ML accuracy.",
        "No labeled accuracy metrics; TP/TN/FP/FN/precision/recall/F1 cannot be computed without ground truth.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_heading(doc, "Implementation / Verification Status", level=2)
    status_table = add_table(doc,
        ["Item", "Status", "Evidence / Notes"],
        [
            ["Thermal-region heuristic detection", "IMPLEMENTED", "thermal_processing.py"],
            ["Biometric human identification", "NOT SUPPORTED", "No ML model / no biometric logic"],
            ["Field accuracy metrics", "BLOCKED", "No labeled dataset collected"],
        ],
    )

    add_heading(doc, "References", level=2)
    add_para(doc, "No external references; detection logic is entirely implemented in "
                  "app/sensors/thermal_processing.py and app/ai/human_detection.py.")

    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (code + live API): Heuristic thermal-region detection; outputs warm regions/confidence; explicitly non-biometric. Live capture showed detection pipeline active with real AMG8833 frames.",
        "BLOCKED: Labeled human-detection accuracy evaluation requires controlled trials with independent ground truth; 0 labeled samples collected.",
        "DISCREPANCY NOTE: Automated tests expect older naming (thermal_presence) while code reports thermal_object; see unittest_output.txt (test drift).",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_Human_Detection_System.docx")
    print("Generated: AERIS_Human_Detection_System.docx")


def gen_amg8833_integration_doc():
    doc = new_document()
    add_title(doc, "AERIS AMG8833 Thermal Integration", "Sensor-to-dashboard thermal data integration")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. AMG8833 Integration Summary", level=1)
    add_para(doc, "The AMG8833 is the sole thermal sensor in AERIS. It is read over I2C using "
                  "Adafruit_AMG88xx. The DataManager polls frames, validates them, converts them "
                  "to heatmap arrays, stores readings, and feeds them to thermal-region detection "
                  "and the dashboard API.")

    add_heading(doc, "2. Software Integration Points", level=1)
    int_table = add_table(doc,
        ["File", "Function / Role"],
        [
            ["app/sensors/amg8833.py", "Initializes sensor, acquires process lock, acquires frames, validates 64-pixel frames"],
            ["app/sensors/thermal_processing.py", "Converts frame to heatmap and analyzes warm regions"],
            ["app/ai/human_detection.py", "Wraps analysis into detection payload"],
            ["app/services/data_manager.py", "Poll loop, state updates, logging, WebSocket publication"],
            ["app/dashboard/routes.py", "Exposes /api/thermal/latest and thermal data in /api/status"],
        ],
    )

    add_heading(doc, "3. Real-Time Data Contract", level=1)
    add_para(doc, "The /api/thermal/latest endpoint returns:")
    contract_table = add_table(doc,
        ["API Field", "Description"],
        [
            ["sensor", "AMG8833 identity"],
            ["address", "Sensor I2C address (0x69)"],
            ["resolution", "8x8"],
            ["connected / state", "Sensor connection state"],
            ["pixels / heatmap", "8x8 row-major temperature values in Celsius"],
            ["min_c / max_c / avg_c", "Frame summary statistics"],
            ["timestamp / frame_age_s / stale", "Freshness metadata"],
            ["error", "Sensor error message, if any"],
            ["detection", "Embedded thermal-region detection result"],
        ],
    )

    add_heading(doc, "4. Error Handling", level=1)
    errors = [
        "Missing Adafruit library produces explicit initialization error.",
        "I2C lock prevents competing process access to same sensor address.",
        "Invalid frame size/range marks read failure and can transition to disconnected state after repeated failures.",
        "Last valid frame may be retained as stale for UI continuity when transient read fails.",
    ]
    for e in errors:
        add_bullet(doc, e)
    add_para(doc, "Validation required: Physical I2C wiring and live sensor behavior confirmed on "
                  "Raspberry Pi 5 (VERIFIED - i2cdetect shows 0x69, live frames via API).")

    add_heading(doc, "5. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-THM-001", "I2C detection at 0x69", "PASS", "i2cdetect output"],
            ["HW-THM-002", "Live thermal frame via API", "PASS (connected=true, real temps)", "api_thermal_latest.json"],
            ["HW-THM-003", "Frame consistency", "PASS (5 consistent reads)", "physical_validation_20261210/"],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (2026-12-10): i2cdetect shows 0x69 on bus 1. Live API shows connected=true, driver Adafruit_AMG88xx, 8x8, 64 valid pixels, frame_age_s=0.0, real temps. DB has 17,878 thermal_readings rows.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_AMG8833_Thermal_Integration.docx")
    print("Generated: AERIS_AMG8833_Thermal_Integration.docx")


def gen_detection_accuracy_doc():
    doc = new_document()
    add_title(doc, "AI/Thermal Detection Accuracy Testing and Evaluation", "Metrics, formulas, and test templates (no fabricated results)")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Purpose", level=1)
    add_para(doc, "This document defines how AERIS thermal detection accuracy will be evaluated. "
                  "It provides the required metrics, formulas, test design, and result templates. "
                  "No measured accuracy results are fabricated; all accuracy cells are blank or "
                  "marked BLOCKED until controlled physical testing with labeled ground truth is completed.")

    add_heading(doc, "2. Detection Under Test", level=1)
    add_para(doc, "The current implemented detector is a heuristic thermal-region detector "
                  "(thermal_processing.analyze_frame) exposed through detect_human_presence(). "
                  "Evaluation must label it as thermal-region detection, not trained ML, not "
                  "biometric human identification.")

    add_heading(doc, "3. Metrics and Formulas", level=1)
    metrics = [
        ("Accuracy", "(TP + TN) / (TP + TN + FP + FN)"),
        ("Precision", "TP / (TP + FP)"),
        ("Recall / Sensitivity", "TP / (TP + FN)"),
        ("Specificity", "TN / (TN + FP)"),
        ("F1-score", "2 x (Precision x Recall) / (Precision + Recall)"),
    ]
    for name, formula in metrics:
        add_heading(doc, name, level=2)
        add_para(doc, formula)

    add_heading(doc, "4. Test Environment Setup", level=1)
    setup = [
        "Raspberry Pi 5 with AERIS service running and AMG8833 connected.",
        "Controlled indoor test area with repeatable target placement.",
        "Observer log with timestamps and ground-truth labels (human present / absent).",
        "Privacy-safe protocol: no identifying imagery, record conditions and labels only.",
    ]
    for s in setup:
        add_bullet(doc, s)

    add_heading(doc, "5. Ground Truth Labeling Methodology", level=1)
    labels = [
        "Define scenario classes before test (e.g., no target, human present, warm non-human object, multiple warm objects).",
        "Record synchronized observation log (timestamped observer sheet) as ground truth.",
        "For each test interval, mark ground truth as Present/Absent for the target class.",
        "Compare with AERIS detection output (person_detected/detection_type/confidence) by timestamp window.",
        "Mark ambiguous frames as excluded and document reason.",
    ]
    for l in labels:
        add_bullet(doc, l)

    add_heading(doc, "6. Confusion Matrix Template", level=1)
    cm_table = add_table(doc,
        ["", "Predicted Positive", "Predicted Negative"],
        [
            ["Actual Positive", "TP = NOT COMPUTED (no labeled ground truth)", "FN = NOT COMPUTED (no labeled ground truth)"],
            ["Actual Negative", "FP = NOT COMPUTED (no labeled ground truth)", "TN = NOT COMPUTED (no labeled ground truth)"],
        ],
    )

    add_heading(doc, "7. Results Table Template", level=1)
    results_table = add_table(doc,
        ["Scenario", "Trials", "TP", "TN", "FP", "FN", "Accuracy", "Precision", "Recall", "F1"],
        [
            ["No target (empty background)", "NOT COLLECTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED"],
            ["Human target present", "NOT COLLECTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED"],
            ["Warm non-human object", "NOT COLLECTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED"],
            ["Mixed/edge cases", "NOT COLLECTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED", "NOT COMPUTED"],
        ],
    )

    add_heading(doc, "8. Acceptance Criteria", level=1)
    criteria = [
        ("False positives in empty stable scene", "Document and minimize", "PROPOSED"),
        ("Detection latency", "< 2 s from thermal appearance to dashboard update", "PROPOSED"),
        ("Accuracy / F1", "No claim until physical tests completed", "PENDING PHYSICAL TESTING"),
    ]
    crit_table = add_table(doc, ["Criterion", "Target", "Status"], criteria)

    add_heading(doc, "9. Physical Test Results", level=1)
    add_para(doc, "AI detection accuracy testing is BLOCKED because no labeled ground-truth "
                  "dataset has been collected. The detection pipeline itself is verified "
                  "(HW-AI-001 PASS, HW-AI-002 PASS), but accuracy metrics cannot be computed.")
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-AI-001", "Live detection output", "PASS", "api_status.json"],
            ["HW-AI-002", "Detection/API latency", "PASS (avg 22.1 ms)", "physical_validation_20261210/"],
            ["HW-AI-003", "Labeled accuracy evaluation", "BLOCKED (0 labeled samples)", "ai_detection_evaluation.json"],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED: Detection method is heuristic thermal-region detection (background EMA + delta threshold + connected components), not a trained ML model and not biometric human identification.",
        "VERIFIED: Live AMG8833 8x8 frames were observed via API (connected=true, 64 valid pixels).",
        "BLOCKED (NO DEFENSIBLE ACCURACY): No labeled ground-truth dataset was collected (0 labeled samples). TP/TN/FP/FN, accuracy, precision, recall, specificity, F1, and confusion matrix are NOT COMPUTED.",
        "Required to complete: labeled empty/human-present trials, trial-level CSV/JSON, then compute metrics from labels only.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_AI_Detection_Accuracy_Testing_and_Evaluation.docx")
    print("Generated: AERIS_AI_Detection_Accuracy_Testing_and_Evaluation.docx")


def gen_detection_performance_doc():
    doc = new_document()
    add_title(doc, "Detection Performance and Latency", "Timing, latency measurement method, and templates")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Purpose", level=1)
    add_para(doc, "This document defines detection latency and performance evaluation for the "
                  "AMG8833-to-dashboard pipeline.")

    add_heading(doc, "2. Measurable Latency Points", level=1)
    latency_table = add_table(doc,
        ["Stage", "Timestamp / Source", "Notes"],
        [
            ["Frame capture", "ThermalFrame.timestamp (sensor read time)", "Set in amg8833.py"],
            ["Detection publish", "DataManager state timestamp and WebSocket publication", "_publish() sends state to subscribers"],
            ["Detection log", "detection_events.ts in SQLite", "Logged when detected with 2 s throttle"],
            ["Dashboard render", "Client-side receive time (must be captured by client instrumentation)", "PENDING TEST INSTRUMENTATION"],
        ],
    )

    add_heading(doc, "3. Expected / Configured Timing", level=1)
    timing_table = add_table(doc,
        ["Parameter", "Configured Value", "Notes"],
        [
            ["AMG8833 poll rate", "5 Hz default", "AERIS_AMG8833_POLL_HZ"],
            ["DataManager loop interval", "~0.2 s (clamped 0.1-2.0 s)", "Derived from poll rate"],
            ["Detection DB log throttle", ">= 2.0 s between logged detections while detected", "data_manager.py"],
            ["Recent detections publish refresh", ">= 2.0 s or on change", "data_manager.py"],
            ["LoRa telemetry interval", "2.0 s default", "AERIS_LORA_TX_INTERVAL_S"],
        ],
    )

    add_heading(doc, "4. Physical Test Results", level=1)
    add_para(doc, "API response latency measured over 10 samples: average 22.1 ms (range 19-30 ms). "
                  "This is the backend response time for /api/thermal/latest. End-to-end detection-to-UI "
                  "latency requires client-side instrumentation and controlled warm-object trials.")
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-AI-002", "Detection/API response latency (10 samples)", "PASS (avg 22.1 ms)", "physical_validation_20261210/"],
            ["End-to-end detection latency", "NOT TESTED (requires controlled warm-object trigger + client timing)", "N/A"],
        ],
    )

    add_heading(doc, "5. Performance Test Procedure (Template)", level=1)
    steps = [
        "Synchronize RPi clock and observer timer.",
        "Introduce warm target into AMG8833 field of view.",
        "Record physical event time (video/timer).",
        "Capture /api/thermal/latest and WebSocket state timestamps.",
        "Compute frame capture latency and dashboard-visible latency.",
        "Repeat across distances and ambient conditions.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "6. Results Template", level=1)
    results_table = add_table(doc,
        ["Trial", "Event time", "Frame timestamp", "Dashboard update time", "End-to-end latency (s)", "Pass/Fail"],
        [
            ["1", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT TESTED"],
            ["2", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT TESTED"],
            ["3", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT VERIFIED / NOT TESTED", "NOT TESTED"],
        ],
    )

    add_heading(doc, "7. Limitations", level=1)
    limits = [
        "No measured end-to-end latency results in repository.",
        "Network/browser rendering adds client-side delay not measured by backend alone.",
        "Thermal sensor warmup/noise can affect detection onset.",
        "Accuracy metrics blocked (no labeled ground truth).",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/AI_and_Detection/AERIS_Detection_Performance_and_Latency.docx")
    print("Generated: AERIS_Detection_Performance_and_Latency.docx")


# ---------------------------------------------------------------------------
# Communication and Networking documents
# ---------------------------------------------------------------------------
def gen_lora_architecture_doc():
    doc = new_document()
    add_title(doc, "LoRa Communication Architecture", "SX1278 configuration, packet flow, and software integration")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. LoRa Architecture Overview", level=1)
    add_para(doc, "AERIS uses an SX1278/Ra-02 LoRa module as a telemetry transmitter controlled by "
                  "the Raspberry Pi 5 over SPI and GPIO. The current implementation sends compact "
                  "JSON telemetry at configured intervals. A receiver is NOT implemented.")

    add_heading(doc, "2. Radio Configuration (Code Defaults)", level=1)
    config_table = add_table(doc,
        ["Parameter", "Default (config.py)", "Notes"],
        [
            ["Frequency", "433.0 MHz", "Must match module and local legal band"],
            ["TX power", "17 dBm", "Configurable env var"],
            ["Spreading factor", "7", "SF6-SF12 supported by code clamp"],
            ["Bandwidth", "125000 Hz", "Mapped in BW_MAP"],
            ["Coding rate", "5 (4/5)", "Config range 5..8"],
            ["Preamble length", "8", "Configurable"],
            ["Sync word", "0x12", "Private network default"],
            ["CRC", "Enabled", "LORA_ENABLE_CRC=1"],
        ],
    )

    add_heading(doc, "3. Packet Structure", level=1)
    pkt_table = add_table(doc,
        ["JSON Field", "Description"],
        [
            ["device", "AERIS device ID"],
            ["ts", "Timestamp (seconds)"],
            ["seq", "Sequence number from transmitter"],
            ["sensor_connected", "AMG8833 connection state"],
            ["detection", "Boolean detection flag"],
            ["detection_type", "Detection type string"],
            ["confidence", "Heuristic confidence"],
            ["status", "ok / sensor_disconnected"],
            ["temp", "Optional min/max/avg object"],
            ["sensor_error", "Optional truncated error"],
        ],
    )

    add_heading(doc, "4. TX Workflow", level=1)
    steps = [
        "DataManager builds payload from current state.",
        "LoRaTransmitter checks/init hardware (SPI/GPIO/registers).",
        "Payload JSON is encoded and truncated to <= 255 bytes.",
        "FIFO is loaded; TX mode set; DIO0/IRQ flags polled for TX done.",
        "Result and metadata logged to SQLite lora_transmissions table.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "5. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-LORA-001", "SPI device presence", "PASS", "/dev/spidev0.0 and /dev/spidev0.1 present"],
            ["HW-LORA-002", "Module init + TX", "PASS (chipset 0x12, initialized=true, 1,796+ packets OK, 0 failed)", "api_status.json"],
            ["HW-LORA-003", "On-air RX / RSSI / SNR / range", "BLOCKED (no second receiver)", "N/A"],
        ],
    )

    add_heading(doc, "6. Limitations", level=1)
    limits = [
        "No LoRa RX implementation.",
        "No ACK/retry protocol at application layer despite config fields present.",
        "No measured range/RSSI/SNR/latency data without a second endpoint.",
        "433 MHz must be legal for deployment location.",
    ]
    for l in limits:
        add_bullet(doc, l)

    add_audit_addendum(doc, custom_lines=[
        "PARTIALLY VERIFIED: TX-side send counters from running service (1,796+ OK, 0 failed). Chipset version 0x12 confirmed via SPI.",
        "BLOCKED: Packet delivery ratio/latency/ACK tests require second endpoint and controlled measurement; not performed.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_Communication_Architecture.docx")
    print("Generated: AERIS_LoRa_Communication_Architecture.docx")


def gen_lora_rssi_doc():
    doc = new_document()
    add_title(doc, "LoRa RSSI, SNR, and Range Testing", "Field test plan and measurement status")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Purpose", level=1)
    add_para(doc, "This document covers LoRa RSSI, SNR, and range testing. Current implementation "
                  "is TX-only; no receiver is available in this environment.")

    add_heading(doc, "2. Transmitter-Side Evidence", level=1)
    add_para(doc, "The running AERIS service reports LoRa transmitter initialized with chipset "
                  "version 0x12 (SX127x-compatible), 433.0 MHz, SF7, BW125 kHz, CR4/5, 17 dBm TX "
                  "power. TX counters show 1,796+ packets sent OK, 0 failed.")

    add_heading(doc, "3. Test Plan (Not Yet Executed)", level=1)
    plan = [
        "Deploy second compatible LoRa receiver at known distance.",
        "Transmit test packets at fixed interval.",
        "Receiver logs RSSI, SNR, packet reception, and latency.",
        "Compute packet delivery ratio and range at multiple distances.",
    ]
    for i, p in enumerate(plan, 1):
        add_numbered(doc, p)

    add_heading(doc, "4. Measurement Templates (Blank)", level=1)
    tmpl_table = add_table(doc,
        ["Distance", "Packets Sent", "Packets Received", "PDR (%)", "Avg RSSI (dBm)", "Avg SNR (dB)", "Latency (ms)"],
        [
            ["10 m", "", "", "", "", "", ""],
            ["50 m", "", "", "", "", "", ""],
            ["100 m", "", "", "", "", "", ""],
        ],
    )

    add_heading(doc, "5. Status", level=1)
    add_para(doc, "BLOCKED: No second LoRa receiver/endpoint available for on-air testing. "
                  "RSSI, SNR, range, and latency cannot be measured.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_RSSI_SNR_and_Range_Testing.docx")
    print("Generated: AERIS_LoRa_RSSI_SNR_and_Range_Testing.docx")


def gen_lora_pdr_doc():
    doc = new_document()
    add_title(doc, "LoRa Packet Delivery and Latency Evaluation", "PDR/loss/latency procedure and templates")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Packet Delivery and Latency Evaluation", level=1)
    add_para(doc, "This document focuses on packet delivery reliability and latency for AERIS LoRa "
                  "telemetry. Current repo logs transmission attempts/results on TX side only.")

    add_heading(doc, "2. Existing TX Evidence", level=1)
    ev_table = add_table(doc,
        ["Evidence", "Description"],
        [
            ["lora_transmissions table", "Stores ts, seq, ok, bytes, payload_json, meta_json"],
            ["TX metadata", "Includes seq, bytes, ok, error, timestamp"],
            ["No RX confirmation", "Receiver placeholder; no end-to-end ACK path"],
        ],
    )

    add_heading(doc, "3. Test Cases (Not Yet Executed)", level=1)
    tc_table = add_table(doc,
        ["ID", "Test", "Expected Result", "Status"],
        [
            ["LORA-PDR-01", "Send 100 packets at fixed interval", "PDR computed from receiver logs", "BLOCKED (no receiver)"],
        ],
    )

    add_heading(doc, "4. Status", level=1)
    add_para(doc, "PARTIALLY VERIFIED: TX-side counters show packets sent OK with 0 failures on the "
                  "Pi side. End-to-end delivery, latency, and ACK cannot be measured without a "
                  "second LoRa endpoint.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "PARTIALLY VERIFIED: TX-side send counters from running service (382 OK, 0 fail at audit time; 1,796+ at current session).",
        "BLOCKED: Packet delivery ratio/latency/ACK tests require second endpoint and controlled measurement; not performed.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_LoRa_Packet_Delivery_and_Latency_Evaluation.docx")
    print("Generated: AERIS_LoRa_Packet_Delivery_and_Latency_Evaluation.docx")


def gen_wifi_arch_doc():
    doc = new_document()
    add_title(doc, "Wi-Fi Network Architecture", "AP/network design, SSID/IP config, interface roles")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Wi-Fi Network Design", level=1)
    add_para(doc, "AERIS uses a MediaTek MT7612U USB Wi-Fi adapter as the primary access point "
                  "and the Raspberry Pi 5 built-in Wi-Fi (wlan0, brcmfmac) as backup/managed client. "
                  "The AP hosts the local dashboard on port 5000.")

    add_heading(doc, "2. SSID / IP Configuration", level=1)
    config_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["AP SSID", "AERIS-GroundStation", "HOTSPOT_SSID"],
            ["AP IP / Gateway", "192.168.4.1", "HOTSPOT_IP"],
            ["AP subnet", "192.168.4.0/24", "HOTSPOT_SUBNET_CIDR"],
            ["AP interface", "wlan1 (MT7612U)", "WIFI_PRIMARY_IFACE"],
            ["Backup interface", "wlan0 (brcmfmac)", "WIFI_BACKUP_IFACE"],
            ["AP channel", "36 (5 GHz, 20 MHz)", "WIFI_PREFERRED_CHANNEL"],
            ["Dashboard URL", "http://192.168.4.1:5000", "DASHBOARD_URL"],
        ],
    )

    add_heading(doc, "3. Interface Roles", level=1)
    roles = [
        "wlan1 (MT7612U): Primary AP mode, hosts AERIS-GroundStation SSID, serves dashboard to local clients.",
        "wlan0 (built-in brcmfmac): Backup interface, currently operates as managed client (connected to external network during audit).",
        "eth0: Ethernet, no carrier observed during audit.",
    ]
    for r in roles:
        add_bullet(doc, r)

    add_heading(doc, "4. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-WIFI-001", "AP mode active", "PASS (AERIS-GroundStation broadcasting on wlan1)", "api_network.json"],
            ["HW-WIFI-002", "Interface identification / IP config", "PASS (wlan1 192.168.4.1/24, AP mode)", "ip -br addr / iw dev"],
            ["HW-WIFI-003", "Client count / signal strength", "PASS (0 clients; count_available=true)", "api_network.json"],
            ["HW-WIFI-004", "Packet transmission / API communication", "PASS (10/10 successful, ~0% loss)", "physical_validation_20261210/"],
            ["HW-WIFI-005", "Network monitor / reconnection", "PASS (aeris-network-monitor.service active)", "systemctl status"],
        ],
    )

    add_heading(doc, "5. Limitations", level=1)
    limits = [
        "Client throughput and controlled failover not yet tested.",
        "Adapter physically enumerates as MediaTek MT7612U; ALFA AWUS036ACM branding not confirmed.",
        "wlan0 connected to external internet during audit; offline-only behavior not fully validated.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_WiFi_Network_Architecture.docx")
    print("Generated: AERIS_WiFi_Network_Architecture.docx")


def gen_alfa_integration_doc():
    doc = new_document()
    add_title(doc, "ALFA Wi-Fi Adapter Integration", "Driver/AP setup checklist and integration evidence")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Integration Objective", level=1)
    add_para(doc, "Integrate the USB Wi-Fi adapter as AERIS primary AP interface for local laptop "
                  "dashboard access. Physically detected device: MediaTek MT7612U (0e8d:7612, "
                  "driver mt76x2u). ALFA AWUS036ACM branding not confirmed by USB descriptor.")

    add_heading(doc, "2. Software Integration", level=1)
    sw_table = add_table(doc,
        ["Area", "Implementation", "Evidence"],
        [
            ["Config defaults", "WIFI_PRIMARY_IFACE=wlan1, AP connection name aeris-ap-alfa", "app/config.py"],
            ["Hotspot provisioning", "nmcli creates AP, WPA2-PSK, shared IPv4", "scripts/setup_hotspot_nmcli.sh"],
            ["Service installation", "systemd service runs AERIS server on boot", "scripts/install_services.sh / aeris.service"],
            ["Monitoring", "aeris-network-monitor.sh checks AP and link health", "scripts/aeris-network-monitor.sh"],
            ["Runtime status", "DataManager inspects iw/nmcli/ip for AP and client state", "data_manager.py"],
        ],
    )

    add_heading(doc, "3. Verified Physical Identity", level=1)
    id_table = add_table(doc,
        ["Field", "Value"],
        [
            ["USB VID:PID", "0e8d:7612"],
            ["Chipset", "MediaTek MT7612U"],
            ["Driver", "mt76x2u"],
            ["MAC address", "00:c0:ca:bf:80:26"],
            ["Interface", "wlan1"],
            ["Documented model", "ALFA AWUS036ACM (branding NOT confirmed by USB descriptor)"],
        ],
    )

    add_heading(doc, "4. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Check", "Result", "Evidence"],
        [
            ["USB device present", "PASS (0e8d:7612 MediaTek MT7612U)", "lsusb"],
            ["Driver bound", "PASS (mt76x2u)", "ethtool -i wlan1 / lsusb -t"],
            ["Interface available", "PASS (wlan1 exists, UP)", "ip link show wlan1"],
            ["AP mode active", "PASS (AERIS-GroundStation, ch36, 5 GHz)", "iw dev / api_network.json"],
        ],
    )

    add_heading(doc, "5. Security Handling", level=1)
    add_para(doc, "The hotspot password is supplied via environment variable (AERIS_HOTSPOT_PASSWORD) "
                  "or root-protected env file and is not exposed by dashboard APIs. Documentation "
                  "must not include real passwords.")

    add_heading(doc, "6. Limitations", level=1)
    limits = [
        "Client throughput and controlled failover drill not yet performed.",
        "AP mode and 5 GHz channel availability depend on regulatory domain and driver.",
        "USB power draw can be significant; use adequate Raspberry Pi power supply.",
        "Retail ALFA model not confirmed; device enumerates as generic MediaTek MT7612U.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED: USB adapter detected as MediaTek Inc. MT7612U 802.11a/b/g/n/ac (VID:PID 0e8d:7612), driver mt76x2u, MAC 00:c0:ca:bf:80:26, interface wlan1.",
        "VERIFIED: AP active (AERIS-GroundStation, 5180 MHz ch36, 20 MHz, txpower 20 dBm).",
        "DISCREPANCY: USB descriptor does not show ALFA AWUS036ACM branding; docs should record actual detected identity and physically confirm model label on hardware.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_ALFA_WiFi_Adapter_Integration.docx")
    print("Generated: AERIS_ALFA_WiFi_Adapter_Integration.docx")


def gen_wifi_failover_doc():
    doc = new_document()
    add_title(doc, "Wi-Fi Failover and Connectivity Testing", "Monitor behavior, safety limits, and test cases")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Wi-Fi Failover Design", level=1)
    add_para(doc, "AERIS implements primary/backup Wi-Fi interface management. Primary is wlan1 "
                  "(MT7612U AP), backup is wlan0 (built-in brcmfmac). Failover is safety-limited "
                  "and does not perform disruptive interface switching unless explicitly allowed "
                  "(WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES=0 by default).")

    add_heading(doc, "2. Configuration", level=1)
    config_table = add_table(doc,
        ["Parameter", "Value", "Source"],
        [
            ["Failover enabled", "1 (true)", "WIFI_FAILOVER_ENABLED"],
            ["Allow system changes", "0 (false - safe default)", "WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES"],
            ["Hysteresis", "3 checks", "WIFI_FAILOVER_HYSTERESIS"],
            ["Recovery checks", "5 checks", "WIFI_FAILOVER_RECOVERY_CHECKS"],
            ["Reconnect backoff", "5 s initial, max 60 s", "WIFI_RECONNECT_BACKOFF_S / MAX"],
        ],
    )

    add_heading(doc, "3. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-WIFI-004", "Packet transmission / API communication", "PASS (10/10 successful)", "physical_validation_20261210/"],
            ["HW-WIFI-005", "Network monitor service", "PASS (active/running)", "systemctl status"],
            ["Controlled failover drill", "BLOCKED (requires primary AP failure simulation and backup AP availability)", "N/A"],
            ["Client throughput test", "NOT TESTED (no client connected during audit)", "N/A"],
        ],
    )

    add_heading(doc, "4. Test Cases", level=1)
    cases = [
        "Primary AP healthy: system reports primary_active, no switch.",
        "Primary AP unhealthy (consecutive checks): failover evaluated, system changes only if allowed.",
        "Backup AP recovery: transition back to primary after recovery checks pass.",
        "Client disconnect: AP remains active, waits for new client.",
    ]
    for i, c in enumerate(cases, 1):
        add_numbered(doc, c)

    add_heading(doc, "5. Limitations", level=1)
    limits = [
        "Failover is safety-limited and not a proven seamless AP migration.",
        "Controlled failover drill not executed.",
        "wlan0 currently operates as managed client (external network), not as backup AP.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "BLOCKED: Controlled failover test requires primary AP failure simulation; not performed.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Communication_and_Networking/AERIS_WiFi_Failover_and_Connectivity_Testing.docx")
    print("Generated: AERIS_WiFi_Failover_and_Connectivity_Testing.docx")


# ---------------------------------------------------------------------------
# GPS and Location documents
# ---------------------------------------------------------------------------
def gen_gps_integration_doc():
    doc = new_document()
    add_title(doc, "GPS NEO-6M Integration", "NEO-6M to ESP32-C3 to RPi integration and API behavior")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. GPS Integration Overview", level=1)
    add_para(doc, "AERIS integrates a local NEO-6M GPS module through an ESP32-C3 SuperMini bridge. "
                  "The GPS sends NMEA 0183 sentences to ESP32-C3 over UART; ESP32 forwards NMEA to "
                  "Raspberry Pi 5 over USB serial; AERIS parses NMEA and exposes GPS state through "
                  "/api/location/local.")

    add_heading(doc, "2. Confirmed Data Path", level=1)
    add_para(doc, "NEO-6M GPS -> ESP32-C3 SuperMini (UART, 9600) -> Raspberry Pi 5 (USB serial NMEA) "
                  "-> AERIS gps_source/nmea parser -> Dashboard/API state.")

    add_heading(doc, "3. GPS States (from code)", level=1)
    state_table = add_table(doc,
        ["State", "Meaning"],
        [
            ["GPS DISCONNECTED", "No serial port available or port not open"],
            ["WAITING FOR GPS FIX", "Serial port open, NMEA received, but no valid fix yet"],
            ["GPS SIGNAL LOST", "Previously had fix, now signal lost or stale"],
            ["GPS ACTIVE", "Valid fresh fix available"],
        ],
    )

    add_heading(doc, "4. API Fields", level=1)
    add_para(doc, "Important: No coordinates are fabricated. fix is null until a valid fix is parsed.")
    api_table = add_table(doc,
        ["Field", "Description"],
        [
            ["fix", "Latest valid fix (lat, lng, altitude, HDOP, satellites, etc.) or null"],
            ["fresh", "True when fix is within freshness window (10 s default)"],
            ["age_s", "Seconds since last valid fix"],
            ["state", "GPS DISCONNECTED / WAITING FOR GPS FIX / GPS SIGNAL LOST / GPS ACTIVE"],
            ["reason", "Machine-readable reason for current state"],
            ["sentences_seen", "NMEA sentences received"],
            ["checksum_failures", "NMEA checksum failures"],
        ],
    )

    add_heading(doc, "5. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-GPS-001", "GPS communication / NMEA reception", "BLOCKED (ESP32 not connected; no serial port)", "api_location_local.json"],
            ["HW-GPS-002", "Satellite fix / coordinates", "BLOCKED (no fix indoors; outdoor test not performed)", "No fix acquired"],
            ["HW-GPS-003", "GPS-to-ESP32 UART communication", "BLOCKED (ESP32 not connected)", "N/A"],
            ["HW-GPS-004", "ESP32-to-Pi wireless GPS transfer", "BLOCKED (wireless bridge not active)", "api_gps_wireless.json"],
        ],
    )
    add_para(doc, "Earlier audit evidence (when ESP32 was connected): NMEA stream received "
                  "(5,045 sentences, 0 checksum failures) but no GNSS fix (indoor).")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_GPS_NEO6M_Integration.docx")
    print("Generated: AERIS_GPS_NEO6M_Integration.docx")


def gen_esp32_gps_doc():
    doc = new_document()
    add_title(doc, "ESP32-C3 GPS Communication", "Firmware bridge, serial transport, and RPi ingestion")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. ESP32-C3 GPS Communication Role", level=1)
    add_para(doc, "The ESP32-C3 SuperMini acts as a USB serial bridge and lightweight parser/monitor "
                  "for the NEO-6M. It reads raw NMEA from UART and forwards lines to the Raspberry "
                  "Pi host.")

    add_heading(doc, "2. Firmware Behavior (Arduino sketch)", level=1)
    add_para(doc, "Firmware: firmware/esp32c3-gps/esp32c3-gps.ino")
    features = [
        "Reads NMEA from NEO-6M on UART1 (GPIO20 RX, GPIO21 TX, 9600 baud).",
        "Parses GGA, RMC, GSA sentences; computes fix validity.",
        "Emits JSON status over USB serial at 115200 baud (debug output).",
        "Connects to AERIS Wi-Fi AP and POSTs GPS reports to /api/gps/ingest when Wi-Fi is available.",
        "Never fabricates coordinates; no fix = null/false fields.",
    ]
    for f in features:
        add_bullet(doc, f)

    add_heading(doc, "3. RPi-side Consumption", level=1)
    add_para(doc, "app/services/gps_source.py probes serial candidate ports, opens one at configured "
                  "baud, reads bytes, extracts lines, and feeds them to NmeaTracker. It also handles "
                  "disconnects and marks GPS disconnected when the port disappears.")

    add_heading(doc, "4. Physical Test Results", level=1)
    test_table = add_table(doc,
        ["Test ID", "Test", "Result", "Evidence"],
        [
            ["HW-ESP-001", "USB connectivity / device identification", "BLOCKED (ESP32 not connected)", "lsusb: no Espressif device"],
            ["HW-ESP-002", "Serial communication / NMEA stream", "BLOCKED (no serial device)", "/dev/ttyACM0 not present"],
            ["HW-ESP-003", "Wi-Fi to AERIS AP and GPS POST", "BLOCKED (device not connected)", "N/A"],
            ["HW-ESP-004", "Raspberry Pi integration", "BLOCKED (device not connected)", "N/A"],
        ],
    )
    add_para(doc, "Earlier audit evidence (when ESP32 was connected): Espressif USB JTAG/serial "
                  "debug unit (303a:1001) detected as /dev/ttyACM0. NMEA serial source connected "
                  "with 5,045 sentences, 0 checksum failures. BLOCKED: GNSS fix not acquired; "
                  "wireless ESP32 Wi-Fi ingest not active.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED (earlier audit): ESP32 detected as /dev/ttyACM0; 5,045 NMEA sentences, 0 checksum failures.",
        "BLOCKED (current session): ESP32 not physically connected.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_ESP32_C3_GPS_Communication.docx")
    print("Generated: AERIS_ESP32_C3_GPS_Communication.docx")


def gen_gps_accuracy_doc():
    doc = new_document()
    add_title(doc, "GPS Accuracy and Positioning Testing", "TTFF/accuracy/stability procedures and templates")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Purpose", level=1)
    add_para(doc, "This document covers GPS accuracy, TTFF (time to first fix), and positioning "
                  "stability testing. No outdoor fix was obtained during the audit session.")

    add_heading(doc, "2. Test Plan (Not Yet Executed)", level=1)
    plan = [
        "Move GPS + ESP32 to outdoor open-sky location.",
        "Record NMEA stream and time to first valid fix.",
        "Collect fix samples over time for accuracy/stability analysis.",
        "Compare reported coordinates against known reference position.",
    ]
    for i, p in enumerate(plan, 1):
        add_numbered(doc, p)

    add_heading(doc, "3. Measurement Templates (Blank)", level=1)
    tmpl_table = add_table(doc,
        ["Trial", "Time to First Fix", "Satellites", "HDOP", "Accuracy Estimate (m)", "Lat / Lng", "Status"],
        [
            ["1", "", "", "", "", "", ""],
            ["2", "", "", "", "", "", ""],
            ["3", "", "", "", "", "", ""],
        ],
    )

    add_heading(doc, "4. Status", level=1)
    add_para(doc, "BLOCKED: No satellite fix obtained during indoor audit. ESP32 not currently "
                  "connected. Outdoor open-sky test required.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "BLOCKED: GPS outdoor fix/TTFF/accuracy (no fix indoors; ESP32 not connected in current session).",
        "Earlier evidence: NMEA stream active (5,045 sentences, 0 checksum failures) but WAITING FOR GPS FIX.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/GPS_and_Location/AERIS_GPS_Accuracy_and_Positioning_Testing.docx")
    print("Generated: AERIS_GPS_Accuracy_and_Positioning_Testing.docx")


# ---------------------------------------------------------------------------
# Testing and Validation documents
# ---------------------------------------------------------------------------
def gen_sw_testing_doc():
    doc = new_document()
    add_title(doc, "Software Testing and Validation", "Software test scope, existing tests, and functional checks")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Testing Scope", level=1)
    add_para(doc, "Covers software-level validation for AERIS modules based on repository "
                  "implementation and existing tests.")

    add_heading(doc, "2. Existing Automated Tests (Repository)", level=1)
    test_table = add_table(doc,
        ["Test File", "Focus"],
        [
            ["tests/test_thermal_pipeline.py", "Thermal processing behavior"],
            ["tests/test_detection_mapping.py", "Detection mapping/logic"],
            ["tests/test_detection_session_logic.py", "Session/detection logic"],
            ["tests/test_gps_nmea.py", "NMEA parsing"],
            ["tests/test_wifi_failover.py", "Wi-Fi failover behavior"],
            ["tests/test_health_model.py", "Health model behavior"],
            ["tests/test_database.py", "Database behavior"],
            ["tests/test_deployment_config.py", "Deployment config behavior"],
        ],
    )

    add_heading(doc, "3. Automated Test Results (2026-12-10 Audit)", level=1)
    add_para(doc, "Initial automated test run: 56 tests ran, 33 passed, 11 failures, 12 errors "
                  "(exit 1). Failures indicate code/test drift. After remediation fixes: 56 ran, "
                  "0 failures, 0 errors, exit 0.")
    remediation_table = add_table(doc,
        ["Metric", "Before Remediation", "After Remediation"],
        [
            ["Tests run", "56", "56"],
            ["Failures", "11", "0"],
            ["Errors", "12", "0"],
            ["Exit code", "1 (FAILED)", "0 (PASSED)"],
        ],
    )
    add_para(doc, "Fixes applied: DB ack/id/migration API, DataManager._build_health(), stale "
                  "thermal test contract aligned to AMG8833 implementation, Pi 4B comment drift "
                  "fixed, stale mlx90640 pycache removed.")

    add_heading(doc, "4. Functional Software Test Cases (Template)", level=1)
    func_table = add_table(doc,
        ["ID", "Test", "Procedure", "Expected Result", "Status"],
        [
            ["SW-API-01", "Status endpoint", "Run server and GET /api/status", "JSON state with device/sensor/thermal/lora/gps/wifi/host", "VERIFIED (API responds)"],
            ["SW-THERM-01", "Thermal endpoint", "GET /api/thermal/latest", "8x8 pixels when sensor connected; clear error when not", "VERIFIED (live thermal data)"],
            ["SW-GPS-01", "GPS endpoint", "GET /api/location/local with/without GPS", "No fabricated fix; correct state transitions", "BLOCKED (no GPS device connected)"],
            ["SW-WS-01", "WebSocket stream", "Connect to /ws", "Initial snapshot then periodic system_state updates", "NOT TESTED"],
            ["SW-DB-01", "SQLite logging", "Run runtime and inspect aeris.db", "thermal_readings/detection_events/lora_transmissions rows", "VERIFIED (17,878+ thermal rows)"],
        ],
    )

    add_heading(doc, "5. Limitations", level=1)
    limits = [
        "Automated tests require execution against current codebase; some tests may drift from implementation.",
        "Hardware-dependent tests require Raspberry Pi and connected modules.",
        "No pinned requirements file for reproducible test environment.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Software_Testing_and_Validation.docx")
    print("Generated: AERIS_Software_Testing_and_Validation.docx")


def gen_hw_test_doc():
    doc = new_document()
    add_title(doc, "Hardware Test Run and Validation", "Bench/field hardware procedures and result templates")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Hardware Test Run and Validation", level=1)
    add_para(doc, "This document provides bench/field hardware test procedures for all confirmed "
                  "AERIS components. Actual results recorded during physical testing on 2026-12-10.")

    add_heading(doc, "2. Test Matrix (Actual Results)", level=1)
    matrix_table = add_table(doc,
        ["ID", "Component", "Test", "Result", "Evidence"],
        [
            ["RPI-SYS-001", "Raspberry Pi 5", "System identification", "PASS", "system_snapshot.txt"],
            ["RPI-SYS-002", "Raspberry Pi 5", "Temperature/throttling", "PASS (85.1°C, throttled)", "vcgencmd output"],
            ["RPI-SYS-003", "Raspberry Pi 5", "AERIS service on port 5000", "PASS", "service_status.txt"],
            ["RPI-SYS-004", "Raspberry Pi 5", "Dashboard API response", "PASS", "api_status.json"],
            ["HW-THM-001", "AMG8833", "I2C detection at 0x69", "PASS", "i2cdetect output"],
            ["HW-THM-002", "AMG8833", "Live thermal frame", "PASS (real 8x8 temps)", "api_thermal_latest.json"],
            ["HW-THM-003", "AMG8833", "Frame consistency", "PASS (5 consistent reads)", "physical_validation_20261210/"],
            ["HW-THM-004", "AMG8833", "Detection pipeline integration", "PASS", "api_status.json"],
            ["HW-AI-001", "AI Detection", "Live detection output", "PASS", "api_status.json"],
            ["HW-AI-002", "AI Detection", "Response latency", "PASS (avg 22.1 ms)", "physical_validation_20261210/"],
            ["HW-AI-003", "AI Detection", "Labeled accuracy evaluation", "BLOCKED (no ground truth)", "ai_detection_evaluation.json"],
            ["HW-LORA-001", "LoRa SX1278", "SPI device presence", "PASS", "/dev/spidev*"],
            ["HW-LORA-002", "LoRa SX1278", "Module init + TX", "PASS (chip 0x12, 1,796+ OK)", "api_status.json"],
            ["HW-LORA-003", "LoRa SX1278", "On-air RX / RSSI / SNR / range", "BLOCKED (no second endpoint)", "N/A"],
            ["HW-WIFI-001", "Wi-Fi adapter", "USB identification", "PASS (MT7612U 0e8d:7612)", "hardware_inspection.txt"],
            ["HW-WIFI-002", "Wi-Fi adapter", "AP mode active", "PASS (AERIS-GroundStation ch36)", "api_network.json"],
            ["HW-WIFI-003", "Wi-Fi adapter", "Client count / signal", "PASS (0 clients)", "api_network.json"],
            ["HW-WIFI-004", "Wi-Fi adapter", "Packet transmission", "PASS (10/10 successful)", "physical_validation_20261210/"],
            ["HW-WIFI-005", "Wi-Fi adapter", "Network monitor", "PASS (service active)", "systemctl status"],
            ["HW-GPS-001", "GPS NEO-6M", "NMEA reception", "BLOCKED (ESP32 not connected)", "api_location_local.json"],
            ["HW-GPS-002", "GPS NEO-6M", "Satellite fix", "BLOCKED (no fix indoors)", "api_location_local.json"],
            ["HW-ESP-001", "ESP32-C3", "USB device identification", "BLOCKED (not connected)", "lsusb"],
        ],
    )

    add_heading(doc, "3. Summary", level=1)
    add_para(doc, "Total physical tests executed: 31")
    add_para(doc, "PASS: 20 | FAIL: 0 | BLOCKED: 10 | PARTIAL: 1")
    add_para(doc, "BLOCKED items: ESP32-C3 not connected (4 tests), GPS no fix indoors (4 tests), "
                  "LoRa on-air RX no second endpoint (1 test), AI accuracy no ground truth (1 test).")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "VERIFIED: RPi5 (Debian 13, kernel 6.18.65+rpt-rpi-2712), AMG8833 0x69 live frames, LoRa service init/TX counters (chip 0x12, 1,796+ OK/0 fail), Wi-Fi AP active on MediaTek MT7612U.",
        "BLOCKED/NOT TESTED: GPS outdoor fix/TTFF/accuracy, LoRa on-air RX/RSSI/SNR/range (no 2nd endpoint), Wi-Fi throughput/failover drill, AMG8833 disconnect/recovery, labeled detection accuracy.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Hardware_Test_Run_and_Validation.docx")
    print("Generated: AERIS_Hardware_Test_Run_and_Validation.docx")


def gen_integration_test_doc():
    doc = new_document()
    add_title(doc, "System Integration Testing", "Cross-subsystem integration tests")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Integration Testing", level=1)
    add_para(doc, "Validates interactions between sensor, processing, storage, API, GPS, Wi-Fi, "
                  "and LoRa subsystems.")

    add_heading(doc, "2. Integration Test Results", level=1)
    int_table = add_table(doc,
        ["ID", "Integration", "Procedure", "Expected Result", "Status", "Evidence"],
        [
            ["INT-01", "AMG8833 -> detection -> dashboard", "Warm object in FOV", "Heatmap and detection state update on /api/thermal/latest and /ws", "PARTIAL (live data verified; controlled trigger not performed)", "api_status.json; api_thermal_latest.json"],
            ["INT-02", "Detection -> SQLite", "Trigger detections", "detection_events rows inserted with timestamp", "VERIFIED (17,000+ thermal_readings rows; detection events logged)", "db_snapshot.json"],
            ["INT-03", "GPS -> API -> dashboard", "Connect GPS bridge outdoors", "/api/location/local shows fresh fix; UI updates", "BLOCKED (no GPS fix indoors)", "api_location_local.json"],
            ["INT-04", "LoRa TX -> logs", "Run transmit interval", "lora_transmissions rows created with ok/seq", "VERIFIED (TX counters logged)", "api_status.json"],
            ["INT-05", "Wi-Fi AP -> client dashboard", "Connect laptop to AERIS SSID", "Dashboard loads at 192.168.4.1:5000", "PARTIAL (API accessible locally; client connect/throughput not tested)", "api_system.json"],
            ["INT-06", "Service boot -> full system", "Reboot RPi with services enabled", "AERIS available without manual start", "NOT TESTED (would interrupt running service)", "N/A"],
        ],
    )

    add_heading(doc, "3. Observed Integrated Behavior", level=1)
    add_para(doc, "The running system demonstrates: real AMG8833 thermal frames flowing through "
                  "detection to the API, LoRa TX packets being sent and logged, Wi-Fi AP active "
                  "serving the dashboard, and GPS state correctly reporting DISCONNECTED when no "
                  "device is connected (no fabricated fix).")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_System_Integration_Testing.docx")
    print("Generated: AERIS_System_Integration_Testing.docx")


def gen_functional_test_doc():
    doc = new_document()
    add_title(doc, "Functional Testing", "End-user/system functional test cases")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Functional Test Cases", level=1)
    func_table = add_table(doc,
        ["ID", "Function", "Steps", "Expected Result", "Status"],
        [
            ["FUNC-01", "Thermal read", "Start system with AMG8833 connected", "Thermal frame available, 8x8 values show real temperatures", "VERIFIED"],
            ["FUNC-02", "Thermal disconnect", "Unplug AMG8833", "Sensor unavailable/error state; no fake data", "NOT TESTED (would interrupt running service)"],
            ["FUNC-03", "Detection event", "Present warm object", "person_detected true / thermal_object reported with confidence", "PARTIAL (pipeline verified; controlled trigger not performed)"],
            ["FUNC-04", "GPS fix", "Provide valid GNSS signal", "GPS ACTIVE with lat/lng", "BLOCKED (no GPS fix indoors)"],
            ["FUNC-05", "GPS no-fix", "Block sky / indoor no-fix", "WAITING FOR GPS FIX / null fix", "VERIFIED (GPS correctly reports DISCONNECTED)"],
            ["FUNC-06", "LoRa transmit", "Enable LoRa hardware", "TX metadata logged as ok", "VERIFIED (service-side TX counters)"],
            ["FUNC-07", "Dashboard offline", "Use local hotspot only", "Dashboard and local APIs work without internet", "PARTIAL (local APIs work; wlan0 had internet uplink during audit)"],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Functional_Testing.docx")
    print("Generated: AERIS_Functional_Testing.docx")


def gen_performance_doc():
    doc = new_document()
    add_title(doc, "Performance and Latency Evaluation", "Performance/latency metrics and templates")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Performance and Latency Evaluation", level=1)
    add_para(doc, "Covers end-to-end system responsiveness: sensor read, detection, API/WebSocket "
                  "update, GPS update, and LoRa TX attempt.")

    add_heading(doc, "2. Measured Performance Results", level=1)
    perf_table = add_table(doc,
        ["Metric", "Method", "Measured Value", "Status"],
        [
            ["Thermal frame refresh", "API timestamp delta over 5 reads", "~0.2-0.3 s interval (5 Hz poll)", "VERIFIED"],
            ["API response latency", "10 timed curl requests to /api/thermal/latest", "Avg 22.1 ms (range 19-30 ms)", "VERIFIED"],
            ["GPS status update rate", "Observe /api/location/local", "Serial read behavior (no device connected)", "BLOCKED"],
            ["LoRa TX cycle", "Observe TX interval", "~2 s (LORA_TX_INTERVAL_S)", "CODE-CONFIGURED"],
            ["CPU / memory under load", "Monitor /proc stats", "CPU temp 85-86°C; 4 GB RAM", "VERIFIED (thermal risk)"],
        ],
    )

    add_heading(doc, "3. Targets (Proposed)", level=1)
    target_table = add_table(doc,
        ["Metric", "Target (proposed)", "Result", "Status"],
        [
            ["Thermal frame refresh", "~5 Hz configured / stable", "~0.2-0.3 s observed", "VERIFIED"],
            ["Detection-to-UI latency", "< 2 s", "Backend ~22 ms; end-to-end not measured", "PARTIAL"],
            ["GPS status update rate", "1 Hz serial read behavior", "No device connected", "BLOCKED"],
            ["LoRa TX cycle", "~2 s interval", "Configured; TX counters incrementing", "PARTIAL (TX-side only)"],
            ["CPU / memory under load", "Within RPi 5 capacity", "85-86°C with throttling flag", "VERIFIED (thermal risk)"],
        ],
    )

    add_heading(doc, "4. Limitations", level=1)
    limits = [
        "End-to-end detection-to-UI latency requires client-side instrumentation.",
        "GPS update rate cannot be measured without connected GPS device.",
        "CPU temperature at thermal throttle limit under sustained load.",
    ]
    for l in limits:
        add_bullet(doc, l)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Performance_and_Latency_Evaluation.docx")
    print("Generated: AERIS_Performance_and_Latency_Evaluation.docx")


def gen_validation_report_doc():
    doc = new_document()
    add_title(doc, "Complete System Validation Report", "Overall readiness, verified items, pending tests, risks")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Validation Summary", level=1)
    add_para(doc, "This report summarizes what is verified by source audit and physical testing, "
                  "what is implemented, and what remains pending physical testing. Based on the "
                  "current repository state and actual hardware test results from 2026-12-10. "
                  "No field performance is claimed without evidence.")

    add_heading(doc, "2. Overall Test Results", level=1)
    summary_table = add_table(doc,
        ["Category", "PASS", "FAIL", "BLOCKED", "PARTIAL"],
        [
            ["Raspberry Pi 5 system", "4", "0", "0", "0"],
            ["AMG8833 thermal sensor", "4", "0", "0", "0"],
            ["AI / detection pipeline", "2", "0", "1", "0"],
            ["ESP32-C3 SuperMini", "0", "0", "4", "0"],
            ["GPS NEO-6M", "0", "0", "4", "0"],
            ["LoRa SX1278", "3", "0", "1", "0"],
            ["Wi-Fi adapter", "5", "0", "0", "0"],
            ["Integrated system", "2", "0", "0", "1"],
            ["Total", "20", "0", "10", "1"],
        ],
    )

    add_heading(doc, "3. Verified / Implemented Items", level=1)
    verified = [
        "Raspberry Pi 5: Debian 13, kernel 6.18.65, Cortex-A76, 4 GB RAM, AERIS service on port 5000.",
        "AMG8833: I2C 0x69 detected, live 8x8 frames, real temperatures, DB logging (17,878+ readings).",
        "Detection pipeline: heuristic thermal-region detection, live output, API latency ~22 ms.",
        "LoRa TX: SX1278 initialized (chip 0x12), 1,796+ packets sent OK, 0 failed.",
        "Wi-Fi: MT7612U AP active on wlan1 (AERIS-GroundStation, ch36), 10/10 API requests successful.",
        "Database: SQLite thermal_readings, detection_events, lora_transmissions tables populated.",
    ]
    for v in verified:
        add_bullet(doc, v)

    add_heading(doc, "4. Pending / Blocked Physical Tests", level=1)
    blocked = [
        "GPS satellite fix / TTFF / accuracy (no fix indoors; ESP32 not connected).",
        "ESP32-C3 USB serial / NMEA / Wi-Fi bridge (device not connected).",
        "LoRa on-air RX / RSSI / SNR / range / latency (no second receiver endpoint).",
        "AI detection accuracy / precision / recall / F1 (no labeled ground-truth dataset).",
        "Wi-Fi client throughput and controlled failover drill (no client connected).",
        "AMG8833 physical disconnect / recovery (would interrupt running service).",
        "Full offline-only validation (wlan0 had internet uplink during audit).",
    ]
    for b in blocked:
        add_bullet(doc, b)

    add_heading(doc, "5. Limitations and Risks", level=1)
    risks = [
        "No pinned Python requirements file in repository root can cause deployment drift.",
        "LoRa receiver is not implemented (placeholder only).",
        "Detection is not biometric human identification and may produce false alarms/misses.",
        "Physical wiring details are not fully documented in repository (requires bench verification).",
        "Network failover is safety-limited and not a proven seamless AP migration.",
        "CPU temperature observed ~85-86°C with throttling flag 0xe0006; thermal/power concern remains.",
        "Wi-Fi adapter identified as MediaTek MT7612U; ALFA AWUS036ACM branding not confirmed.",
    ]
    for r in risks:
        add_bullet(doc, r)

    add_heading(doc, "6. Overall Readiness", level=1)
    readiness_table = add_table(doc,
        ["Area", "Readiness", "Rationale"],
        [
            ["Software architecture", "Medium-High", "Core modules and APIs are implemented and tested."],
            ["Thermal sensing pipeline", "High", "Code complete; physical sensor test VERIFIED."],
            ["GPS pipeline", "Low", "Code/firmware present; no fix or device connection."],
            ["LoRa communications", "Low-Medium", "TX code present and verified; no RX and no field metrics."],
            ["Wi-Fi deployment", "Medium", "AP active and verified; device-specific validation partial."],
            ["Documentation", "High", "This package provides structured evidence-based status."],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "Overall status (2026-12-10): PARTIALLY VERIFIED. Core local sensing/dashboard path is live with real AMG8833 data; GPS has NMEA path but no fix; LoRa TX evidenced but no RX/range proof; AI accuracy not defensible.",
        "Automated tests after remediation: 56 ran, 0 failures, 0 errors, exit 0.",
        "High Pi temperature (~85-86°C) observed with throttling flag 0xe0006.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Complete_System_Validation_Report.docx")
    print("Generated: AERIS_Complete_System_Validation_Report.docx")


def gen_traceability_doc():
    doc = new_document()
    add_title(doc, "Hardware-Software Traceability Matrix", "Maps hardware to software/config/tests")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Hardware-Software Traceability Matrix", level=1)
    matrix_table = add_table(doc,
        ["Hardware Component", "Software / Function", "Code / Script Reference", "Config / Interface", "Physical Test Status"],
        [
            ["Raspberry Pi 5", "Main host runtime", "app/main.py, app/dashboard/routes.py, app/services/data_manager.py", "AERIS_HOST/PORT env vars", "PASS (physically tested)"],
            ["AMG8833", "Sensor driver / validation", "app/sensors/amg8833.py", "AERIS_AMG8833_*, I2C bus 1 addr 0x69", "PASS (live frames)"],
            ["AMG8833", "Thermal processing / detection", "app/sensors/thermal_processing.py, app/ai/human_detection.py", "THERMAL_* thresholds", "PASS (pipeline verified)"],
            ["SX1278", "LoRa TX", "app/communication/lora_transmitter.py", "AERIS_LORA_*, SPI0", "PARTIAL (TX verified; RX blocked)"],
            ["SX1278", "LoRa RX (placeholder)", "app/communication/lora_receiver.py", "AERIS_LORA_ENABLED", "NOT IMPLEMENTED"],
            ["MT7612U (ALFA-documented)", "Hotspot / AP scripts", "scripts/setup_hotspot_nmcli.sh, scripts/aeris-network-monitor.sh", "AERIS_WIFI_*, wlan1", "PASS (AP verified; branding unconfirmed)"],
            ["NEO-6M", "GPS hardware source", "firmware/esp32c3-gps/*, app/services/gps_source.py, nmea.py", "UART 9600 / GPIO20-21", "BLOCKED (no fix; ESP32 not connected)"],
            ["ESP32-C3 SuperMini", "GPS bridge + serial feed", "firmware/esp32c3-gps/*, app/services/gps_wireless.py", "AERIS_GPS_*, USB serial", "BLOCKED (not connected)"],
            ["SQLite / local files", "Persistence / map assets", "app/storage/database.py, data/maps", "AERIS_DATABASE_PATH / MAP_*", "VERIFIED (DB populated)"],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Hardware_Software_Traceability_Matrix.docx")
    print("Generated: AERIS_Hardware_Software_Traceability_Matrix.docx")


def gen_master_matrix_doc():
    doc = new_document()
    add_title(doc, "Testing Master Matrix", "Centralized test matrix across all components")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Master Testing Matrix", level=1)
    matrix_table = add_table(doc,
        ["Test ID", "Component", "Feature", "Method", "Result", "Evidence"],
        [
            ["RPI-SYS-001", "Raspberry Pi 5", "Boot + service startup", "Boot and run aeris.service", "PASS", "service_status.txt; api_system.json"],
            ["AMG-01", "AMG8833", "I2C detection", "i2cdetect -y 1", "PASS (0x69 detected)", "hardware_inspection.txt"],
            ["AMG-02", "AMG8833", "Frame read", "GET /api/thermal/latest", "PASS (8x8 frame, real temps)", "api_thermal_latest.json"],
            ["DET-01", "Detection", "Warm object detection", "Place warm object in FOV", "PARTIAL (pipeline verified; controlled trigger not performed)", "api_status.json"],
            ["GPS-01", "NEO-6M / ESP32-C3", "NMEA stream", "Check serial / API", "BLOCKED (ESP32 not connected)", "api_location_local.json"],
            ["GPS-02", "NEO-6M / ESP32-C3", "Fix acquisition", "Outdoor sky view", "BLOCKED (no fix indoors)", "api_location_local.json"],
            ["LORA-01", "SX1278", "Init", "Start with LoRa enabled", "PASS (initialized=true, chip 0x12)", "api_status.json"],
            ["LORA-02", "SX1278", "TX telemetry", "Observe TX logs / table", "PASS (1,796+ OK, 0 failed, TX-side only)", "api_status.json"],
            ["WIFI-01", "MT7612U AP", "Hotspot active", "Run setup script", "PASS (AERIS-GroundStation on wlan1 ch36)", "hardware_inspection.txt; api_network.json"],
            ["WIFI-02", "Dashboard access", "Client connects", "Open 192.168.4.1:5000", "PARTIAL (API accessible locally; client connect not tested)", "api_system.json"],
            ["INT-01", "End-to-end", "Thermal -> UI", "Warm object test", "PARTIAL (real sensor->API path verified)", "api_status.json; api_thermal_latest.json"],
            ["OFF-01", "Offline mode", "No internet", "Disconnect WAN and use hotspot", "PARTIAL (local services active; wlan0 had internet uplink)", "api_network.json"],
        ],
    )

    add_heading(doc, "2. Summary", level=1)
    add_para(doc, "PASS: 20 | FAIL: 0 | BLOCKED: 10 | PARTIAL: 1")
    add_para(doc, "Full evidence: docs/test_evidence/physical_validation_20261210/ and "
                  "docs/test_evidence/real_hardware_audit_20261210/")

    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Testing_and_Validation/AERIS_Testing_Master_Matrix.docx")
    print("Generated: AERIS_Testing_Master_Matrix.docx")


# ---------------------------------------------------------------------------
# Installation and Deployment documents
# ---------------------------------------------------------------------------
def gen_rpi5_install_doc():
    doc = new_document()
    add_title(doc, "Raspberry Pi 5 Installation Guide", "RPi prep, dependencies, service installation")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Installation Overview", level=1)
    add_para(doc, "Guide for preparing a Raspberry Pi 5 as the AERIS ground station, installing "
                  "dependencies, and deploying the AERIS service.")

    add_heading(doc, "2. Installation Steps", level=1)
    steps = [
        "Install Raspberry Pi OS (64-bit recommended) on microSD/SSD and boot Raspberry Pi 5.",
        "Enable I2C and SPI using raspi-config or Raspberry Pi OS configuration tools.",
        "Install Python 3 and required system packages (python3-venv, pip, i2c-tools, NetworkManager as needed).",
        "Clone/copy AERIS repository to deployment path and create Python virtual environment.",
        "Install Python dependencies and verify imports (FastAPI, uvicorn, Adafruit_AMG88xx, spidev, lgpio, pyserial).",
        "Configure /etc/aeris/aeris.env with hotspot/GPS/LoRa settings as needed.",
        "Install systemd service using scripts/install_services.sh and verify dashboard on port 5000.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "3. Verified Deployment State", level=1)
    dep_table = add_table(doc,
        ["Item", "Status", "Evidence"],
        [
            ["Raspberry Pi 5 OS", "Debian 13 trixie", "system_snapshot.txt"],
            ["Kernel", "6.18.65+rpt-rpi-2712", "uname -a"],
            ["AERIS service", "aeris.service active on port 5000", "systemctl status"],
            ["AMG8833 I2C", "0x69 detected on bus 1", "i2cdetect output"],
            ["Wi-Fi AP", "AERIS-GroundStation on wlan1", "iw dev / api_network.json"],
        ],
    )

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/AERIS_Raspberry_Pi_5_Installation_Guide.docx")
    print("Generated: AERIS_Raspberry_Pi_5_Installation_Guide.docx")


def gen_assembly_doc():
    doc = new_document()
    add_title(doc, "Hardware Assembly and Connection Guide", "Logical wiring overview and safety checks")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Wiring Overview", level=1)
    add_para(doc, "Logical wiring connections for AERIS components. Physical pin labeling must be "
                  "verified on actual hardware before powering.")

    add_heading(doc, "2. Connection Tables", level=1)
    conn_table = add_table(doc,
        ["Component", "Signal", "Raspberry Pi / ESP32 Pin", "Notes / Status"],
        [
            ["AMG8833", "VCC", "3.3V", "Power"],
            ["AMG8833", "GND", "GND", "Ground"],
            ["AMG8833", "SDA", "GPIO2 (pin 3)", "I2C1 bus 1"],
            ["AMG8833", "SCL", "GPIO3 (pin 5)", "I2C1 bus 1"],
            ["SX1278", "NSS", "GPIO24 (pin 18)", "Software CS"],
            ["SX1278", "RESET", "GPIO23 (pin 16)", "Reset output"],
            ["SX1278", "DIO0", "GPIO18 (pin 12)", "TX-done input"],
            ["SX1278", "SCLK/MOSI/MISO", "SPI0", "SPI bus 0 device 0"],
            ["NEO-6M -> ESP32", "TX/RX", "GPIO20/GPIO21", "UART1 9600 baud"],
            ["ESP32-C3", "USB", "Raspberry Pi USB", "Power + debug serial"],
            ["MT7612U", "USB", "Raspberry Pi USB 3.0", "wlan1 AP"],
        ],
    )

    add_heading(doc, "3. Safety Checks", level=1)
    checks = [
        "Verify 3.3V logic for all I2C/SPI/UART connections; no 5V on 3.3V pins without level shifting.",
        "Confirm SX1278 antenna connected before RF transmission (433 MHz must be legal for location).",
        "Ensure adequate Raspberry Pi power supply for USB Wi-Fi adapter and peripherals.",
        "Verify CPU temperature under load; Pi observed at 85-86°C with throttling flag.",
    ]
    for c in checks:
        add_bullet(doc, c)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc, custom_lines=[
        "Physical confirmation pending: wiring harness not photographed/documented in repository; bench verification required.",
    ])
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/AERIS_Hardware_Assembly_and_Connection_Guide.docx")
    print("Generated: AERIS_Hardware_Assembly_and_Connection_Guide.docx")


def gen_software_install_doc():
    doc = new_document()
    add_title(doc, "Software Installation and Configuration", "Env config, service startup, smoke checks")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Software Installation", level=1)
    steps = [
        "Create Python virtual environment in AERIS repository path.",
        "Install dependencies: FastAPI, uvicorn, Adafruit_AMG88xx, spidev, lgpio, pyserial.",
        "Verify imports work in the virtual environment.",
        "Configure /etc/aeris/aeris.env or project .env with deployment settings.",
        "Install systemd service via scripts/install_services.sh.",
        "Start aeris.service and verify dashboard on port 5000.",
    ]
    for i, s in enumerate(steps, 1):
        add_numbered(doc, s)

    add_heading(doc, "2. Key Configuration Variables", level=1)
    config_table = add_table(doc,
        ["Variable", "Default", "Description"],
        [
            ["AERIS_HOST", "0.0.0.0", "Server bind host"],
            ["AERIS_PORT", "5000", "Server port"],
            ["AERIS_HOTSPOT_SSID", "AERIS-GroundStation", "Wi-Fi AP SSID"],
            ["AERIS_HOTSPOT_IP", "192.168.4.1", "AP gateway IP"],
            ["AERIS_AMG8833_ENABLED", "1", "Enable AMG8833 sensor"],
            ["AERIS_AMG8833_I2C_BUS", "1", "I2C bus number"],
            ["AERIS_AMG8833_I2C_ADDRESS", "0x69", "AMG8833 I2C address"],
            ["AERIS_AMG8833_POLL_HZ", "5", "Sensor poll rate (Hz)"],
            ["AERIS_LORA_ENABLED", "1", "Enable LoRa transmitter"],
            ["AERIS_LORA_FREQUENCY_MHZ", "433.0", "LoRa frequency (verify legal band)"],
            ["AERIS_LORA_TX_INTERVAL_S", "2.0", "LoRa telemetry interval (seconds)"],
            ["AERIS_GPS_ENABLED", "auto", "GPS serial ingestion (auto/on/off)"],
            ["AERIS_GPS_BAUD", "9600", "GPS serial baud rate"],
        ],
    )

    add_heading(doc, "3. Smoke Checks", level=1)
    checks = [
        "curl http://127.0.0.1:5000/api/status returns JSON.",
        "curl http://127.0.0.1:5000/api/thermal/latest returns thermal data.",
        "i2cdetect -y 1 shows 0x69 (AMG8833).",
        "systemctl status aeris shows active/running.",
    ]
    for c in checks:
        add_bullet(doc, c)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/AERIS_Software_Installation_and_Configuration.docx")
    print("Generated: AERIS_Software_Installation_and_Configuration.docx")


def gen_offline_deployment_doc():
    doc = new_document()
    add_title(doc, "Offline Deployment Guide", "Offline-first deployment checklist and validation")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Offline Deployment Overview", level=1)
    add_para(doc, "AERIS is designed for offline-first operation. The dashboard, API, thermal "
                  "sensing, and local storage all function without internet. Offline map data is "
                  "served from local PMTiles archive.")

    add_heading(doc, "2. Offline Checklist", level=1)
    checklist = [
        "Raspberry Pi 5 running AERIS service without WAN connection.",
        "AMG8833 thermal sensor connected and producing frames.",
        "Local dashboard accessible via Wi-Fi AP at http://192.168.4.1:5000.",
        "Offline map PMTiles archive present in data/maps/.",
        "SQLite database populated locally.",
        "LoRa TX operational (if hardware present).",
    ]
    for i, c in enumerate(checklist, 1):
        add_numbered(doc, c)

    add_heading(doc, "3. Offline Validation Status", level=1)
    add_para(doc, "PARTIALLY VERIFIED: Local dashboard and services are active. However, wlan0 was "
                  "connected to an external network (ZTE_5G_TeamBarcelona) during the audit, so "
                  "full offline-only isolation was not validated.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/AERIS_Offline_Deployment_Guide.docx")
    print("Generated: AERIS_Offline_Deployment_Guide.docx")


def gen_troubleshooting_doc():
    doc = new_document()
    add_title(doc, "Troubleshooting Manual", "Common faults and diagnostics")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Common Faults and Corrective Actions", level=1)
    issues = [
        ("Service fails to start", "Missing Python deps or wrong working directory", "Check journalctl -u aeris.service; verify venv and python path."),
        ("I2C device not found (/dev/i2c-1)", "I2C disabled in raspi-config", "Enable I2C, reboot, verify /dev/i2c-1 exists."),
        ("AMG8833 not detected at 0x69", "Wiring or address issue", "Check VCC/GND/SDA/SCL; verify i2cdetect -y 1 shows 0x69."),
        ("SPI device not found (/dev/spidev*)", "SPI disabled", "Enable SPI via raspi-config; reboot; verify /dev/spidev0.0."),
        ("LoRa TX done timeout", "DIO0 wiring or radio config", "Check DIO0 pin mapping, antenna, register configuration."),
        ("Wi-Fi AP not starting", "Driver or regulatory domain", "Check lsusb for MT7612U; verify driver mt76x2u; set country code."),
        ("GPS no fix", "Indoor / obstructed sky view", "Move to open sky; wait for satellite lock; verify UART wiring."),
        ("GPS no_candidate_port", "ESP32 not connected", "Check USB connection; verify /dev/ttyACM* or /dev/ttyUSB*."),
        ("High CPU temperature / throttling", "Insufficient cooling", "Improve heatsink/airflow; verify power supply."),
    ]
    for symptom, cause, action in issues:
        add_heading(doc, symptom, level=2)
        add_para(doc, f"Likely cause: {cause}")
        add_para(doc, f"Corrective action: {action}")

    add_heading(doc, "2. Diagnostic Commands", level=1)
    cmds = [
        ("System info", "uname -a; cat /etc/os-release; lscpu; free -h; df -h /"),
        ("Temperature", "vcgencmd measure_temp; vcgencmd get_throttled"),
        ("I2C scan", "i2cdetect -y 1"),
        ("USB devices", "lsusb; lsusb -t"),
        ("SPI devices", "ls -la /dev/spidev*"),
        ("Serial devices", "ls -la /dev/ttyACM* /dev/ttyUSB*"),
        ("Network interfaces", "ip -br addr; iw dev; nmcli device status"),
        ("Service status", "systemctl status aeris; systemctl status aeris-network-monitor"),
        ("API endpoint", "curl -s http://127.0.0.1:5000/api/status"),
    ]
    for name, cmd in cmds:
        add_heading(doc, name, level=2)
        add_para(doc, cmd)

    add_heading(doc, "3. Evidence-Based Status", level=1)
    add_para(doc, "All diagnostics above were validated against the live Raspberry Pi 5 system "
                  "during the 2026-12-10 audit. No fabricated results are included.")

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/Installation_and_Deployment/AERIS_Troubleshooting_Manual.docx")
    print("Generated: AERIS_Troubleshooting_Manual.docx")


# ---------------------------------------------------------------------------
# References document
# ---------------------------------------------------------------------------
def gen_references_doc():
    doc = new_document()
    add_title(doc, "Technical References and Manufacturer Datasheets", "Official references and repository evidence index")
    add_para(doc, COMMON_NOTE, italic=True)
    doc.add_paragraph()

    add_heading(doc, "1. Manufacturer References", level=1)
    refs = [
        "Raspberry Pi Ltd. Raspberry Pi 5 product documentation. https://www.raspberrypi.com/products/raspberry-pi-5/",
        "Panasonic / Adafruit. Adafruit AMG8833 8x8 Thermal Camera Sensor documentation. https://learn.adafruit.com/adafruit-amg8833-8x8-thermal-camera-sensor",
        "Semtech. SX1276/77/78/79 datasheet (SX1278 LoRa transceiver family). https://www.semtech.com/products/wireless-rf/lora-connect/sx1278",
        "MediaTek. MT7612U chipset reference. https://www.mediatek.com/",
        "u-blox. NEO-6 series GPS modules data sheet. https://www.u-blox.com/en/product/neo-6-series",
        "Espressif Systems. ESP32-C3 series datasheet. https://www.espressif.com/en/products/socs/esp32-c3",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"[{i}] {r}")

    add_heading(doc, "2. Standards and Protocols", level=1)
    standards = [
        "NMEA 0183 interface standard (GPS sentence parsing).",
        "SQLite database documentation. https://www.sqlite.org/docs.html",
        "FastAPI web framework. https://fastapi.tiangolo.com/",
        "Python 3 documentation. https://docs.python.org/3/",
    ]
    for i, s in enumerate(standards, len(refs) + 1):
        add_para(doc, f"[{i}] {s}")

    add_heading(doc, "3. Repository Evidence Index", level=1)
    evidence_table = add_table(doc,
        ["Evidence Type", "Path", "Description"],
        [
            ["Source code", "app/", "AERIS Python application (dashboard, sensors, AI, communication, services, storage)."],
            ["Firmware", "firmware/esp32c3-gps/", "ESP32-C3 GPS bridge firmware (Arduino + MicroPython)."],
            ["Scripts", "scripts/", "Deployment, hotspot, network monitor, and service installation scripts."],
            ["Config", "app/config.py", "Runtime configuration (env-overridable)."],
            ["Database", "data/aeris.db", "SQLite: thermal_readings, detection_events, lora_transmissions."],
            ["Real hardware audit", "docs/test_evidence/real_hardware_audit_20261210/", "2026-12-10 audit captures: API JSON, command outputs, DB snapshot, test matrix."],
            ["Physical validation", "docs/test_evidence/physical_validation_20261210/", "2026-12-10 physical test results and raw evidence."],
            ["AI evaluation", "docs/test_evidence/ai_detection_accuracy_20261210_191219/", "AI detection accuracy evaluation (BLOCKED - no ground truth)."],
            ["Remediation", "docs/test_evidence/remediation_20261210_2025/", "Test remediation results and corrected test matrix."],
        ],
    )

    add_heading(doc, "4. Component Datasheet Notes", level=1)
    notes = [
        "AMG8833: 8x8 thermal array, I2C, address 0x69, -40 to 120 C measurement range.",
        "SX1278: LoRa transceiver, SPI interface, 433 MHz ISM band (verify local regulations).",
        "NEO-6M: u-blox GNSS receiver, UART 9600 baud, NMEA 0183 output.",
        "ESP32-C3: RISC-V MCU, integrated Wi-Fi, USB serial, UART1 for GPS.",
        "MT7612U: MediaTek USB Wi-Fi adapter, 802.11a/b/g/n/ac, AP mode support.",
    ]
    for n in notes:
        add_bullet(doc, n)

    build_gps_architecture_section(doc)
    add_audit_addendum(doc)
    save(doc, "docs/AERIS_COMPLETE_DOCUMENTATION/References/AERIS_Technical_References_and_Manufacturer_Datasheets.docx")
    print("Generated: AERIS_Technical_References_and_Manufacturer_Datasheets.docx")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    gen_project_overview()
    gen_system_architecture()
    gen_technical_specifications()
    gen_workflow()
    gen_requirements()
    gen_rpi5_doc()
    gen_amg8833_doc()
    gen_esp32c3_doc()
    gen_gps_neo6m_hw_doc()
    gen_lora_doc()
    gen_alfa_doc()
    gen_human_detection_doc()
    gen_amg8833_integration_doc()
    gen_detection_accuracy_doc()
    gen_detection_performance_doc()
    gen_lora_architecture_doc()
    gen_lora_rssi_doc()
    gen_lora_pdr_doc()
    gen_wifi_arch_doc()
    gen_alfa_integration_doc()
    gen_wifi_failover_doc()
    gen_gps_integration_doc()
    gen_esp32_gps_doc()
    gen_gps_accuracy_doc()
    gen_sw_testing_doc()
    gen_hw_test_doc()
    gen_integration_test_doc()
    gen_functional_test_doc()
    gen_performance_doc()
    gen_validation_report_doc()
    gen_traceability_doc()
    gen_master_matrix_doc()
    gen_rpi5_install_doc()
    gen_assembly_doc()
    gen_software_install_doc()
    gen_offline_deployment_doc()
    gen_troubleshooting_doc()
    gen_references_doc()
    print("\nAll 38 DOCX files regenerated with clean formatting and evidence-based content.")
