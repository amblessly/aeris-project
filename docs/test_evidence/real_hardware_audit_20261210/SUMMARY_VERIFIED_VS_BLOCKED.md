# AERIS Audit Summary — Verified vs. Still Needs Physical Testing

## Genuinely Verified (real evidence)
- Raspberry Pi 5 platform/OS/kernel/CPU/RAM/storage/service running.
- AMG8833 present at 0x69 and producing real 8x8 thermal frames (64 valid pixels) logged to DB.
- Thermal/detection pipeline is heuristic thermal-region detection (not trained ML, not biometric ID).
- LoRa SX127x initialized by service (chip 0x12) and TX counter shows 382 successful sends / 0 failed.
- Wi-Fi adapter (MediaTek MT7612U 0e8d:7612, mt76x2u) present and hosting AERIS AP on 5GHz ch36.
- ESP32-C3 USB serial present and forwarding NMEA sentences (5045, 0 checksum failures).
- Dashboard/API endpoints return real local data.

## Partially Verified
- LoRa end-to-end over-air delivery (TX-side only; no receiver confirmation).
- GPS integration (serial/NMEA path works; no satellite fix).
- Offline operation (local services work, but wlan0 had active internet uplink during audit).
- Wi-Fi adapter model naming (chipset/VID/PID confirmed; "AWUS036ACM" branding not confirmed by USB descriptor).

## Blocked / Not Tested (needs physical action)
- **AI/human-detection accuracy metrics**: no labeled ground-truth dataset; TP/TN/FP/FN/accuracy/precision/recall/F1/confusion matrix NOT COMPUTED (no fabrication).
- **GPS fix/TTFF/accuracy**: no outdoor satellite fix.
- **LoRa RSSI/SNR/range/PDR/latency**: no second LoRa endpoint/receiver.
- **Wi-Fi client throughput & failover drill**: not performed.
- **AMG8833 unplug/recovery**: not performed.
- **Full offline-only test**: internet uplink was active.

## Failed
- Existing automated unit tests: 56 ran, 11 failures, 12 errors (`unittest_output.txt`). Indicates code/test drift.
