# Remaining Blockers (Remediation Run 2026-12-10)

## BLOCKED
1. **AI/human-detection labeled accuracy evaluation**
   - Missing: independently labeled ground-truth dataset (human-present/empty-scene) with trial-level records.
   - Current labeled samples: 0. No defensible TP/TN/FP/FN/accuracy/precision/recall/F1/confusion matrix.
   - Required: controlled privacy-safe trials, independent labels, raw CSV/JSON using `ai_detection_trial_template.csv`.

2. **GPS outdoor fix / TTFF / accuracy / positioning validation**
   - Current: ESP32 serial connected, NMEA sentences flowing (checksum failures 0) but `WAITING FOR GPS FIX` (indoor/no fix).
   - Required: outdoor open-sky test, record fix timestamps, TTFF, lat/lng/HDOP/sats/alt over time.

3. **LoRa on-air RX/RSSI/SNR/packet delivery/latency/range**
   - Current: TX-side service evidence only (chip 0x12, 433.0 MHz, packets_sent_ok observed). No second receiver.
   - Required: second LoRa endpoint/receiver, authorized frequency setup, controlled packet TX/RX log.

4. **Wi-Fi controlled failover and client throughput/latency**
   - Current: AP active on MT7612U wlan1 (5GHz ch36). No client connected during audit; failover not drilled.
   - Required: client device, controlled connect/disconnect/reconnect, throughput/latency measurement, controlled primary AP failure/recovery drill.

5. **Controlled offline-only validation**
   - Current: wlan0 connected to external internet SSID `ZTE_5G_TeamBarcelona` during audit; disconnecting would disrupt connectivity.
   - Required: explicit authorization/window to isolate network, then validate local dashboard/sensor/GPS/LoRa flows without internet.

## NOT TESTED / PARTIAL
- AMG8833 physical disconnect/reconnect recovery (would disrupt running service).
- Exact Alfa retail model/branding confirmation (USB descriptor shows MediaTek MT7612U 0e8d:7612 only; physical label inspection needed).

## RISKS / OBSERVED
- Raspberry Pi thermal throttling: temp 86.2'C, `throttled=0xe0006` (currently throttled/arm freq capped; under-voltage/freq-cap/throttle occurred since boot). Needs cooling/power check.
- High load from desktop/OpenCode/Chromium during audit may contribute to temperature.
