# AERIS Improvement Roadmap

> Status: **Documentation / planning**. Items below are proposed improvements and implementation tasks. They are **not** implemented or hardware-verified unless explicitly marked otherwise.
>
> Sources reviewed: `README.md`, `prototype_measurement_report.md`, `sop_measurement_descriptions.md`, current `app/` and `website/` codebase, and the 2026-11-23 project audit request.

## 1. Current Baseline (Preserve)

These working/intentional components must be preserved unless a verified replacement is required:

| Area | Current implementation | Preserve notes |
|---|---|---|
| Backend runtime | FastAPI app in `app/`, entry `app/main.py` | Local/offline-first server, serves API + website build |
| Thermal sensor path | `app/sensors/mlx90640.py`, `app/sensors/thermal_processing.py` | Real MLX90640 reads only; no simulated sensor data |
| Presence detection | `app/ai/human_detection.py` | Thermal presence heuristic only; **not** human identification |
| LoRa TX | `app/communication/lora_transmitter.py` | Real SX127x SPI/GPIO TX when hardware/config available; no fake RF metrics |
| LoRa RX status | `app/communication/lora_receiver.py` | Placeholder/status only; receiver hardware/protocol still required |
| Storage | `app/storage/database.py` (SQLite) | Keeps readings/events/transmissions |
| State orchestration | `app/services/data_manager.py` | Polling loop, system state, LoRa scheduling |
| GPS/NMEA local source | `app/services/gps_source.py`, `app/services/nmea.py` | Read-only USB GNSS NMEA parser/reader; no invented coordinates |
| Dashboard API/UI serving | `app/dashboard/routes.py` | REST/WebSocket/map endpoints; serves `website/dist` |
| Frontend dashboard | `website/` (React + Vite + TS + Zustand) | Preserve existing design unless improvement requires a change |
| Offline map | PMTiles/MapLibre local assets, `/api/map/*` | Fully offline; no external CDN/tile fallback |
| Deployment scripts | `scripts/*.sh`, `scripts/aeris.service` | Pi hotspot/cert/service helpers; verify on target hardware |
| Config/docs | `config/aeris-groundstation.env.example`, `README.md`, reports | Protected env config; no credentials in frontend/public API |

## 2. Identified Problems (from reports + audit)

| ID | Problem | Evidence / impact | Current state |
|---|---|---|---|
| P1 | No verified real-hardware measurement baseline | `prototype_measurement_report.md` finds all DB rows are failure/disconnected logs; no valid sensor/RF/latency/power/AI measurements. | **Not tested** on attached target hardware in this workspace |
| P2 | Wi-Fi coverage/range and single-link fragility | Pi built-in Wi-Fi/hotspot may be insufficient in field conditions; reconnect behavior needs hardening. | Hotspot scripts/config exist; external 5GHz adapter + failover not implemented |
| P3 | Latency not measured/optimized end-to-end | Report defines latency budgets but no measured values; dashboard/API/WebSocket/processing path can add avoidable delay. | Proposed measurement and optimization |
| P4 | No real video pipeline; image/thermal payload handling needs efficiency review | Current system sends thermal heatmap/state, not video. Any image/video handling must be compressed and stable. | Thermal heatmap over WS; no video downlink implemented |
| P5 | GPS/GNSS hardware integration incomplete on drone/device side | Browser geolocation and optional USB GNSS exist, but drone coordinates are not integrated as real telemetry source. | No simulated GPS; real GPS/GNSS integration still needed |
| P6 | Detection acknowledgment workflow missing | Operators can view detections but no explicit acknowledgment/triage state. | Proposed UI/API/storage change |
| P7 | Battery/power management not instrumented | No battery telemetry, no INA/power monitor integration, no runtime reporting. | Not available; estimates only in report |
| P8 | Telemetry/connection status can be clearer and less noisy | Report/UI need robust status semantics; stale/flickering status harms operator trust. | Partial handling exists; needs audit and hardening |
| P9 | Documentation drift / duplication | README had duplicated architecture sections (deduped in 2026-11-23 cleanup); roadmap/tasks were scattered. | Improved by this roadmap; keep docs synced |
| P10 | Dev dependency/script drift | `website/package.json` has stale `dev:backend`/`install:all` paths referencing old `../backend`; `numpy` in `requirements.txt` is not imported by active app/tests. | Needs verification before removal/change |

## 3. Improvement Roadmap (Requested)

### 3.1 Wi-Fi Coverage

**Status (2026-11-23, P1-A software implemented - hardware validation pending):** Added config contract (`AERIS_WIFI_FAILOVER_*`), deterministic failover state machine with hysteresis/reconnect backoff/recovery-to-primary, API/WS `wifi_failover` visibility, health network failover summary, and dashboard active-interface/failover display. Failover is disabled by default; system network changes guarded by `AERIS_WIFI_FAILOVER_ALLOW_SYSTEM_CHANGES=0` and platform/tool checks. **PENDING HARDWARE VALIDATION** on Raspberry Pi 4B with external 5GHz USB adapter.

**Goal:** Improve field connectivity and resilience without making LoRa dependent on Wi-Fi.

**Proposed improvements**
- Add support for an **external 5GHz USB Wi-Fi adapter** as primary link.
- Keep **Raspberry Pi built-in Wi-Fi** as backup/failover.
- Implement deterministic connection selection: preferred interface/SSID, health checks, failover, and reconnection backoff.
- Expose active interface, mode (AP/client), signal quality, IP, and failover reason in `/api/status` and dashboard.

**Hardware requirements**
- Raspberry Pi 4B-compatible external 5GHz USB Wi-Fi adapter (driver support on Raspberry Pi OS required).
- Dual-band antennas/cabling as needed; stable 5V power supply with headroom for USB adapter.
- Optional: USB-powered hub only if power budget is verified (avoid brownouts).

**Software tasks**
- Extend network config in `app/config.py`/env: primary/backup interface, preferred SSID/band, reconnect intervals.
- Add network manager/service abstraction (nmcli/iw/systemd-networkd strategy; Pi-only, not applied on dev laptop).
- Add connection watchdog with hysteresis to prevent status flickering.
- Update dashboard network card to show active link and failover state.
- Add deployment docs and verification checklist on real Pi hardware.

**Priority:** **High** (field reliability).  
**Dependencies:** Pi hardware access, adapter driver validation.

### 3.2 Latency Optimization

**Goal:** Reduce avoidable end-to-end delay and make latency observable.

**Proposed improvements**
- Measure latency before optimizing: sensor read, processing, state publish, WS send, UI render, LoRa TX queue.
- Reduce unnecessary polling, duplicate state broadcasts, and heavy payloads.
- Throttle/coalesce dashboard updates; send diffs or bounded payloads where appropriate.
- Avoid blocking I/O in hot paths; profile Python loop and WebSocket broadcast.

**Hardware requirements**
- Raspberry Pi 4B target for realistic timing (dev laptop numbers are not valid deployment metrics).
- Optional instrumentation: second clock-synced node for LoRa RX latency tests.

**Software tasks**
- Add lightweight timing instrumentation (`time.perf_counter`) behind debug/metrics flag.
- Audit `app/services/data_manager.py` polling intervals and WS broadcast size.
- Audit frontend render/update paths for unnecessary re-renders.
- Add latency fields to status/API only when measured; otherwise report unavailable.
- Document measurement method and pass/fail thresholds.

**Priority:** **High**.  
**Dependencies:** Measurement harness; no fake latency values.

### 3.3 Image and Video Handling

**Goal:** Improve image/compression/transmission efficiency while preserving stability.

**Proposed improvements**
- Keep thermal data as compact numeric/bitmap payload; avoid sending redundant frames.
- If RGB/video is added, use hardware-accelerated encoding where available and explicit bitrate/FPS caps.
- Compress still images (JPEG/WebP/PNG as appropriate) before storage/transmission; record size and timestamp.
- Separate "live preview" from "event capture" quality settings.

**Hardware requirements**
- Camera/video source only if scope expands (CSI/USB camera); not required for current MLX90640-only build.
- Adequate Pi CPU/GPU headroom and storage for captures.

**Software tasks**
- Define payload budgets for WS/LoRa/storage.
- Add optional image compression utility with configurable quality.
- Ensure LoRa carries telemetry/events only, never full image/video streams.
- Add backpressure/drop policy with explicit counters (no silent failure).
- Validate dashboard stability under poor network conditions.

**Priority:** **Medium** (High if video feature is requested).  
**Dependencies:** Product decision on video scope; hardware encoder support on Pi.

### 3.4 GPS/GNSS Integration

**Goal:** Display real drone coordinates from actual GPS/GNSS hardware.

**Proposed improvements**
- Integrate a real GPS/GNSS receiver (USB serial NMEA or UART module) as the authoritative device position source.
- Distinguish coordinate sources clearly: drone GNSS, local USB GNSS, browser geolocation (operator device).
- Publish fix quality metadata: lat/lon, altitude, accuracy/HDOP, fix type, satellites, timestamp, source.
- Never display or inject simulated GPS coordinates.

**Hardware requirements**
- GPS/GNSS module compatible with Raspberry Pi (USB NMEA dongle or UART GNSS with antenna).
- Active antenna placement with sky view; verify power and baud rate.

**Software tasks**
- Extend `app/services/gps_source.py`/NMEA parsing for required fix fields (GGA/RMC/GSA as needed).
- Add drone telemetry position mapping in `data_manager`/state model.
- Update dashboard map/UI to show real drone coordinates and fix quality; keep unavailable states explicit.
- Add tests for NMEA parsing and stale-fix handling.
- Field-test fix acquisition, accuracy, and stale/invalid data behavior.

**Priority:** **High**.  
**Dependencies:** GNSS hardware; antenna placement; no simulation.

### 3.5 Detection Acknowledgment

**Goal:** Make detections actionable for operators.

**Proposed improvements**
- Add detection acknowledgement states: `new`, `acknowledged`, `dismissed/false_positive` (as appropriate), with operator/timestamp.
- Show visible dashboard notification/banner/toast for new detections.
- Keep acknowledgement persistent in SQLite and synchronized over WebSocket/API.
- Prevent alert spam by deduplicating repeated detections within a configurable window.

**Hardware requirements**
- None beyond existing system; optional audio/buzzer is out of scope unless requested.

**Software tasks**
- DB migration: add acknowledgement fields/table with backward-compatible defaults.
- API endpoints: acknowledge/update detection event.
- WebSocket events for detection created/acknowledged.
- Dashboard UI: notification, acknowledge button, filter by acknowledgement state.
- Tests for DB migration, API, and UI state transitions.

**Priority:** **High**.  
**Dependencies:** Data model decision; preserve existing detection history.

### 3.6 Battery and Power Management

**Goal:** Make power visible and prevent brownout-related instability.

**Proposed improvements**
- Add real battery/power telemetry source (ADC/INA219/INA226/fuel gauge/UPS HAT telemetry as selected).
- Report voltage, current, power, battery percentage (if supported), and estimated runtime only when based on measured/configured data.
- Add low-battery warnings and safe-shutdown thresholds (configurable, hardware-validated).
- Document power budget for Pi 4B + MLX90640 + LoRa + Wi-Fi adapter + GNSS.

**Hardware requirements**
- Power monitoring hardware compatible with Pi (INA219/INA226, smart UPS HAT, or battery fuel gauge).
- Battery/power supply sized for peak loads (radio TX, Wi-Fi adapter, CPU bursts).
- Proper wiring/fusing per hardware manufacturer guidance.

**Software tasks**
- Add power telemetry module and config; expose unavailable when no sensor present.
- Store periodic power samples for diagnostics (bounded retention).
- Dashboard power card with clear unavailable/estimated/measured labels.
- Load-test with TX bursts and Wi-Fi failover.

**Priority:** **Medium-High** (High for untethered drone deployment).  
**Dependencies:** Hardware selection; calibration.

### 3.7 Monitoring and Reliability

**Status (2026-11-23, P1-E software extended - dev-verified, hardware validation pending):** Core health model (`health.overall`, `health.subsystems`) includes sensor/thermal/detection/lora/network/gps/storage/power. Added Wi-Fi `last_verified_ts`, CORS safe defaults, heartbeat/watchdog timestamps, systemd/journal visibility probes (when available), recent error buffer, `/api/diagnostics`, `/api/logs/export`, storage/disk probes, sysfs power health (real readings only; unavailable when absent), and frontend System Diagnostics summary in CommLinkHealth. Full Python test suite and frontend build pass in dev.

**Pending / hardware validation:** on-device systemd/journald behavior, real power sensor/UPS readings, watchdog/sd_notify integration, centralized error panel/log viewer UI, broader health dashboard, end-to-end reliability under Pi hardware load.

**Goal:** Improve operator trust through stable, accurate system health reporting.

**Proposed improvements**
- Add structured health model: sensor, detection, LoRa, GPS, network, storage, power, map.
- Add heartbeat/watchdog and service restart visibility (systemd/journal integration on Pi).
- Prevent status flickering with debounce/hysteresis and "last verified" timestamps.
- Add error reporting panel/log export with actionable codes.
- Add connection quality indicators only when measured (RSSI/SNR/latency) - no fabricated values.
- Harden CORS for deployment: explicit allowed origins, no wildcard+credentials.

**Hardware requirements**
- None required for software health; LoRa RSSI/SNR requires receiver-side implementation/hardware.

**Software tasks**
- Normalize status enums and timestamps in backend state.
- Add frontend state transition rules to avoid rapid connecting/connected flapping.
- Add tests for status transitions and stale-data handling.
- Add observability endpoints/log rotation checks (`scripts/aeris-logrotate.conf` exists; verify deployment).

**Priority:** **High**.  
**Dependencies:** Some metrics require hardware.

## 4. Implementation Priority

| Priority | Items | Rationale |
|---|---:|---|
| P0 - Safety/Integrity | No simulated data; preserve working features; hardware-verified metrics only | Project constraint and operator trust |
| P1 - High | 3.1 Wi-Fi coverage/failover, 3.4 real GPS/GNSS, 3.5 detection acknowledgment, 3.7 monitoring/reliability, 3.2 latency measurement/optimization | Directly affects mission usability and reliability |
| P2 - Medium-High | 3.6 battery/power management | Critical for untethered deployment; requires hardware |
| P3 - Medium | 3.3 image/video handling improvements | Needed when capture/video scope expands; current thermal feed can be optimized incrementally |

## 5. Suggested Implementation Phases

| Phase | Scope | Exit criteria |
|---|---|---|
| Phase A - Measurement baseline | Instrument latency, network, power, GPS, LoRa; document test setup | Repeatable measurement scripts/logs; no fabricated metrics |
| Phase B - Reliability core | Wi-Fi failover, status debounce/hysteresis, detection acknowledgment, GPS source integration | Stable status in dev tests; real hardware verification plan ready |
| Phase C - Power & field readiness | Battery/power telemetry, low-power warnings, deployment/service hardening | Power readings validated on hardware; safe shutdown behavior tested |
| Phase D - Media optimization | Image compression/event capture; optional video pipeline evaluation | Payload size/latency/stability measured; no dashboard instability |

## 6. Documentation / Process Rules

- Do not remove working features or replace modules without a valid, tested reason.
- Do not introduce simulated sensor data, fake GPS, or fabricated RF/power/latency measurements.
- Keep system fully offline during operation; no external CDN/map/API dependency.
- Create backups before cleanup/refactors; keep changes small and verifiable.
- Update `README.md`, this roadmap, and test/docs when behavior changes.
- Mark every hardware-dependent claim as **TESTED**, **PARTIALLY TESTED**, or **NOT TESTED** with environment details.
