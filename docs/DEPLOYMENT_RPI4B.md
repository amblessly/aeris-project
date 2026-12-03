# AERIS Raspberry Pi 5 Deployment Guide

**Status legend:** **Verified in development** = dev tests/build/static checks passed. **Ready for Raspberry Pi deployment testing** = scripts/config/docs prepared. **Pending physical hardware validation** = must be executed on real Pi/hardware. **Deferred** = intentionally not implemented now.

**Current status:** Deployment preparation is **IMPLEMENTED — HARDWARE VALIDATION PENDING**. Do not mark production-ready until on-device hardware validation passes.

## 1. Target

- Raspberry Pi 4 Model B
- Raspberry Pi OS / compatible Linux (systemd, NetworkManager)
- Python 3.11+ recommended (3.9+ minimum per project docs)
- Existing AERIS backend (`app/`) + built frontend (`website/dist`)

## 2. Compatibility Notes

| Component | Status | Notes |
|---|---|---|
| Python app (FastAPI/Uvicorn/Pydantic) | Dev-verified | Install in venv on Pi; verify ARM wheels/versions. |
| MLX90640 | Hardware pending | Requires I2C enabled, `adafruit-circuitpython-mlx90640`, `adafruit-blinka`, `smbus2`. |
| LoRa SX127x | Hardware pending | Requires SPI enabled, `spidev`, `RPi.GPIO`, correct wiring/frequency. |
| USB GNSS (NMEA) | Hardware pending | Optional `pyserial`; no fake GPS. |
| Wi-Fi hotspot | Hardware pending | Uses NetworkManager/nmcli; AP mode adapter support required. |
| Wi-Fi failover (P1-A) | Implemented software, hardware pending | Disabled by default; no system changes unless explicitly enabled. |
| Frontend | Dev build verified | `website/dist` served locally; no CDN/runtime downloads required. |
| Offline map | Preserved | PMTiles/fonts served locally by backend. |

## 3. Pre-deployment Checklist (Dev machine)

1. `git status` - confirm no unintended changes staged/committed.
2. Run tests: `.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v`
3. Build frontend: `cd website && npm ci && npm run build`
4. Verify `website/dist/index.html` exists.
5. Prepare offline map data in `data/maps/` (do not rely on internet at runtime).
6. Copy project to Pi (git clone/copy/rsync excluding `.venv`, `node_modules`, large runtime data as appropriate).

## 4. Raspberry Pi Installation

### 4.1 Environment verification
```bash
sudo bash scripts/verify_pi_env.sh
```

### 4.2 Install system dependencies
```bash
sudo bash scripts/install_pi_deps.sh --with-hardware
```
Installs apt packages (python3-venv, i2c-tools, git, network-manager, iw, etc.). Hardware Python packages are optional and installed separately in venv.

### 4.3 Application install
```bash
cd /opt/aeris  # or chosen path
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
# On Pi with hardware:
pip install -r requirements-pi-hardware.txt
```

Build frontend on Pi (if Node available) or copy prebuilt `website/dist`:
```bash
cd website && npm ci && npm run build && cd ..
```

### 4.4 Configuration
```bash
sudo install -d -m 750 -o root -g root /etc/aeris
sudo install -m 640 -o root -g root config/aeris-rpi4b.env.example /etc/aeris/aeris.env
sudo nano /etc/aeris/aeris.env
```
Set strong `AERIS_HOTSPOT_PASSWORD`, explicit `AERIS_CORS_ORIGINS`, and verify hardware settings. Never commit real secrets.

### 4.5 Hotspot setup (Pi only)
```bash
sudo bash -c 'set -a; source /etc/aeris/aeris.env; set +a; bash scripts/setup_hotspot_nmcli.sh'
```
Verify AP mode support: `iw list | grep -A15 "Supported interface modes"`.

### 4.6 Systemd service
```bash
sudo bash scripts/install_services.sh /opt/aeris /opt/aeris/.venv/bin/python aeris
```
Checks:
```bash
sudo systemctl status aeris.service
journalctl -u aeris.service -n 100 --no-pager
```

## 5. Migration Procedure (Dev laptop -> Raspberry Pi 5)

1. **Backup on dev machine**: create git commit/stash as desired by user; copy `data/` and `.env` secrets separately.
2. **Transfer**: rsync/scp project to Pi (exclude `.venv`, `node_modules`, `website/dist` if rebuilding, local caches).
3. **Verify OS/hardware**: run `scripts/verify_pi_env.sh`.
4. **Install deps**: create venv, install `requirements.txt` and `requirements-pi-hardware.txt`.
5. **Build/copy frontend**: ensure `website/dist` exists.
6. **Configure secrets**: create `/etc/aeris/aeris.env` from `config/aeris-rpi4b.env.example`; chmod 640.
7. **Configure hotspot**: run `setup_hotspot_nmcli.sh` on Pi.
8. **Install service**: run `install_services.sh`.
9. **Validate**: use `docs/HARDWARE_VALIDATION_CHECKLIST.md`. Do not claim pass without real hardware tests.

## 6. Rollback

- **Service**: `sudo systemctl disable --now aeris.service`; restore previous unit from `/etc/systemd/system/aeris.service.bak.<timestamp>` if present.
- **Config**: keep backup of `/etc/aeris/aeris.env` before edits.
- **App files**: keep previous release directory, e.g. `/opt/aeris-prev`; switch symlink or service WorkingDirectory.
- **Hotspot**: `nmcli con down aeris-hotspot && nmcli con delete aeris-hotspot` (verify interface names first).
- **Database**: restore from backup created by `scripts/backup_aeris.sh`.

## 7. Offline Operation

- Dashboard assets are served from `website/dist`.
- Map tiles/fonts/style served by local backend `/api/map/*`.
- No CDN, no external JS/CSS/fonts, no remote map tiles, no runtime package downloads.
- Validate by disabling internet and loading dashboard on LAN/hotspot.

## 8. Security Notes

- No secrets in git. Use `/etc/aeris/aeris.env` with restricted permissions.
- CORS defaults to local origins; set `AERIS_CORS_ORIGINS` explicitly in deployment.
- Do not expose hotspot password via API (already enforced).
- Run service as non-root user where possible. Hardware access may require group memberships (i2c, spi, gpio, dialout).

## 9. Hardware Validation Boundary

All items in `docs/HARDWARE_VALIDATION_CHECKLIST.md` requiring physical Pi/hardware are **PENDING HARDWARE VALIDATION** until executed on actual Raspberry Pi 5.
