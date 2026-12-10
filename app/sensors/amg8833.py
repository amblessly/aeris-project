"""AMG8833 Grid-EYE thermal sensor interface (real hardware).

Reads actual 8x8 (64-pixel) thermal frames from a Panasonic AMG8833 over I2C.
Uses Adafruit_AMG88xx library for sensor reads, with the same 8x8 output shape
used by the dashboard/canvas.
"""
from __future__ import annotations

import fcntl
import math
import os
import threading
import time
from dataclasses import asdict, dataclass
from typing import Any, Optional

from app.config import (
    AMG8833_ENABLED,
    AMG8833_I2C_ADDRESS,
    AMG8833_I2C_BUS,
    AMG8833_POLL_HZ,
    THERMAL_FRAME_HEIGHT,
    THERMAL_FRAME_WIDTH,
)

_PIXEL_COUNT = THERMAL_FRAME_WIDTH * THERMAL_FRAME_HEIGHT  # 64

# Plausible temperature guardrails for AMG8833 pixel readings (Celsius).
_MIN_VALID_C = -40.0
_MAX_VALID_C = 120.0


@dataclass
class SensorStatus:
    connected: bool
    sensor: str = "AMG8833"
    bus: int = AMG8833_I2C_BUS
    address: int = AMG8833_I2C_ADDRESS
    refresh_hz: Optional[float] = None
    last_read_ts: Optional[float] = None
    frames_read: int = 0
    error: Optional[str] = None
    driver: Optional[str] = None
    last_frame_width: Optional[int] = None
    last_frame_height: Optional[int] = None
    last_valid_pixels: Optional[int] = None
    last_invalid_pixels: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["address_hex"] = hex(self.address)
        d["expected_pixels"] = _PIXEL_COUNT
        d["resolution"] = f"{THERMAL_FRAME_WIDTH}x{THERMAL_FRAME_HEIGHT}"
        if self.last_read_ts is not None:
            d["frame_age_s"] = round(max(0.0, time.time() - self.last_read_ts), 3)
        else:
            d["frame_age_s"] = None
        return d


@dataclass
class ThermalFrame:
    width: int
    height: int
    pixels_c: list[float]  # row-major, length width*height
    min_c: float
    max_c: float
    avg_c: float
    timestamp: float
    valid_pixels: int = 0
    invalid_pixels: int = 0


class AMG8833Sensor:
    CONNECT_RETRY_INTERVAL_S = 5.0
    READ_FAILURES_BEFORE_DISCONNECT = 3

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sensor: Any = None
        self._status = SensorStatus(connected=False, refresh_hz=AMG8833_POLL_HZ if AMG8833_ENABLED else None)
        self._last_frame: Optional[ThermalFrame] = None
        self._state: str = "initializing"  # initializing | connected | disconnected
        self._last_connect_attempt_ts: float = 0.0
        self._consecutive_read_failures: int = 0
        self._lock_fd: Any = None
        self._lock_path = f"/tmp/aeris-amg8833-i2c-{AMG8833_I2C_BUS}-{AMG8833_I2C_ADDRESS:#04x}.lock"

    @property
    def status(self) -> SensorStatus:
        with self._lock:
            return SensorStatus(**asdict(self._status))

    @property
    def sensor_state(self) -> str:
        with self._lock:
            return self._state

    @property
    def last_frame(self) -> Optional[ThermalFrame]:
        with self._lock:
            return self._last_frame

    def _acquire_process_lock(self) -> None:
        if self._lock_fd is not None:
            return
        fd = open(self._lock_path, "w")
        try:
            fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fd.write(str(os.getpid()))
            fd.flush()
            self._lock_fd = fd
        except Exception:
            try:
                fd.close()
            except Exception:
                pass
            raise RuntimeError(
                f"AMG8833 I2C lock is held by another process ({self._lock_path}); refusing competing access"
            )

    def _release_process_lock(self) -> None:
        fd = self._lock_fd
        self._lock_fd = None
        if fd is None:
            return
        try:
            fcntl.flock(fd.fileno(), fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            fd.close()
        except Exception:
            pass

    def _close_bus(self) -> None:
        # Adafruit_AMG88xx uses Adafruit_GPIO internally; we just drop reference and release lock.
        self._sensor = None
        self._release_process_lock()

    def _read_pixels_raw(self) -> list[float]:
        sensor = self._sensor
        if sensor is None:
            raise RuntimeError("AMG8833 sensor not initialized")
        pixels = sensor.readPixels()
        if not isinstance(pixels, list):
            pixels = list(pixels)
        if len(pixels) != _PIXEL_COUNT:
            raise ValueError(f"Expected {_PIXEL_COUNT} pixels, got {len(pixels)}")
        return [float(p) for p in pixels]

    def _validate_pixels(self, pixels: list[float]) -> tuple[bool, str | None]:
        if len(pixels) != _PIXEL_COUNT:
            return False, f"Invalid frame size: {len(pixels)} pixels (expected {_PIXEL_COUNT})"
        bad = 0
        for p in pixels:
            if not math.isfinite(p) or p < _MIN_VALID_C or p > _MAX_VALID_C:
                bad += 1
        if bad > 0:
            return False, f"Invalid thermal readings: {bad}/{_PIXEL_COUNT} pixels out of range"
        return True, None

    def _build_frame(self, pixels: list[float], ts: float) -> ThermalFrame:
        valid = [p for p in pixels if math.isfinite(p) and _MIN_VALID_C <= p <= _MAX_VALID_C]
        invalid_count = len(pixels) - len(valid)
        min_c = min(valid) if valid else 0.0
        max_c = max(valid) if valid else 0.0
        avg_c = (sum(valid) / len(valid)) if valid else 0.0
        return ThermalFrame(
            width=THERMAL_FRAME_WIDTH,
            height=THERMAL_FRAME_HEIGHT,
            pixels_c=[round(float(p), 2) for p in pixels],
            min_c=round(min_c, 2),
            max_c=round(max_c, 2),
            avg_c=round(avg_c, 2),
            timestamp=ts,
            valid_pixels=len(valid),
            invalid_pixels=invalid_count,
        )

    def _probe_and_init(self) -> None:
        """Initialize AMG8833 and confirm communication by reading a real frame."""
        try:
            # Adafruit_AMG88xx is the requested library.
            from Adafruit_AMG88xx import Adafruit_AMG88xx  # type: ignore
        except Exception as e:
            raise RuntimeError(f"Adafruit_AMG88xx library unavailable: {e}")

        self._close_bus()
        self._acquire_process_lock()

        # The Adafruit library uses Adafruit_GPIO I2C.
        # Pass busnum explicitly (default is usually 1 on Raspberry Pi).
        try:
            import Adafruit_GPIO.I2C as I2C
            sensor = Adafruit_AMG88xx(address=AMG8833_I2C_ADDRESS, i2c=I2C, busnum=AMG8833_I2C_BUS)
        except TypeError:
            # Fallback for signature differences
            sensor = Adafruit_AMG88xx(address=AMG8833_I2C_ADDRESS)
        self._sensor = sensor

        # Confirm actual communication by reading one full 8x8 frame.
        pixels = self._read_pixels_raw()
        ok, err = self._validate_pixels(pixels)
        if not ok:
            raise IOError(err or "AMG8833 frame validation failed")

        ts = time.time()
        frame = self._build_frame(pixels, ts)
        self._last_frame = frame
        self._status.connected = True
        self._status.error = None
        self._status.driver = "Adafruit_AMG88xx"
        self._status.refresh_hz = AMG8833_POLL_HZ
        self._status.last_read_ts = ts
        self._status.frames_read = 1
        self._status.last_frame_width = frame.width
        self._status.last_frame_height = frame.height
        self._status.last_valid_pixels = frame.valid_pixels
        self._status.last_invalid_pixels = frame.invalid_pixels
        self._state = "connected"
        self._consecutive_read_failures = 0

    def connect(self, force: bool = False) -> SensorStatus:
        with self._lock:
            now = time.time()
            if not force and self._sensor is not None and self._status.connected:
                return self.status
            if (
                not force
                and (now - self._last_connect_attempt_ts) < self.CONNECT_RETRY_INTERVAL_S
                and not self._status.connected
            ):
                return self.status
            self._last_connect_attempt_ts = now

            if not AMG8833_ENABLED:
                self._close_bus()
                self._status.connected = False
                self._status.error = "AMG8833 disabled by configuration"
                self._state = "disconnected"
                return self.status

            self._state = "initializing"
            try:
                self._probe_and_init()
                return self.status
            except Exception as e:
                self._close_bus()
                self._status.connected = False
                self._status.driver = None
                self._status.error = f"AMG8833 unavailable/failed: {e}"
                self._state = "disconnected"
                return self.status

    def read_frame(self) -> Optional[ThermalFrame]:
        with self._lock:
            if not AMG8833_ENABLED:
                return None

            if self._sensor is None or not self._status.connected:
                self.connect(force=False)
                if self._sensor is None or not self._status.connected:
                    return None
                return self._last_frame

            try:
                pixels = self._read_pixels_raw()
                ok, err = self._validate_pixels(pixels)
                if not ok:
                    raise IOError(err or "Invalid AMG8833 frame")
                ts = time.time()
                frame = self._build_frame(pixels, ts)
                self._last_frame = frame
                self._status.connected = True
                self._status.error = None
                self._status.last_read_ts = ts
                self._status.frames_read += 1
                self._status.last_frame_width = frame.width
                self._status.last_frame_height = frame.height
                self._status.last_valid_pixels = frame.valid_pixels
                self._status.last_invalid_pixels = frame.invalid_pixels
                self._state = "connected"
                self._consecutive_read_failures = 0
                return frame
            except Exception as e:
                self._consecutive_read_failures += 1
                self._status.error = f"AMG8833 read failed: {e}"
                self._close_bus()
                if self._consecutive_read_failures >= self.READ_FAILURES_BEFORE_DISCONNECT:
                    self._status.connected = False
                    self._state = "disconnected"
                return None

    def disconnect(self) -> None:
        with self._lock:
            self._close_bus()
            self._status.connected = False
            self._state = "disconnected"


# Simple module-level singleton for app use
sensor = AMG8833Sensor()
