# AERIS Pin Map - Raspberry Pi 5

> Same 40-pin GPIO header layout as Raspberry Pi 4B. Verify wiring before powering.
> **Never put 5V on 3.3V GPIO signal pins.** Keep common GND across all modules.

## Power
| Source | Pi 5 Physical Pin | Notes |
|---|---:|---|
| 5V (power module/buck converter) | Pin 2 or Pin 4 | Use stable 5V supply; Pi 5 recommends 5A-capable PSU |
| GND | Pin 6/9/14/20/25/30/34/39 | Common ground with all modules |

## NEO-6MV2 GPS (UART NMEA, 9600 baud default)
| NEO-6MV2 Pin | Pi 5 Physical Pin | BCM | Notes |
|---|---:|---:|---|
| VCC | Pin 2 (5V) | - | **Only if your NEO-6MV2 breakout regulator supports 5V**. If 3.3V-only, use Pin 1 (3.3V). |
| GND | Pin 14 | - | Ground |
| TX | Pin 10 | GPIO 15 (UART RXD0) | GPS TX -> Pi RX |
| RX | Pin 8 | GPIO 14 (UART TXD0) | Pi TX -> GPS RX (optional; AERIS reads NMEA only) |

AERIS config:
```env
AERIS_GPS_ENABLED=auto
AERIS_GPS_PORT=/dev/serial0
AERIS_GPS_BAUD=9600
AERIS_GPS_FRESH_S=10
AERIS_GPS_STALE_S=60
```

## MLX90640 Thermal Camera (I2C, 3.3V)
| MLX90640 Pin | Pi 5 Physical Pin | BCM | Notes |
|---|---:|---:|---|
| VIN/VCC | Pin 1 | - | **3.3V only** |
| GND | Pin 9 | - | Ground |
| SDA | Pin 3 | GPIO 2 (I2C1 SDA) | I2C bus 1 |
| SCL | Pin 5 | GPIO 3 (I2C1 SCL) | I2C bus 1 |

AERIS config defaults:
```env
AERIS_MLX90640_ENABLED=1
AERIS_MLX90640_I2C_BUS=1
AERIS_MLX90640_I2C_ADDRESS=0x33
AERIS_MLX90640_REFRESH_HZ=4
```

## Ra-02 / SX1278 LoRa (SPI, 3.3V only)
| LoRa Pin | Pi 5 Physical Pin | BCM | AERIS Config |
|---|---:|---:|---|
| VCC | Pin 17 | - | **3.3V only** |
| GND | Pin 20 | - | Ground |
| SCK/SCLK | Pin 23 | GPIO 11 (SPI0 SCLK) | SPI bus 0 |
| MISO | Pin 21 | GPIO 9 (SPI0 MISO) | SPI bus 0 |
| MOSI | Pin 19 | GPIO 10 (SPI0 MOSI) | SPI bus 0 |
| NSS/CS | Pin 24 | GPIO 8 (SPI0 CE0) | `AERIS_LORA_PIN_NSS=8` |
| RESET/RST | Pin 22 | GPIO 25 | `AERIS_LORA_PIN_RESET=25` |
| DIO0 | Pin 18 | GPIO 24 | `AERIS_LORA_PIN_DIO0=24` |

AERIS config defaults:
```env
AERIS_LORA_ENABLED=1
AERIS_LORA_SPI_BUS=0
AERIS_LORA_SPI_DEVICE=0
AERIS_LORA_PIN_NSS=8
AERIS_LORA_PIN_RESET=25
AERIS_LORA_PIN_DIO0=24
AERIS_LORA_FREQUENCY_MHZ=433.0   # verify your module/region
```

## Physical setup checklist (you do on Raspberry Pi 5)
- [ ] Flash Raspberry Pi OS (64-bit recommended) to SD card.
- [ ] Enable I2C, SPI, UART via `sudo raspi-config` (Interface Options).
- [ ] For NEO-6MV2 UART: Serial login shell **No**, serial hardware **Yes**.
- [ ] Remove serial console from cmdline if present; consider `dtoverlay=disable-bt` if using PL011 UART for GPS stability.
- [ ] Reboot after raspi-config changes.
- [ ] Verify devices: `ls -l /dev/serial0 /dev/i2c-1 /dev/spidev0.0`.
- [ ] Install deps: `python -m pip install -r requirements.txt -r requirements-pi-hardware.txt`.
- [ ] On Pi 5, if `RPi.GPIO` has issues, install compatibility: `sudo apt install -y python3-rpi-lgpio` (or `python3-lgpio` as appropriate for your OS image) and test LoRa.
- [ ] Check power converter output with multimeter before connecting Pi: stable ~5.0V, 5A-capable recommended.
- [ ] Wire one module at a time, power off before rewiring.
- [ ] Confirm common GND and correct voltages before boot.

## Diagram
See `docs/rpi5-wiring-diagram.png`.