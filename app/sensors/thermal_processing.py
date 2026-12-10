"""Thermal frame processing and general thermal-object segmentation.

Derives summary statistics and detects warm thermal regions from actual AMG8833
8x8 frames. This is NOT human identification and NOT hand-only detection.
It reports general warm regions (person-sized, hand-sized, or other warm objects)
based on real temperature readings.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from app.config import (
    THERMAL_MAX_VALID_C,
    THERMAL_MIN_VALID_C,
    THERMAL_PRESENCE_DELTA_C,
    THERMAL_PRESENCE_MIN_PIXELS,
)
from app.sensors.amg8833 import ThermalFrame


@dataclass
class ThermalRegion:
    id: int
    pixels: int
    bbox: dict[str, int]          # x_min,y_min,x_max,y_max in sensor grid coords
    centroid: dict[str, float]    # x,y and normalized
    max_c: float
    mean_c: float
    delta_c: float                # mean above background
    confidence: float             # heuristic, 0..1
    size_class: str               # small|medium|large
    label: str                    # general label, not biometric identity

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ThermalAnalysis:
    person_detected: bool
    detection_type: str  # "thermal_object" | "none" | "unavailable"
    confidence: float    # heuristic score 0..1
    hot_pixels: int
    threshold_c: float
    min_c: float
    max_c: float
    avg_c: float
    warmest_centroid: Optional[dict[str, float]] = None
    regions: list[dict[str, Any]] = field(default_factory=list)
    region_count: int = 0
    background_ready: bool = False
    note: str = "General thermal-region detection from real AMG8833 readings; not human identification."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _BackgroundModel:
    def __init__(self) -> None:
        self.baseline: list[float] | None = None
        self.frames = 0

    def reset(self) -> None:
        self.baseline = None
        self.frames = 0

    def update(self, pixels: list[float], warm_mask: list[bool]) -> None:
        # Per-pixel EMA baseline. Warm pixels are excluded so objects don't get absorbed.
        if self.baseline is None:
            self.baseline = list(pixels)
            self.frames = 1
            return
        # Adapt faster when no warm object is on that pixel; very slow otherwise.
        for i, v in enumerate(pixels):
            b = self.baseline[i]
            if warm_mask[i]:
                alpha = 0.01  # very slow adaptation under warm object
            else:
                alpha = 0.05  # gradual ambient adaptation
            self.baseline[i] = b + (v - b) * alpha
        self.frames += 1

    def delta(self, pixels: list[float]) -> list[float]:
        if self.baseline is None:
            avg = sum(pixels) / len(pixels)
            return [p - avg for p in pixels]
        return [p - b for p, b in zip(pixels, self.baseline)]


_bg = _BackgroundModel()


def reset_background() -> None:
    _bg.reset()


def _connected_components(mask: list[bool], width: int, height: int) -> list[list[int]]:
    seen = [False] * (width * height)
    components: list[list[int]] = []
    for idx in range(width * height):
        if not mask[idx] or seen[idx]:
            continue
        stack = [idx]
        seen[idx] = True
        comp: list[int] = []
        while stack:
            cur = stack.pop()
            comp.append(cur)
            x = cur % width
            y = cur // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if nx < 0 or nx >= width or ny < 0 or ny >= height:
                    continue
                nidx = ny * width + nx
                if seen[nidx] or not mask[nidx]:
                    continue
                seen[nidx] = True
                stack.append(nidx)
        components.append(comp)
    return components


def _size_class(pixel_count: int) -> str:
    if pixel_count >= 11:
        return "large"
    if pixel_count >= 4:
        return "medium"
    return "small"


def _label_for(region_pixels: int, delta_c: float) -> str:
    # General labels only (no biometric identity / no invented shape).
    if region_pixels >= 12 and delta_c >= 2.0:
        return "large_warm_region"
    if region_pixels >= 4:
        return "warm_region"
    return "small_warm_region"


def analyze_frame(frame: ThermalFrame) -> ThermalAnalysis:
    pixels = frame.pixels_c
    width, height = frame.width, frame.height
    valid = [v for v in pixels if THERMAL_MIN_VALID_C <= v <= THERMAL_MAX_VALID_C]
    if not valid:
        return ThermalAnalysis(
            person_detected=False,
            detection_type="none",
            confidence=0.0,
            hot_pixels=0,
            threshold_c=0.0,
            min_c=frame.min_c,
            max_c=frame.max_c,
            avg_c=frame.avg_c,
            note="No valid thermal readings in frame.",
        )

    avg_c = sum(valid) / len(valid)
    max_c = max(valid)
    min_c = min(valid)

    # Warm pixel detection relative to scene average AND per-pixel background.
    # This is general thermal segmentation, not person-only detection.
    bg_deltas = _bg.delta(pixels)
    bg_ready = _bg.baseline is not None and _bg.frames >= 3

    delta_threshold = max(2.0, THERMAL_PRESENCE_DELTA_C - 0.5)
    abs_threshold = avg_c + delta_threshold

    # Safeguard: if baseline is ready but the whole frame shifted far away
    # (e.g. bad initial baseline/sensor warmup), recalibrate baseline.
    if bg_ready:
        over = sum(1 for d in bg_deltas if abs(d) >= delta_threshold)
        if over >= int(0.75 * len(pixels)):
            _bg.reset()
            bg_deltas = _bg.delta(pixels)
            bg_ready = False

    warm_mask = [False] * len(pixels)
    for i, v in enumerate(pixels):
        if not (THERMAL_MIN_VALID_C <= v <= THERMAL_MAX_VALID_C):
            continue
        over_avg = v >= abs_threshold
        over_bg = bg_deltas[i] >= delta_threshold if bg_ready else False
        # Strong absolute heat also counts (helps for close warm objects).
        strong_abs = v >= max(33.0, avg_c + 2.0)
        warm_mask[i] = bool(over_avg or over_bg or (strong_abs and (v - avg_c) >= 1.5))

    # Update background after classifying warm pixels (do not absorb warm pixels quickly).
    _bg.update(pixels, warm_mask)

    components = _connected_components(warm_mask, width, height)
    regions: list[ThermalRegion] = []
    hot_pixels_total = 0
    for comp in components:
        if len(comp) < 1:
            continue
        xs = [i % width for i in comp]
        ys = [i // width for i in comp]
        vals = [pixels[i] for i in comp]
        deltas = [bg_deltas[i] for i in comp]
        comp_max = max(vals)
        comp_mean = sum(vals) / len(vals)
        comp_delta = sum(deltas) / len(deltas)
        hot_pixels_total += len(comp)

        # Confidence is heuristic (contrast + size), not identity certainty.
        size_score = min(1.0, len(comp) / 8.0)
        contrast_score = min(1.0, max(0.0, comp_delta) / 4.0)
        abs_score = min(1.0, max(0.0, (comp_max - avg_c)) / 5.0)
        conf = max(0.0, min(1.0, 0.45 * size_score + 0.35 * contrast_score + 0.20 * abs_score))

        # Ignore tiny/noisy single-pixel blips unless very hot.
        if len(comp) < 2 and comp_delta < 3.0 and (comp_max - avg_c) < 3.0:
            continue

        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        regions.append(ThermalRegion(
            id=0,
            pixels=len(comp),
            bbox={
                "x_min": min(xs), "y_min": min(ys),
                "x_max": max(xs), "y_max": max(ys),
            },
            centroid={
                "x": round(cx, 2),
                "y": round(cy, 2),
                "x_norm": round(cx / max(width - 1, 1), 4),
                "y_norm": round(cy / max(height - 1, 1), 4),
            },
            max_c=round(comp_max, 2),
            mean_c=round(comp_mean, 2),
            delta_c=round(comp_delta, 2),
            confidence=round(conf, 3),
            size_class=_size_class(len(comp)),
            label=_label_for(len(comp), comp_delta),
        ))

    # Sort by significance (pixels then max temp)
    regions.sort(key=lambda r: (r.pixels, r.max_c), reverse=True)
    for i, r in enumerate(regions, start=1):
        r.id = i

    region_count = len(regions)
    detected = region_count > 0
    primary = regions[0] if regions else None

    # Backward-compatible fields. person_detected means meaningful warm region detected.
    # Confidence is region heuristic, not biometric identity confidence.
    overall_conf = round(primary.confidence, 3) if primary else 0.0
    note = (
        "General thermal-region detection from real AMG8833 readings; not human identification. "
        "Shape is approximate due to 8x8 sensor resolution."
    )
    if detected and primary and primary.pixels < 3:
        note += " Region is small/uncertain."

    return ThermalAnalysis(
        person_detected=detected,
        detection_type="thermal_object" if detected else "none",
        confidence=overall_conf if detected else 0.0,
        hot_pixels=hot_pixels_total,
        threshold_c=round(abs_threshold, 2),
        min_c=round(min_c, 2),
        max_c=round(max_c, 2),
        avg_c=round(avg_c, 2),
        warmest_centroid=primary.centroid if primary else None,
        regions=[r.to_dict() for r in regions],
        region_count=region_count,
        background_ready=bg_ready,
        note=note,
    )


def frame_to_heatmap_values(frame: ThermalFrame) -> list[list[float | None]]:
    """Return 2D [height][width] temperature grid for visualization.

    Invalid/non-finite/out-of-range readings are returned as None so the
    frontend can render them explicitly without corrupting valid data.
    """
    grid: list[list[float | None]] = []
    for y in range(frame.height):
        row: list[float | None] = []
        base = y * frame.width
        for x in range(frame.width):
            v = float(frame.pixels_c[base + x])
            if math.isfinite(v) and THERMAL_MIN_VALID_C <= v <= THERMAL_MAX_VALID_C:
                row.append(round(v, 2))
            else:
                row.append(None)
        grid.append(row)
    return grid
