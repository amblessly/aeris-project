# AERIS Hardware Validation Checklist (Raspberry Pi 5)

**Status legend:** **Verified in development** = dev checks passed. **Ready for Raspberry Pi deployment testing** = prepared for on-device execution. **Pending physical hardware validation** = not run on real hardware. **Deferred** = out of current scope.

Mark each item: **PASS**, **FAIL**, or **PENDING HARDWARE VALIDATION**. Do not mark PASS without executing on real hardware.

## Environment
- [ ] Raspberry Pi 5 boots with target OS image and power supply stable.
- [ ] `scripts/verify_pi_env.sh` passes (Python, venv, I2C/SPI tools, NetworkManager, iw, systemd).
- [ ] Required groups/permissions set for service user (i2c, spi, gpio, dialout as needed).

## Network / Hotspot / P1-A
- [ ] Hotspot `AERIS-GroundStation` visible with WPA2-PSK.
- [ ] Laptop connects to hotspot and receives expected IP range/gateway `192.168.4.1`.
- [ ] Dashboard loads at `http://192.168.4.1:5000` (or HTTPS if configured).
- [ ] `/api/status` reports network/wifi health without fabricated values.
- [ ] External 5GHz USB adapter detected (`iw dev`, `nmcli dev status`).
- [ ] Failover disabled default: no system network changes observed.
- [ ] With failover enabled in controlled test: primary disconnect causes backup takeover after hysteresis.
- [ ] Primary recovery returns to primary after recovery checks/backoff.
- [ ] No repeated interface flapping observed.
- [ ] Development laptop config not modified by scripts (verify scripts run on Pi only).

## Sensors / Integrations
- [ ] MLX90640 detected on I2C (`i2cdetect -y 1` shows 0x33 or configured address).
- [ ] `/api/status` shows sensor connected and thermal frames available.
- [ ] Thermal presence detection events recorded only from real frames.
- [ ] LoRa module initializes; `/api/status` reports real transmitter state.
- [ ] LoRa TX sends real packet when hardware present; failures reported as disconnected/error.
- [ ] USB GNSS (if present) reports real fix or unavailable/stale; no fake coordinates.

## Application / Reliability
- [ ] `systemctl status aeris.service` active after boot.
- [ ] Service restarts on failure (`Restart=on-failure`).
- [ ] Journald logs visible (`journalctl -u aeris.service`).
- [ ] `/api/diagnostics` returns heartbeat/watchdog/disk/power/systemd/journal visibility.
- [ ] `/api/logs/export` downloads logs zip.
- [ ] Offline mode: disable internet, dashboard loads, map loads from local PMTiles.
- [ ] WebSocket reconnects cleanly; no false healthy status during disconnects.

## Thermal / Power
- [ ] CPU temperature stable under load (no throttling-induced failure).
- [ ] Power supply adequate for Pi + MLX90640 + LoRa + USB Wi-Fi adapter + GNSS.
- [ ] Power health reports unavailable when no measurable power source; real readings when available.

## Rollback
- [ ] Service can be stopped/disabled and previous version restored.
- [ ] Config backup restored successfully.
- [ ] Database backup restored successfully.
