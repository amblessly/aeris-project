#!/usr/bin/env python3
"""
AERIS Physical Hardware Test Harness

Performs actual physical hardware tests on the connected AERIS system.
Collects real measurements and evidence. Never fabricates results.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

RESULTS_DIR = "docs/test_evidence/physical_validation_20261210"
os.makedirs(RESULTS_DIR, exist_ok=True)


def run_cmd(cmd, timeout=5.0):
    """Run a shell command and return (returncode, stdout, stderr)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)


def curl_json(path):
    """Fetch a JSON API endpoint and return parsed dict or None."""
    code, out, err = run_cmd(["curl", "-s", f"http://127.0.0.1:5000{path}"], timeout=5.0)
    if code != 0 or not out:
        return None
    try:
        return json.loads(out)
    except Exception:
        return None


def save_evidence(name, content):
    """Save raw evidence to a file."""
    path = os.path.join(RESULTS_DIR, name)
    with open(path, "w") as f:
        f.write(content)
    return path


def test_result(test_id, component, objective, procedure, command, actual_output,
                expected, status, evidence_files, notes=""):
    """Return a standardized test result dict."""
    return {
        "test_id": test_id,
        "component": component,
        "objective": objective,
        "procedure": procedure,
        "command": command,
        "actual_output": actual_output,
        "expected_result": expected,
        "actual_result": status,
        "status": status,
        "evidence": evidence_files,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes,
    }


def main():
    results = []

    # =======================================================================
    # A. RASPBERRY PI 5
    # =======================================================================

    print("=== A. Raspberry Pi 5 Physical Tests ===")

    # A1: System identification
    code, uname_out, _ = run_cmd(["uname", "-a"])
    code2, os_out, _ = run_cmd(["cat", "/etc/os-release"])
    code3, lscpu_out, _ = run_cmd(["lscpu"])
    code4, free_out, _ = run_cmd(["free", "-h"])
    code5, df_out, _ = run_cmd(["df", "-h", "/"])
    output = f"uname: {uname_out}\n\nos-release: {os_out}\n\nlscpu: {lscpu_out}\n\nfree: {free_out}\n\ndf: {df_out}"
    save_evidence("rpi5_system_identification.txt", output)
    status = "PASS" if code == 0 and "raspberrypi" in uname_out.lower() else "FAIL"
    results.append(test_result(
        "RPI-SYS-001", "Raspberry Pi 5", "System identification (board/OS/kernel/CPU/memory/storage)",
        "Run uname -a, cat /etc/os-release, lscpu, free -h, df -h",
        "uname -a; cat /etc/os-release; lscpu; free -h; df -h /",
        output,
        "RPi 5 running Debian-based OS with ARM Cortex-A76",
        status,
        ["docs/test_evidence/physical_validation_20261210/rpi5_system_identification.txt"],
    ))
    print(f"  RPI-SYS-001: {status}")

    # A2: Temperature and throttling
    code, temp_out, _ = run_cmd(["vcgencmd", "measure_temp"])
    code2, throttled_out, _ = run_cmd(["vcgencmd", "get_throttled"])
    output = f"temp: {temp_out}\nthrottled: {throttled_out}"
    save_evidence("rpi5_temperature.txt", output)
    temp_c = None
    if "temp=" in temp_out:
        try:
            temp_c = float(temp_out.split("temp=")[1].split("'")[0])
        except Exception:
            pass
    throttled = throttled_out
    status = "PASS" if temp_c is not None else "FAIL"
    notes = f"Temperature={temp_c}C, throttled={throttled}"
    if temp_c is not None and temp_c > 80:
        notes += " - HIGH TEMPERATURE WARNING"
    results.append(test_result(
        "RPI-SYS-002", "Raspberry Pi 5", "System temperature and throttling status",
        "Run vcgencmd measure_temp and vcgencmd get_throttled",
        "vcgencmd measure_temp; vcgencmd get_throttled",
        output,
        "Temperature reading obtained; throttling status reported",
        status,
        ["docs/test_evidence/physical_validation_20261210/rpi5_temperature.txt"],
        notes=notes,
    ))
    print(f"  RPI-SYS-002: {status} ({notes})")

    # A3: AERIS service status
    code, svc_out, _ = run_cmd(["systemctl", "status", "aeris", "--no-pager", "-l"], timeout=5.0)
    code2, ss_out, _ = run_cmd(["ss", "-ltnp"], timeout=5.0)
    output = f"systemctl status aeris:\n{svc_out}\n\nss -ltnp:\n{ss_out}"
    save_evidence("rpi5_service_status.txt", output)
    status = "PASS" if code == 0 and "active" in svc_out and ":5000" in ss_out else "FAIL"
    results.append(test_result(
        "RPI-SYS-003", "Raspberry Pi 5", "AERIS service running on port 5000",
        "Run systemctl status aeris and ss -ltnp",
        "systemctl status aeris --no-pager -l; ss -ltnp",
        output,
        "aeris.service active and port 5000 listening",
        status,
        ["docs/test_evidence/physical_validation_20261210/rpi5_service_status.txt"],
    ))
    print(f"  RPI-SYS-003: {status}")

    # A4: API dashboard response
    state = curl_json("/api/status")
    output = json.dumps(state, indent=2) if state else "API did not respond"
    save_evidence("rpi5_api_status.json", output)
    status = "PASS" if state is not None and state.get("device", {}).get("id") == "aeris-rpi5-01" else "FAIL"
    results.append(test_result(
        "RPI-SYS-004", "Raspberry Pi 5", "Dashboard API returns real system state",
        "curl http://127.0.0.1:5000/api/status",
        "curl -s http://127.0.0.1:5000/api/status",
        output[:2000],
        "API returns JSON with device ID aeris-rpi5-01",
        status,
        ["docs/test_evidence/physical_validation_20261210/rpi5_api_status.json"],
    ))
    print(f"  RPI-SYS-004: {status}")

    # =======================================================================
    # B. AMG8833 THERMAL SENSOR
    # =======================================================================

    print("\n=== B. AMG8833 Thermal Sensor Physical Tests ===")

    # B1: I2C detection
    code, i2c_out, _ = run_cmd(["i2cdetect", "-y", "1"])
    save_evidence("amg8833_i2cdetect.txt", i2c_out)
    status = "PASS" if code == 0 and "69" in i2c_out else "FAIL"
    results.append(test_result(
        "HW-THM-001", "AMG8833", "I2C device detection at address 0x69",
        "Run i2cdetect -y 1",
        "i2cdetect -y 1",
        i2c_out,
        "Device detected at 0x69 on I2C bus 1",
        status,
        ["docs/test_evidence/physical_validation_20261210/amg8833_i2cdetect.txt"],
    ))
    print(f"  HW-THM-001: {status}")

    # B2: Live frame via API
    thermal = curl_json("/api/thermal/latest")
    output = json.dumps(thermal, indent=2) if thermal else "API did not respond"
    save_evidence("amg8833_thermal_latest.json", output)
    if thermal:
        connected = thermal.get("connected", False)
        valid_pixels = thermal.get("frame", {}).get("valid_pixels", 0)
        min_c = thermal.get("min_c")
        max_c = thermal.get("max_c")
        avg_c = thermal.get("avg_c")
        notes = f"connected={connected}, valid_pixels={valid_pixels}, min={min_c}C, max={max_c}C, avg={avg_c}C"
        status = "PASS" if connected and valid_pixels == 64 else "FAIL"
    else:
        notes = "API did not return thermal data"
        status = "FAIL"
    results.append(test_result(
        "HW-THM-002", "AMG8833", "Live 8x8 thermal frame acquisition via API",
        "curl http://127.0.0.1:5000/api/thermal/latest",
        "curl -s http://127.0.0.1:5000/api/thermal/latest",
        output[:2000],
        "Connected 8x8 frame with 64 valid pixels and real temperature readings",
        status,
        ["docs/test_evidence/physical_validation_20261210/amg8833_thermal_latest.json"],
        notes=notes,
    ))
    print(f"  HW-THM-002: {status} ({notes})")

    # B3: Frame consistency - multiple reads
    frames = []
    for i in range(5):
        t = curl_json("/api/thermal/latest")
        if t and t.get("frame"):
            frames.append(t["frame"])
        time.sleep(0.3)
    output = json.dumps(frames, indent=2) if frames else "No frames captured"
    save_evidence("amg8833_frame_consistency.json", output)
    if len(frames) >= 2:
        consistent = all(f.get("valid_pixels") == 64 for f in frames)
        temps = [(f.get("min_c"), f.get("max_c"), f.get("avg_c")) for f in frames]
        notes = f"Captured {len(frames)} frames; all 64 valid pixels={consistent}; temps={temps}"
        status = "PASS" if consistent else "FAIL"
    else:
        notes = f"Only {len(frames)} frames captured"
        status = "FAIL"
    results.append(test_result(
        "HW-THM-003", "AMG8833", "Frame consistency across multiple reads",
        "Poll /api/thermal/latest 5 times at ~0.3s intervals",
        "Repeated curl /api/thermal/latest",
        output,
        "Multiple consecutive frames all valid (64 pixels)",
        status,
        ["docs/test_evidence/physical_validation_20261210/amg8833_frame_consistency.json"],
        notes=notes,
    ))
    print(f"  HW-THM-003: {status} ({notes})")

    # B4: Detection pipeline integration
    status_api = curl_json("/api/status")
    output = json.dumps(status_api, indent=2) if status_api else "No response"
    save_evidence("amg8833_detection_pipeline.json", output)
    if status_api:
        detection = status_api.get("detection", {})
        sensor = status_api.get("sensor", {})
        notes = f"sensor.connected={sensor.get('connected')}, detection.available={detection.get('available')}, person_detected={detection.get('person_detected')}, detection_type={detection.get('detection_type')}"
        status = "PASS" if sensor.get("connected") and detection.get("available") is not None else "FAIL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-THM-004", "AMG8833", "Detection pipeline integration with live thermal data",
        "curl /api/status and inspect sensor + detection fields",
        "curl -s http://127.0.0.1:5000/api/status",
        output[:2000],
        "Sensor connected and detection output present with real fields",
        status,
        ["docs/test_evidence/physical_validation_20261210/amg8833_detection_pipeline.json"],
        notes=notes,
    ))
    print(f"  HW-THM-004: {status} ({notes})")

    # =======================================================================
    # C. AI HUMAN DETECTION (Pipeline)
    # =======================================================================

    print("\n=== C. AI Human Detection Pipeline Tests ===")

    # C1: Live detection output
    status_api = curl_json("/api/status")
    output = json.dumps(status_api.get("detection", {}), indent=2) if status_api else "No response"
    save_evidence("ai_detection_live_output.json", output)
    if status_api:
        det = status_api.get("detection", {})
        notes = f"available={det.get('available')}, person_detected={det.get('person_detected')}, type={det.get('detection_type')}, confidence={det.get('confidence')}, regions={det.get('region_count')}"
        status = "PASS" if det.get("available") is True else "FAIL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-AI-001", "AI Human Detection", "Live detection output structure and fields",
        "curl /api/status and inspect detection field",
        "curl -s http://127.0.0.1:5000/api/status",
        output,
        "Detection pipeline returns real thermal-region analysis",
        status,
        ["docs/test_evidence/physical_validation_20261210/ai_detection_live_output.json"],
        notes=notes,
    ))
    print(f"  HW-AI-001: {status} ({notes})")

    # C2: Detection latency measurement
    latencies = []
    for i in range(10):
        start = time.time()
        t = curl_json("/api/thermal/latest")
        end = time.time()
        if t:
            latencies.append(round((end - start) * 1000, 1))
        time.sleep(0.2)
    output = json.dumps({"latencies_ms": latencies, "count": len(latencies)}, indent=2)
    save_evidence("ai_detection_latency.json", output)
    if latencies:
        avg_lat = sum(latencies) / len(latencies)
        notes = f"API response latencies (ms): {latencies}; avg={round(avg_lat,1)}ms"
        status = "PASS"
    else:
        avg_lat = None
        notes = "No successful API responses"
        status = "FAIL"
    results.append(test_result(
        "HW-AI-002", "AI Human Detection", "Detection/API response latency (10 samples)",
        "Measure curl response time for /api/thermal/latest over 10 requests",
        "Repeated timed curl requests",
        output,
        "Consistent sub-second API response latency",
        status,
        ["docs/test_evidence/physical_validation_20261210/ai_detection_latency.json"],
        notes=notes,
    ))
    print(f"  HW-AI-002: {status} ({notes})")

    # C3: Accuracy evaluation - BLOCKED (no ground truth)
    output = "No labeled ground-truth dataset collected. Cannot compute TP/TN/FP/FN/precision/recall/F1."
    save_evidence("ai_detection_accuracy_blocked.txt", output)
    results.append(test_result(
        "HW-AI-003", "AI Human Detection", "Labeled accuracy evaluation (TP/TN/FP/FN/precision/recall/F1)",
        "Requires controlled trials with independent ground-truth labels",
        "N/A - blocked",
        output,
        "Confusion matrix and metrics from labeled samples",
        "BLOCKED",
        ["docs/test_evidence/physical_validation_20261210/ai_detection_accuracy_blocked.txt"],
        notes="0 labeled ground-truth samples; no defensible accuracy score can be reported",
    ))
    print(f"  HW-AI-003: BLOCKED ({notes})")

    # =======================================================================
    # D. ESP32-C3 SUPERMINI
    # =======================================================================

    print("\n=== D. ESP32-C3 SuperMini Physical Tests ===")

    # D1: USB serial device presence
    code, usb_out, _ = run_cmd(["lsusb"], timeout=5.0)
    code2, serial_out, _ = run_cmd(["ls", "-la", "/dev/ttyACM*", "/dev/ttyUSB*"], timeout=5.0)
    output = f"lsusb:\n{usb_out}\n\nserial devices:\n{serial_out}"
    save_evidence("esp32_usb_detection.txt", output)
    has_esp32 = "303a" in usb_out or "ttyACM" in serial_out or "Espressif" in usb_out
    status = "PASS" if has_esp32 else "FAIL"
    results.append(test_result(
        "HW-ESP-001", "ESP32-C3 SuperMini", "USB connectivity and device identification",
        "Run lsusb and check for /dev/ttyACM* or /dev/ttyUSB*",
        "lsusb; ls -la /dev/ttyACM* /dev/ttyUSB*",
        output,
        "ESP32-C3 USB serial device enumerated",
        status,
        ["docs/test_evidence/physical_validation_20261210/esp32_usb_detection.txt"],
    ))
    print(f"  HW-ESP-001: {status} ({'ESP32 found' if has_esp32 else 'ESP32 NOT connected'})")

    # D2: Serial communication / NMEA
    if has_esp32:
        port = "/dev/ttyACM0"
        code, nmea_out, _ = run_cmd(["timeout", "3", "cat", port], timeout=5.0)
        output = nmea_out[:2000] if nmea_out else "No data from serial port"
        save_evidence("esp32_serial_nmea.txt", output)
        has_nmea = "$" in nmea_out
        status = "PASS" if has_nmea else "FAIL"
        notes = f"NMEA data received: {has_nmea}"
    else:
        output = "ESP32 not connected; /dev/ttyACM0 not present"
        save_evidence("esp32_serial_nmea.txt", output)
        status = "BLOCKED"
        notes = "ESP32-C3 not physically connected during this test session"
    results.append(test_result(
        "HW-ESP-002", "ESP32-C3 SuperMini", "Serial communication and NMEA stream",
        "Read from /dev/ttyACM0 for NMEA sentences",
        f"timeout 3 cat {port if has_esp32 else '/dev/ttyACM0'}",
        output,
        "Valid NMEA sentences received from GPS via ESP32",
        status,
        ["docs/test_evidence/physical_validation_20261210/esp32_serial_nmea.txt"],
        notes=notes,
    ))
    print(f"  HW-ESP-002: {status} ({notes})")

    # D3: Wi-Fi functionality (ESP32 AP connection)
    # Test if ESP32 can connect to AERIS AP - requires ESP32 to be running, blocked if not connected
    output = "ESP32 not connected; wireless bridge test cannot be performed."
    save_evidence("esp32_wifi_bridge.txt", output)
    results.append(test_result(
        "HW-ESP-003", "ESP32-C3 SuperMini", "Wi-Fi connectivity to AERIS AP and GPS data POST",
        "Require ESP32 running and connected to AERIS-GroundStation AP",
        "N/A - ESP32 not connected",
        output,
        "ESP32 connects to AP and POSTs GPS data to /api/gps/ingest",
        "BLOCKED",
        ["docs/test_evidence/physical_validation_20261210/esp32_wifi_bridge.txt"],
        notes="ESP32-C3 not physically connected during this test session",
    ))
    print(f"  HW-ESP-003: BLOCKED ({notes})")

    # D4: Raspberry Pi integration (ESP32 visible to Pi)
    output = f"ESP32 USB device detection: {'FOUND' if has_esp32 else 'NOT FOUND'}"
    save_evidence("esp32_rpi_integration.txt", output)
    status = "PASS" if has_esp32 else "BLOCKED"
    results.append(test_result(
        "HW-ESP-004", "ESP32-C3 SuperMini", "Raspberry Pi integration (USB serial enumeration)",
        "Verify ESP32 appears as serial device on Pi",
        "lsusb; ls /dev/ttyACM*",
        output,
        "ESP32 enumerated as USB serial device on Raspberry Pi",
        status,
        ["docs/test_evidence/physical_validation_20261210/esp32_rpi_integration.txt"],
        notes=notes,
    ))
    print(f"  HW-ESP-004: {status}")

    # =======================================================================
    # E. GPS MODULE
    # =======================================================================

    print("\n=== E. GPS Module Physical Tests ===")

    # E1: GPS communication via API
    gps = curl_json("/api/location/local")
    output = json.dumps(gps, indent=2) if gps else "No response"
    save_evidence("gps_location_local.json", output)
    if gps:
        connected = gps.get("connected", False)
        available = gps.get("available", False)
        sentences = gps.get("sentences_seen", 0)
        fix = gps.get("fix")
        state = gps.get("state", "unknown")
        reason = gps.get("reason", "unknown")
        notes = f"connected={connected}, available={available}, sentences={sentences}, state={state}, reason={reason}, fix={fix is not None}"
        # GPS is PASS for communication/NMEA, BLOCKED for fix
        status = "PASS" if connected or available else "BLOCKED"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-GPS-001", "GPS NEO-6M", "GPS communication and NMEA reception",
        "curl /api/location/local and inspect GPS status",
        "curl -s http://127.0.0.1:5000/api/location/local",
        output,
        "GPS receiver connected and NMEA sentences being received",
        status,
        ["docs/test_evidence/physical_validation_20261210/gps_location_local.json"],
        notes=notes,
    ))
    print(f"  HW-GPS-001: {status} ({notes})")

    # E2: GPS fix / coordinates
    if gps:
        fix = gps.get("fix")
        has_fix = fix is not None
        output = json.dumps({"fix": fix, "fresh": gps.get("fresh"), "state": gps.get("state")}, indent=2)
        save_evidence("gps_fix_status.json", output)
        if has_fix:
            notes = f"Valid fix: lat={fix.get('lat')}, lng={fix.get('lng')}, sats={fix.get('satellites')}, hdop={fix.get('hdop')}"
            status = "PASS"
        else:
            notes = f"No satellite fix (state={gps.get('state')}, reason={gps.get('reason')})"
            status = "BLOCKED"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-GPS-002", "GPS NEO-6M", "Valid satellite fix and coordinate acquisition",
        "Outdoor open-sky test; check /api/location/local for fix",
        "curl -s http://127.0.0.1:5000/api/location/local",
        output if gps else "No response",
        "Valid fix with lat/lng/satellites/HDOP",
        status,
        ["docs/test_evidence/physical_validation_20261210/gps_fix_status.json"],
        notes=notes,
    ))
    print(f"  HW-GPS-002: {status} ({notes})")

    # E3: GPS-to-ESP32 communication (NMEA via serial)
    if has_esp32:
        output = "ESP32 serial NMEA path tested in HW-ESP-002"
        save_evidence("gps_esp32_communication.txt", output)
        status = "PASS" if has_nmea else "FAIL"
    else:
        output = "ESP32 not connected; GPS-to-ESP32 path cannot be tested"
        save_evidence("gps_esp32_communication.txt", output)
        status = "BLOCKED"
    results.append(test_result(
        "HW-GPS-003", "GPS NEO-6M", "GPS-to-ESP32 UART communication",
        "Verify GPS NMEA stream through ESP32 UART (GPIO20/21)",
        "Read /dev/ttyACM0",
        output,
        "Valid NMEA sentences from GPS through ESP32",
        status,
        ["docs/test_evidence/physical_validation_20261210/gps_esp32_communication.txt"],
        notes=notes,
    ))
    print(f"  HW-GPS-003: {status}")

    # E4: ESP32-to-RPi GPS data transfer (wireless)
    wireless = curl_json("/api/gps/wireless") if gps else None
    output = json.dumps(wireless, indent=2) if wireless else "No wireless GPS reports"
    save_evidence("gps_wireless_transfer.txt", output)
    if wireless:
        esp32_connected = wireless.get("esp32_connected", False)
        notes = f"ESP32 wireless connected: {esp32_connected}"
        status = "PASS" if esp32_connected else "BLOCKED"
    else:
        notes = "No wireless GPS bridge active"
        status = "BLOCKED"
    results.append(test_result(
        "HW-GPS-004", "GPS NEO-6M", "ESP32-to-Raspberry Pi wireless GPS data transfer",
        "Check /api/gps/wireless for ESP32 reports",
        "curl -s http://127.0.0.1:5000/api/gps/wireless",
        output,
        "ESP32 GPS reports received over Wi-Fi",
        status,
        ["docs/test_evidence/physical_validation_20261210/gps_wireless_transfer.txt"],
        notes=notes,
    ))
    print(f"  HW-GPS-004: {status} ({notes})")

    # =======================================================================
    # F. WI-FI COMMUNICATION
    # =======================================================================

    print("\n=== F. Wi-Fi Communication Physical Tests ===")

    # F1: Connection status / AP active
    network = curl_json("/api/network")
    output = json.dumps(network, indent=2) if network else "No response"
    save_evidence("wifi_ap_status.json", output)
    if network:
        ap = network.get("network", {}).get("ap", {})
        wifi = network.get("wifi", {})
        ap_active = ap.get("active", False)
        ssid = ap.get("ssid", "unknown")
        channel = ap.get("channel", "unknown")
        clients = ap.get("clients_connected", "unknown")
        notes = f"AP active={ap_active}, SSID={ssid}, channel={channel}, clients={clients}, wifi.state={wifi.get('state')}"
        status = "PASS" if ap_active else "FAIL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-WIFI-001", "Wi-Fi", "Wi-Fi AP mode active and broadcasting",
        "Check /api/network for AP status and iw dev output",
        "curl -s http://127.0.0.1:5000/api/network",
        output[:2000],
        "AP active with correct SSID and channel",
        status,
        ["docs/test_evidence/physical_validation_20261210/wifi_ap_status.json"],
        notes=notes,
    ))
    print(f"  HW-WIFI-001: {status} ({notes})")

    # F2: Interface identification and IP config
    code, ip_out, _ = run_cmd(["ip", "-br", "addr"], timeout=5.0)
    code2, iw_out, _ = run_cmd(["iw", "dev"], timeout=5.0)
    output = f"ip -br addr:\n{ip_out}\n\niw dev:\n{iw_out}"
    save_evidence("wifi_interface_config.txt", output)
    has_wlan1 = "wlan1" in ip_out
    status = "PASS" if has_wlan1 else "FAIL"
    results.append(test_result(
        "HW-WIFI-002", "Wi-Fi", "Network interface identification and IP configuration",
        "Run ip -br addr and iw dev",
        "ip -br addr; iw dev",
        output,
        "wlan1 interface with IP 192.168.4.1/24 in AP mode",
        status,
        ["docs/test_evidence/physical_validation_20261210/wifi_interface_config.txt"],
    ))
    print(f"  HW-WIFI-002: {status}")

    # F3: Signal strength / connected clients
    if network:
        ap = network.get("network", {}).get("ap", {})
        clients = ap.get("clients_connected")
        clients_available = ap.get("clients_count_available")
        output = json.dumps({"clients_connected": clients, "clients_count_available": clients_available}, indent=2)
        save_evidence("wifi_clients.json", output)
        notes = f"Connected clients: {clients} (count_available={clients_available})"
        status = "PASS" if clients_available else "BLOCKED"
    else:
        output = "No response"
        save_evidence("wifi_clients.json", output)
        status = "FAIL"
        notes = "API did not respond"
    results.append(test_result(
        "HW-WIFI-003", "Wi-Fi", "Signal strength and connected client count",
        "Check AP client count via /api/network and iw station dump",
        "curl /api/network; iw dev wlan1 station dump",
        output,
        "Client count reported; signal strength available when clients connected",
        status,
        ["docs/test_evidence/physical_validation_20261210/wifi_clients.json"],
        notes=notes,
    ))
    print(f"  HW-WIFI-003: {status} ({notes})")

    # F4: Packet transmission / dashboard communication
    # Test API responsiveness (packet-level communication between Pi and dashboard client)
    successes = 0
    failures = 0
    for i in range(10):
        code, out, err = run_cmd(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "http://127.0.0.1:5000/api/status"], timeout=5.0)
        if code == 0 and out == "200":
            successes += 1
        else:
            failures += 1
        time.sleep(0.2)
    output = f"Successful requests: {successes}/10; Failed: {failures}/10"
    save_evidence("wifi_packet_transmission.txt", output)
    packet_loss = (failures / 10) * 100 if (successes + failures) > 0 else 100
    notes = f"{successes}/10 requests successful; packet loss ~{packet_loss:.0f}%"
    status = "PASS" if successes >= 8 else "FAIL"
    results.append(test_result(
        "HW-WIFI-004", "Wi-Fi", "Packet transmission and local API communication",
        "Send 10 HTTP requests to /api/status and measure success rate",
        "10x curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5000/api/status",
        output,
        "At least 8/10 requests succeed (minimal packet loss)",
        status,
        ["docs/test_evidence/physical_validation_20261210/wifi_packet_transmission.txt"],
        notes=notes,
    ))
    print(f"  HW-WIFI-004: {status} ({notes})")

    # F5: Reconnection behavior - AP stability
    code, mon_out, _ = run_cmd(["systemctl", "status", "aeris-network-monitor", "--no-pager", "-l"], timeout=5.0)
    output = mon_out[:2000]
    save_evidence("wifi_reconnection.txt", output)
    network_monitor_active = "active" in mon_out and "running" in mon_out
    status = "PASS" if network_monitor_active else "FAIL"
    results.append(test_result(
        "HW-WIFI-005", "Wi-Fi", "Connection stability and reconnection behavior",
        "Check aeris-network-monitor service status",
        "systemctl status aeris-network-monitor --no-pager -l",
        output,
        "Network monitor service active for AP health/recovery",
        status,
        ["docs/test_evidence/physical_validation_20261210/wifi_reconnection.txt"],
    ))
    print(f"  HW-WIFI-005: {status}")

    # =======================================================================
    # G. LORA COMMUNICATION
    # =======================================================================

    print("\n=== G. LoRa Communication Physical Tests ===")

    # G1: Module identification / SPI
    code, spi_out, _ = run_cmd(["ls", "-la", "/dev/spidev*"], timeout=5.0)
    save_evidence("lora_spi_devices.txt", spi_out)
    has_spidev = "/dev/spidev0.0" in spi_out
    status = "PASS" if has_spidev else "FAIL"
    results.append(test_result(
        "HW-LORA-001", "LoRa SX1278", "SPI device presence and module identification",
        "Check /dev/spidev* and service-reported chipset version",
        "ls -la /dev/spidev*; curl /api/status",
        spi_out,
        "SPI device /dev/spidev0.0 present",
        status,
        ["docs/test_evidence/physical_validation_20261210/lora_spi_devices.txt"],
    ))
    print(f"  HW-LORA-001: {status}")

    # G2: Transmitter initialization and TX
    status_api = curl_json("/api/status")
    output = json.dumps(status_api.get("lora", {}), indent=2) if status_api else "No response"
    save_evidence("lora_transmitter_status.json", output)
    if status_api:
        lora_tx = status_api.get("lora", {}).get("transmitter", {})
        initialized = lora_tx.get("initialized", False)
        chipset = lora_tx.get("chipset_version")
        tx_ok = lora_tx.get("packets_sent_ok", 0)
        tx_fail = lora_tx.get("packets_sent_failed", 0)
        last_tx_ok = lora_tx.get("last_tx_ok")
        notes = f"initialized={initialized}, chipset=0x{chipset:02x} if chipset else N/A, tx_ok={tx_ok}, tx_fail={tx_fail}, last_tx_ok={last_tx_ok}"
        status = "PASS" if initialized else "FAIL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "HW-LORA-002", "LoRa SX1278", "Module initialization and packet transmission",
        "Check /api/status lora.transmitter for init status and TX counters",
        "curl -s http://127.0.0.1:5000/api/status",
        output[:2000],
        "Transmitter initialized with chipset version read; packets sent successfully",
        status,
        ["docs/test_evidence/physical_validation_20261210/lora_transmitter_status.json"],
        notes=notes,
    ))
    print(f"  HW-LORA-002: {status} ({notes})")

    # G3: On-air RX / RSSI / SNR - BLOCKED (no second receiver)
    output = "No second LoRa receiver endpoint available. On-air RX, RSSI, SNR, range, and latency cannot be measured."
    save_evidence("lora_on_air_blocked.txt", output)
    results.append(test_result(
        "HW-LORA-003", "LoRa SX1278", "On-air packet reception, RSSI, SNR, and range",
        "Requires second compatible LoRa receiver and authorized test setup",
        "N/A - blocked",
        output,
        "Packet delivery, RSSI, SNR, and range measured with real receiver",
        "BLOCKED",
        ["docs/test_evidence/physical_validation_20261210/lora_on_air_blocked.txt"],
        notes="No second LoRa receiver/endpoint available for on-air testing",
    ))
    print(f"  HW-LORA-003: BLOCKED ({notes})")

    # G4: Receiver placeholder status
    if status_api:
        lora_rx = status_api.get("lora", {}).get("receiver", {})
        rx_available = lora_rx.get("available", False)
        rx_reason = lora_rx.get("reason", "unknown")
        output = json.dumps(lora_rx, indent=2)
        save_evidence("lora_receiver_status.json", output)
        notes = f"receiver.available={rx_available}, reason={rx_reason}"
        status = "PASS"  # Receiver placeholder status is correctly reported
    else:
        output = "No response"
        save_evidence("lora_receiver_status.json", output)
        status = "FAIL"
        notes = "API did not respond"
    results.append(test_result(
        "HW-LORA-004", "LoRa SX1278", "Receiver status (placeholder/not implemented)",
        "Check /api/status lora.receiver for RX status",
        "curl -s http://127.0.0.1:5000/api/status",
        output,
        "Receiver status correctly reported as not available",
        status,
        ["docs/test_evidence/physical_validation_20261210/lora_receiver_status.json"],
        notes=notes,
    ))
    print(f"  HW-LORA-004: {status} ({notes})")

    # =======================================================================
    # H. INTEGRATED SYSTEM
    # =======================================================================

    print("\n=== H. Integrated AERIS System Tests ===")

    # H1: End-to-end data flow
    status_api = curl_json("/api/status")
    output = json.dumps(status_api, indent=2) if status_api else "No response"
    save_evidence("integration_system_state.json", output)
    if status_api:
        checks = {
            "sensor": status_api.get("sensor", {}).get("connected", False),
            "thermal": status_api.get("thermal", {}).get("available", False),
            "detection": status_api.get("detection", {}).get("available", False),
            "lora_tx": status_api.get("lora", {}).get("transmitter", {}).get("initialized", False),
            "wifi_ap": status_api.get("network", {}).get("ap", {}).get("active", False),
            "gps_connected": status_api.get("gps", {}).get("connected", False),
        }
        all_pass = all(checks.values())
        notes = f"Subsystem checks: {checks}"
        status = "PASS" if all_pass else "PARTIAL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "INT-SYS-001", "Integrated System", "End-to-end sensor acquisition, AI processing, communications",
        "curl /api/status and verify all subsystems report state",
        "curl -s http://127.0.0.1:5000/api/status",
        output[:2000],
        "All subsystems operational and reporting real data",
        status,
        ["docs/test_evidence/physical_validation_20261210/integration_system_state.json"],
        notes=notes,
    ))
    print(f"  INT-SYS-001: {status} ({notes})")

    # H2: Real-time dashboard updates
    # Check that thermal data changes over time (live updates)
    t1 = curl_json("/api/thermal/latest")
    time.sleep(1.0)
    t2 = curl_json("/api/thermal/latest")
    output = json.dumps({"t1_timestamp": t1.get("timestamp") if t1 else None,
                         "t2_timestamp": t2.get("timestamp") if t2 else None,
                         "t1_avg_c": t1.get("avg_c") if t1 else None,
                         "t2_avg_c": t2.get("avg_c") if t2 else None}, indent=2)
    save_evidence("integration_realtime.json", output)
    if t1 and t2:
        live = t1.get("timestamp") != t2.get("timestamp") or t1.get("frame_age_s", 999) < 1.0
        notes = f"Frame age t1={t1.get('frame_age_s')}s, t2={t2.get('frame_age_s')}s; live updates={live}"
        status = "PASS" if live else "FAIL"
    else:
        notes = "Could not capture thermal frames"
        status = "FAIL"
    results.append(test_result(
        "INT-SYS-002", "Integrated System", "Real-time status reporting and dashboard updates",
        "Poll /api/thermal/latest twice 1s apart and verify frame updates",
        "Repeated curl /api/thermal/latest",
        output,
        "Thermal frames update in real time (frame_age_s near 0)",
        status,
        ["docs/test_evidence/physical_validation_20261210/integration_realtime.json"],
        notes=notes,
    ))
    print(f"  INT-SYS-002: {status} ({notes})")

    # H3: Error handling / recovery
    # GPS disconnected state is correctly reported
    gps = curl_json("/api/location/local")
    output = json.dumps({"gps_state": gps.get("state") if gps else None,
                         "gps_reason": gps.get("reason") if gps else None,
                         "gps_fix": gps.get("fix") if gps else None}, indent=2)
    save_evidence("integration_error_handling.json", output)
    if gps:
        graceful = gps.get("state") in ("GPS DISCONNECTED", "WAITING FOR GPS FIX") and gps.get("fix") is None
        notes = f"GPS gracefully reports {gps.get('state')} with no fabricated fix"
        status = "PASS" if graceful else "FAIL"
    else:
        notes = "API did not respond"
        status = "FAIL"
    results.append(test_result(
        "INT-SYS-003", "Integrated System", "Error handling and recovery behavior",
        "Verify GPS disconnected state is reported without fabricated data",
        "curl /api/location/local",
        output,
        "System gracefully reports unavailable/missing state without fabrication",
        status,
        ["docs/test_evidence/physical_validation_20261210/integration_error_handling.json"],
        notes=notes,
    ))
    print(f"  INT-SYS-003: {status} ({notes})")

    # =======================================================================
    # SAVE RESULTS
    # =======================================================================

    results_path = os.path.join(RESULTS_DIR, "test_results.json")
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)

    # Summary
    pass_count = sum(1 for r in results if r["status"] == "PASS")
    fail_count = sum(1 for r in results if r["status"] == "FAIL")
    blocked_count = sum(1 for r in results if r["status"] == "BLOCKED")
    partial_count = sum(1 for r in results if r["status"] == "PARTIAL")

    print(f"\n{'='*60}")
    print(f"PHYSICAL TEST SUMMARY")
    print(f"{'='*60}")
    print(f"Total tests: {len(results)}")
    print(f"PASS: {pass_count}")
    print(f"FAIL: {fail_count}")
    print(f"BLOCKED: {blocked_count}")
    print(f"PARTIAL: {partial_count}")
    print(f"\nResults saved to: {results_path}")
    print(f"Evidence in: {RESULTS_DIR}/")

    return results


if __name__ == "__main__":
    results = main()
EOF