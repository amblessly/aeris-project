# AERIS (Raspberry Pi 4B) — Offline Ground Station

Offline AERIS system: MLX90640 thermal sensing + LoRa telemetry + local web dashboard (React/Vite served by FastAPI). Designed for local Wi‑Fi hotspot use (no internet required for core operation). No simulated sensor/radio data in production paths.

## Quick start (dev)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
# Install Python deps as needed for your environment (see project docs/scripts).
cd website && npm ci && npm run build && cd ..
cp config/aeris-groundstation.env.example .env  # edit as needed
python -m app.main
```
Open: `http://localhost:5000` (dev). Pi hotspot target: `http://192.168.4.1:5000` (HTTPS recommended for browser geolocation).

## Key docs / config
- Env example: `config/aeris-groundstation.env.example`
- Offline maps: `data/maps/README.md`
- Scripts: `scripts/` (hotspot, service, HTTPS cert)
- Tests: `tests/`

## Current wired pin setup (as configured now)
> Verify before powering. Use common GND. Do not put 5V on 3.3V GPIO pins.

| Component | Pin Name | Raspberry Pi Pin | Function |
|---|---|---|---|
| MLX90640 | VCC | Pin 1 (3.3V) | Power (3.3V) |
| MLX90640 | GND | Pin 6 (GND) | Ground |
| MLX90640 | SDA | Pin 3 (GPIO 2) | I2C Data |
| MLX90640 | SCL | Pin 5 (GPIO 3) | I2C Clock |
| Ra-02 (SX1278) | VCC | Pin 17 (3.3V) | Power (3.3V) |
| Ra-02 (SX1278) | GND | Pin 9 or 20 (GND) | Ground |
| Ra-02 (SX1278) | MISO | Pin 21 (GPIO 9) | SPI0 MISO |
| Ra-02 (SX1278) | MOSI | Pin 19 (GPIO 10) | SPI0 MOSI |
| Ra-02 (SX1278) | SCK | Pin 23 (GPIO 11) | SPI0 SCLK |
| Ra-02 (SX1278) | NSS / CS | Pin 18 (GPIO 24) | Chip Select |
| Ra-02 (SX1278) | RESET | Pin 16 (GPIO 23) | Reset Pin |
| Ra-02 (SX1278) | DIO0 | Pin 12 (GPIO 18) | Packet Interrupt |

If LoRa pins differ from code defaults, set `AERIS_LORA_PIN_NSS`, `AERIS_LORA_PIN_RESET`, `AERIS_LORA_PIN_DIO0` (and related `AERIS_LORA_*`) in your env/config.

## Run (prod-ish on Pi)
- Build site: `cd website && npm ci && npm run build && cd ..`
- Run: `python -m app.main` (or `uvicorn app.dashboard.routes:app --host 0.0.0.0 --port 5000`)
- Systemd: `sudo bash scripts/install_services.sh /path/to/aeris-project /path/to/.venv/bin/python pi`

## Notes
- Hardware (MLX90640/LoRa/hotspot/GPS) must be verified on the target Pi; many behaviors are **not tested** off-device.
- LoRa is for selected telemetry only (no continuous thermal streaming). Receiver/end-to-end RF validation may be incomplete without compatible receiver.
- Browser geolocation needs HTTPS on LAN IP in many browsers; use `scripts/generate_local_https_cert.sh` or `mkcert`.

## Safety
Real data only: no fake sensor frames, no fabricated detections/RF metrics. Missing hardware is reported as unavailable/error.
