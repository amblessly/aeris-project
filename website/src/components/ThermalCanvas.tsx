import { useEffect, useRef } from 'react';

type Heatmap = Array<Array<number | null>>;

type RGB = [number, number, number];

const SENSOR_W = 32;
const SENSOR_H = 24;
const SENSOR_PIXELS = SENSOR_W * SENSOR_H;

// Requested reference palette: continuous purple-blue-green-yellow thermal gradient.
const THERMAL_GRADIENT: Array<{ t: number; c: RGB }> = [
  { t: 0.0, c: [0x30, 0x14, 0x5f] }, // deep purple
  { t: 0.22, c: [0x35, 0x4f, 0xa5] }, // blue
  { t: 0.42, c: [0x26, 0x8f, 0xa5] }, // cyan
  { t: 0.62, c: [0x39, 0xc9, 0x6b] }, // green
  { t: 0.82, c: [0xb5, 0xe8, 0x4b] }, // yellow-green
  { t: 1.0, c: [0xf4, 0xe6, 0x4a] }, // yellow
];

const INVALID_COLOR: RGB = [0x18, 0x0d, 0x2d];

function clamp01(v: number) {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

function lerp(a: number, b: number, t: number) {
  return a + (b - a) * t;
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

function sampleBilinear(values: Array<number | null>, cols: number, rows: number, gx: number, gy: number): number | null {
  const x0 = Math.floor(gx);
  const y0 = Math.floor(gy);
  const x1 = Math.min(cols - 1, x0 + 1);
  const y1 = Math.min(rows - 1, y0 + 1);
  const tx = gx - x0;
  const ty = gy - y0;

  const i00 = y0 * cols + x0;
  const i10 = y0 * cols + x1;
  const i01 = y1 * cols + x0;
  const i11 = y1 * cols + x1;
  const v00 = values[i00];
  const v10 = values[i10];
  const v01 = values[i01];
  const v11 = values[i11];

  // If all four corners are invalid, no data at this location.
  if (v00 == null && v10 == null && v01 == null && v11 == null) return null;

  // Bilinear interpolation over valid corners only, with bilinear weight renormalization.
  let sum = 0;
  let weight = 0;
  const corners: Array<[number | null, number]> = [
    [v00, (1 - tx) * (1 - ty)],
    [v10, tx * (1 - ty)],
    [v01, (1 - tx) * ty],
    [v11, tx * ty],
  ];
  for (const [v, w] of corners) {
    if (v != null && w > 0) {
      sum += v * w;
      weight += w;
    }
  }
  return weight > 0 ? sum / weight : null;
}

function drawThermalCanvas(canvas: HTMLCanvasElement, heatmap: Heatmap, minC: number, maxC: number) {
  const { values, rows, cols, valid } = flattenHeatmap(heatmap);
  if (!rows || !cols) return;

  // Data validation: MLX90640 should be 32x24 (768). Render actual data as-is; do not fabricate.
  if (rows !== SENSOR_H || cols !== SENSOR_W || rows * cols !== SENSOR_PIXELS) {
    console.warn(`[ThermalCanvas] Unexpected heatmap dimensions: ${cols}x${rows} (expected ${SENSOR_W}x${SENSOR_H})`);
  }
  if (valid === 0) {
    console.warn('[ThermalCanvas] Heatmap has no valid numeric readings');
  }

  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const w = Math.max(1, canvas.width);
  const h = Math.max(1, canvas.height);

  // Render at a reasonable internal resolution for smooth gradients, then scale to canvas.
  // This keeps the image continuous with no pixel borders/grid lines.
  const targetW = Math.max(320, Math.min(640, w));
  const targetH = Math.max(240, Math.min(480, h));
  const img = ctx.createImageData(targetW, targetH);
  const d = img.data;
  const range = maxC - minC;
  const safeRange = Number.isFinite(range) && range > 0 ? range : 0;

  for (let y = 0; y < targetH; y++) {
    const gy = rows === 1 ? 0 : (y / (targetH - 1)) * (rows - 1);
    for (let x = 0; x < targetW; x++) {
      const gx = cols === 1 ? 0 : (x / (targetW - 1)) * (cols - 1);
      const sample = sampleBilinear(values, cols, rows, gx, gy);
      const i = (y * targetW + x) * 4;
      if (sample == null || !Number.isFinite(sample)) {
        d[i] = INVALID_COLOR[0];
        d[i + 1] = INVALID_COLOR[1];
        d[i + 2] = INVALID_COLOR[2];
        d[i + 3] = 255;
        continue;
      }
      const t = safeRange > 0 ? (sample - minC) / safeRange : 0.5;
      const [r, g, b] = thermalColor(t);
      d[i] = r;
      d[i + 1] = g;
      d[i + 2] = b;
      d[i + 3] = 255;
    }
  }

  // Draw the interpolated thermal image as a single continuous surface.
  const off = document.createElement('canvas');
  off.width = targetW;
  off.height = targetH;
  const offCtx = off.getContext('2d');
  if (!offCtx) return;
  offCtx.putImageData(img, 0, 0);

  ctx.clearRect(0, 0, w, h);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(off, 0, 0, w, h);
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
  const lastDrawRef = useRef<number | null>(null);

  const available = !!(heatmap && heatmap.length > 0 && (heatmap[0]?.length ?? 0) > 0 && minC != null && maxC != null);
  const dataRef = useRef({ heatmap, minC, maxC, available });
  dataRef.current = { heatmap, minC, maxC, available };

  const rows = heatmap?.length ?? 0;
  const cols = heatmap?.[0]?.length ?? 0;
  const validPixels = heatmap ? heatmap.reduce((acc, row) => acc + row.reduce((a, v) => a + (v != null && Number.isFinite(v) ? 1 : 0), 0), 0) : 0;
  const showDebug = debug ?? isThermalDebugEnabled();

  useEffect(() => {
    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;

    const draw = () => {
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
        drawThermalCanvas(canvas, d.heatmap, d.minC, d.maxC);
        lastDrawRef.current = Date.now();
      } else {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          ctx.fillStyle = '#14082d';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
        }
      }
    };

    draw();
    const ro = new ResizeObserver(() => draw());
    ro.observe(wrap);
    window.addEventListener('resize', draw);
    return () => {
      ro.disconnect();
      window.removeEventListener('resize', draw);
    };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (available && heatmap && minC != null && maxC != null) {
      drawThermalCanvas(canvas, heatmap, minC, maxC);
      lastDrawRef.current = Date.now();
      if (showDebug) {
        console.info('[ThermalCanvas] draw', { rows, cols, validPixels, minC, maxC, palette: 'aeris-v2-purple-green-yellow' });
      }
    } else {
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#14082d';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
    }
  }, [available, heatmap, minC, maxC, rows, cols, validPixels, showDebug]);

  return (
    <div
      ref={wrapRef}
      className={`relative w-full ${className}`}
      style={{ aspectRatio: '32 / 24' }}
      data-thermal-renderer="ThermalCanvas"
      data-thermal-palette="aeris-v2-purple-green-yellow"
    >
      <canvas
        ref={canvasRef}
        className="block w-full h-full"
        style={{ width: '100%', height: '100%', borderRadius: '8px', background: '#14082d' }}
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
          <div><strong style={{ color: '#f8fafc' }}>Renderer:</strong> ThermalCanvas</div>
          <div><strong style={{ color: '#f8fafc' }}>Canvas:</strong> {canvasRef.current ? `${canvasRef.current.width}x${canvasRef.current.height}px` : 'pending'}</div>
          <div><strong style={{ color: '#f8fafc' }}>Frame:</strong> {cols}x{rows} ({validPixels} valid)</div>
          <div><strong style={{ color: '#f8fafc' }}>Updated:</strong> {lastDrawRef.current ? new Date(lastDrawRef.current).toLocaleTimeString() : '—'}</div>
          <div><strong style={{ color: '#f8fafc' }}>Palette:</strong> aeris-v2-purple-green-yellow</div>
        </div>
      )}
    </div>
  );
}
