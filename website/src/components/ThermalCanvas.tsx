import { useEffect, useRef } from 'react';

type Heatmap = Array<Array<number | null>>;

type RGB = [number, number, number];

// Ironbow-inspired thermal LUT (cold -> hot): near-black/purple -> red -> orange -> yellow -> white.
const THERMAL_GRADIENT: ReadonlyArray<{ t: number; c: RGB }> = [
  { t: 0.00, c: [0, 0, 4] },       // near-black
  { t: 0.10, c: [20, 0, 40] },     // deep purple
  { t: 0.22, c: [60, 0, 90] },     // dark purple
  { t: 0.38, c: [140, 10, 70] },   // magenta/red-purple
  { t: 0.52, c: [210, 40, 20] },   // red
  { t: 0.66, c: [255, 120, 0] },   // orange
  { t: 0.82, c: [255, 225, 40] },  // bright yellow
  { t: 1.00, c: [255, 255, 255] }, // white (hottest)
];

const INVALID_COLOR: RGB = [20, 24, 32];
const OUT_W = 32; // interpolated output resolution (from 8x8 sensor)
const OUT_H = 32;
const RANGE_MIN_SPAN_C = 5; // minimum display span to avoid noise exaggeration
const RANGE_SMOOTH_ALPHA = 0.15; // slow adaptation to prevent sudden color jumps

function clamp01(v: number) {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

function lerp(a: number, b: number, t: number) {
  return a + (b - a) * t;
}

function clamp(v: number, lo: number, hi: number) {
  return v < lo ? lo : v > hi ? hi : v;
}

function thermalColor(t: number): RGB {
  const x = clamp01(t);
  for (let i = 0; i < THERMAL_GRADIENT.length - 1; i++) {
    const a = THERMAL_GRADIENT[i];
    const b = THERMAL_GRADIENT[i + 1];
    if (x >= a.t && x <= b.t) {
      const p = (x - a.t) / (b.t - a.t || 1);
      return [
        Math.round(lerp(a.c[0], b.c[0], p)),
        Math.round(lerp(a.c[1], b.c[1], p)),
        Math.round(lerp(a.c[2], b.c[2], p)),
      ];
    }
  }
  return THERMAL_GRADIENT[THERMAL_GRADIENT.length - 1].c;
}

function bilinear(values: Array<number | null>, cols: number, rows: number, x: number, y: number): number | null {
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const x1 = Math.min(cols - 1, x0 + 1);
  const y1 = Math.min(rows - 1, y0 + 1);
  const tx = x - x0;
  const ty = y - y0;
  const v00 = values[y0 * cols + x0];
  const v10 = values[y0 * cols + x1];
  const v01 = values[y1 * cols + x0];
  const v11 = values[y1 * cols + x1];
  if (v00 == null || v10 == null || v01 == null || v11 == null) {
    // Fallback: nearest valid sample
    let best: number | null = null;
    let bestDist = Number.POSITIVE_INFINITY;
    for (const [cx, cy] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]] as const) {
      const vv = values[cy * cols + cx];
      if (vv == null) continue;
      const dx = x - cx;
      const dy = y - cy;
      const d = dx * dx + dy * dy;
      if (d < bestDist) { bestDist = d; best = vv; }
    }
    return best;
  }
  return lerp(lerp(v00, v10, tx), lerp(v01, v11, tx), ty);
}

function flattenHeatmap(heatmap: Heatmap): { values: Array<number | null>; rows: number; cols: number; valid: number } {
  const rows = heatmap.length;
  const cols = heatmap[0]?.length ?? 0;
  const values: Array<number | null> = new Array(rows * cols);
  let valid = 0;
  for (let y = 0; y < rows; y++) {
    const row = heatmap[y];
    for (let x = 0; x < cols; x++) {
      const v = row?.[x];
      if (v != null && Number.isFinite(v)) {
        values[y * cols + x] = v;
        valid++;
      } else {
        values[y * cols + x] = null;
      }
    }
  }
  return { values, rows, cols, valid };
}

function smoothValues(
  values: Array<number | null>,
  prev: { values: Array<number | null>; rows: number; cols: number } | null,
  rows: number,
  cols: number,
): Array<number | null> {
  // Light temporal filter for display only (reduces AMG8833 quantization flicker).
  // Alpha favors new frame to keep movement responsive.
  const alpha = 0.6;
  const out: Array<number | null> = new Array(values.length);
  const canUsePrev = prev && prev.rows === rows && prev.cols === cols && prev.values.length === values.length;
  for (let i = 0; i < values.length; i++) {
    const v = values[i];
    const pv = canUsePrev ? prev!.values[i] : null;
    if (v == null) { out[i] = pv; continue; }
    if (pv == null) { out[i] = v; continue; }
    out[i] = pv + (v - pv) * alpha;
  }
  return out;
}

function stableRange(
  minC: number,
  maxC: number,
  avgC: number,
  prev: { dMin: number; dMax: number } | null,
): { dMin: number; dMax: number } {
  // Center display range on frame average so a uniform scene maps to a stable
  // mid-range color. Use a minimum span to avoid exaggerating small noise.
  // Smooth range over time to prevent sudden per-frame color jumps.
  const actualRange = maxC - minC;
  const span = Math.max(Number.isFinite(actualRange) ? actualRange : RANGE_MIN_SPAN_C, RANGE_MIN_SPAN_C);
  const center = Number.isFinite(avgC) ? avgC : (minC + maxC) / 2;
  let dMin = center - span / 2;
  let dMax = center + span / 2;

  if (prev && Number.isFinite(prev.dMin) && Number.isFinite(prev.dMax)) {
    dMin = prev.dMin + (dMin - prev.dMin) * RANGE_SMOOTH_ALPHA;
    dMax = prev.dMax + (dMax - prev.dMax) * RANGE_SMOOTH_ALPHA;
    // Ensure minimum span is preserved after smoothing.
    const curSpan = dMax - dMin;
    if (curSpan < RANGE_MIN_SPAN_C) {
      const mid = (dMin + dMax) / 2;
      dMin = mid - RANGE_MIN_SPAN_C / 2;
      dMax = mid + RANGE_MIN_SPAN_C / 2;
    }
  }
  return { dMin, dMax };
}

function drawThermalCanvas(
  canvas: HTMLCanvasElement,
  heatmap: Heatmap,
  minC: number,
  maxC: number,
  scratch: { c: HTMLCanvasElement | null; w: number; h: number },
  smoothRef: { values: Array<number | null>; rows: number; cols: number } | null,
  rangeRef: { dMin: number; dMax: number } | null,
): { smooth: { values: Array<number | null>; rows: number; cols: number } | null; range: { dMin: number; dMax: number } | null } {
  const { values: rawValues, rows, cols, valid } = flattenHeatmap(heatmap);
  if (!rows || !cols || valid === 0) return { smooth: smoothRef, range: rangeRef };

  // Display-only temporal smoothing; original readings/stats remain unchanged.
  const values = smoothValues(rawValues, smoothRef, rows, cols);
  const avgC = (() => {
    let sum = 0; let n = 0;
    for (const v of rawValues) { if (v != null && Number.isFinite(v)) { sum += v; n++; } }
    return n > 0 ? sum / n : (minC + maxC) / 2;
  })();

  // Stable, slowly adapting contrast mapping (prevents sudden per-frame color jumps).
  const rangeState = stableRange(minC, maxC, avgC, rangeRef); 
  const { dMin, dMax } = rangeState;
  const range = dMax - dMin;
  const safeRange = Number.isFinite(range) && range > 0 ? range : 0;
  const outW = OUT_W;
  const outH = OUT_H;

  let off = scratch.c;
  if (!off) {
    off = document.createElement('canvas');
    scratch.c = off;
  }
  if (scratch.w !== outW || scratch.h !== outH) {
    off.width = outW;
    off.height = outH;
    scratch.w = outW;
    scratch.h = outH;
  }

  const offCtx = off.getContext('2d');
  if (!offCtx) return;
  const img = offCtx.createImageData(outW, outH);
  const d = img.data;

  for (let y = 0; y < outH; y++) {
    // Map output pixel center into source sensor coordinate space (preserves spatial positions).
    const sy = ((y + 0.5) * rows) / outH - 0.5;
    const syClamped = clamp(sy, 0, rows - 1);
    for (let x = 0; x < outW; x++) {
      const sx = ((x + 0.5) * cols) / outW - 0.5;
      const sxClamped = clamp(sx, 0, cols - 1);
      const sample = bilinear(values, cols, rows, sxClamped, syClamped);
      const i = (y * outW + x) * 4;
      if (sample == null || !Number.isFinite(sample)) {
        d[i] = INVALID_COLOR[0]; d[i + 1] = INVALID_COLOR[1]; d[i + 2] = INVALID_COLOR[2]; d[i + 3] = 255;
        continue;
      }
      const t = safeRange > 0 ? (sample - minC) / safeRange : 0.5;
      const [r, g, b] = thermalColor(t);
      d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = 255;
    }
  }

  offCtx.putImageData(img, 0, 0);

  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  // Draw the 32x32 interpolated grid as crisp small pixels (no extra blur/CSS blur).
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(off, 0, 0, canvas.width, canvas.height);

  return { smooth: { values, rows, cols }, range: rangeState };
}

interface ThermalCanvasProps {
  heatmap: Heatmap | null | undefined;
  minC?: number;
  maxC?: number;
  className?: string;
  debug?: boolean;
}

function isThermalDebugEnabled() {
  try {
    if (import.meta.env.DEV) return true;
    if (typeof window === 'undefined') return false;
    const p = new URLSearchParams(window.location.search);
    return p.get('thermalDebug') === '1' || window.localStorage.getItem('aeris:thermalDebug') === '1';
  } catch {
    return false;
  }
}

export function ThermalCanvas({ heatmap, minC, maxC, className = '', debug }: ThermalCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const scratchRef = useRef<{ c: HTMLCanvasElement | null; w: number; h: number }>({ c: null, w: 0, h: 0 });
  const smoothRef = useRef<{ values: Array<number | null>; rows: number; cols: number } | null>(null);
  const rangeRef = useRef<{ dMin: number; dMax: number } | null>(null);
  const lastDrawRef = useRef<number>(0);
  const rafRef = useRef<number | null>(null);

  const rows = heatmap?.length ?? 0;
  const cols = heatmap?.[0]?.length ?? 0;
  const available = rows > 0 && cols > 0 && minC != null && maxC != null;
  const showDebug = debug ?? isThermalDebugEnabled();

  const dataRef = useRef({ heatmap, minC, maxC, available });
  dataRef.current = { heatmap, minC, maxC, available };

  useEffect(() => {
    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;

    const doDraw = () => {
      rafRef.current = null;
      const rect = wrap.getBoundingClientRect();
      const dpr = Math.max(1, Math.min(window.devicePixelRatio || 1, 2));
      const width = Math.max(1, Math.floor(rect.width * dpr));
      const height = Math.max(1, Math.floor(rect.height * dpr));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
      const d = dataRef.current;
      if (d.available && d.heatmap && d.minC != null && d.maxC != null) {
        const res = drawThermalCanvas(canvas, d.heatmap, d.minC, d.maxC, scratchRef.current, smoothRef.current, rangeRef.current);
        smoothRef.current = res.smooth;
        rangeRef.current = res.range;
        lastDrawRef.current = Date.now();
      } else {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
        }
      }
    };

    const schedule = () => {
      if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
      rafRef.current = requestAnimationFrame(doDraw);
    };

    schedule();
    const ro = new ResizeObserver(() => schedule());
    ro.observe(wrap);
    window.addEventListener('resize', schedule);
    return () => {
      ro.disconnect();
      window.removeEventListener('resize', schedule);
      if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null;
      if (available && heatmap && minC != null && maxC != null) {
        const res = drawThermalCanvas(canvas, heatmap, minC, maxC, scratchRef.current, smoothRef.current, rangeRef.current);
        smoothRef.current = res.smooth;
        rangeRef.current = res.range;
        lastDrawRef.current = Date.now();
      } else {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
        }
      }
    });
    return () => {
      if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    };
  }, [available, heatmap, minC, maxC, rows, cols]);

  return (
    <div
      ref={wrapRef}
      className={`relative w-full ${className}`}
      style={{ aspectRatio: '1 / 1' }}
      data-thermal-renderer="ThermalCanvas-bilinear"
      data-thermal-palette="ironbow"
    >
      <canvas
        ref={canvasRef}
        className="block w-full h-full"
        style={{ width: '100%', height: '100%', borderRadius: '8px', background: '#ffffff', imageRendering: 'pixelated' }}
        aria-label="Live thermal visualization"
        data-thermal-canvas="true"
      />
      {showDebug && (
        <div
          style={{
            position: 'absolute', top: 6, left: 6, zIndex: 20,
            background: 'rgba(2,6,23,0.78)', color: '#cbd5e1', fontSize: 10, lineHeight: 1.35,
            padding: '6px 8px', borderRadius: 6, border: '1px solid rgba(148,163,184,0.35)', pointerEvents: 'none',
            maxWidth: 'calc(100% - 12px)',
          }}
        >
          <div><strong style={{ color: '#f8fafc' }}>Renderer:</strong> ThermalCanvas (bilinear, Ironbow)</div>
          <div><strong style={{ color: '#f8fafc' }}>Canvas:</strong> {canvasRef.current ? `${canvasRef.current.width}x${canvasRef.current.height}px` : 'pending'}</div>
          <div><strong style={{ color: '#f8fafc' }}>Source:</strong> {cols}x{rows} (real sensor)</div>
          <div><strong style={{ color: '#f8fafc' }}>Interpolated:</strong> {OUT_W}x{OUT_H}</div>
          <div><strong style={{ color: '#f8fafc' }}>Updated:</strong> {lastDrawRef.current ? new Date(lastDrawRef.current).toLocaleTimeString() : '—'}</div>
          <div><strong style={{ color: '#f8fafc' }}>Palette:</strong> Ironbow</div>
        </div>
      )}
    </div>
  );
}
