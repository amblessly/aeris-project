import { useState } from 'react';
import { useAppStore } from '../stores/appStore';
import { ThermalCanvas } from '../components/ThermalCanvas';

type Heatmap = Array<Array<number | null>>;

export function LiveFeedPage() {
  const { system, wsConnected } = useAppStore();
  const [showDiagnostics, setShowDiagnostics] = useState(false);

  const thermal = system?.thermal;
  const sensor = system?.sensor;
  const heatmap = thermal?.heatmap as Heatmap | null | undefined;
  const minC = typeof thermal?.min_c === 'number' ? thermal.min_c : undefined;
  const maxC = typeof thermal?.max_c === 'number' ? thermal.max_c : undefined;
  const available = !!(heatmap && heatmap.length > 0 && (heatmap[0]?.length ?? 0) > 0 && minC != null && maxC != null);

  const rows = heatmap?.length ?? 0;
  const cols = heatmap?.[0]?.length ?? 0;
  const frame = thermal?.frame;
  const validPixels = typeof thermal?.valid_pixels === 'number' ? thermal.valid_pixels : (typeof frame?.valid_pixels === 'number' ? frame.valid_pixels : null);
  const invalidPixels = typeof thermal?.invalid_pixels === 'number' ? thermal.invalid_pixels : (typeof frame?.invalid_pixels === 'number' ? frame.invalid_pixels : null);
  const frameAgeS = typeof thermal?.frame_age_s === 'number' ? thermal.frame_age_s : (typeof frame?.age_s === 'number' ? frame.age_s : null);
  const stale = !!thermal?.stale;
  const frameStatus = !wsConnected
    ? 'Disconnected from backend'
    : !sensor?.connected
      ? (sensor?.state === 'initializing' ? 'Initializing sensor' : 'Sensor disconnected')
      : stale
        ? 'Stale (last valid frame)'
        : available
          ? 'Live'
          : 'Waiting for frame';

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-bold text-slate-800">Live Thermal Feed (MLX90640)</h2>
        <div className="flex items-center gap-3 text-xs">
          <button
            type="button"
            onClick={() => setShowDiagnostics((v) => !v)}
            className="px-2 py-1 rounded border border-slate-300 text-slate-600 hover:bg-slate-100"
          >
            {showDiagnostics ? 'Hide diagnostics' : 'Diagnostics'}
          </button>
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${sensor?.connected ? 'bg-green-400' : 'bg-amber-400 animate-pulse'}`} />
            <span className={sensor?.connected ? 'text-aeris' : 'text-slate-500'}>
              {!wsConnected ? 'Connecting...' : sensor?.connected ? 'Sensor connected' : 'Waiting for MLX90640'}
            </span>
          </div>
        </div>
      </div>

      <div className="flex-1 panel-card flex items-center justify-center bg-[#0d1b2a] relative overflow-hidden p-4">
        {available ? (
          <div className="w-full h-full max-w-5xl max-h-full flex flex-col items-center justify-center">
            <div className="relative w-full max-h-full" style={{ aspectRatio: '32 / 24' }}>
              <ThermalCanvas heatmap={heatmap} minC={minC} maxC={maxC} className="max-h-full" />
              {stale && (
                <div className="absolute top-2 right-2 text-[10px] px-2 py-0.5 rounded bg-black/55 text-amber-300">
                  Stale
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center text-slate-400 p-8 text-center w-full">
            <div className="w-16 h-16 mb-4 rounded-full border-4 border-slate-700 border-t-cyan-400 animate-spin" />
            <h3 className="text-lg font-medium text-slate-200 mb-1">Waiting for MLX90640...</h3>
            <p className="text-sm text-slate-500 max-w-md">
              {!wsConnected ? 'Connecting to AERIS backend...' : (sensor?.error || 'Waiting for thermal sensor data')}
            </p>
          </div>
        )}

        {showDiagnostics && (
          <div className="absolute bottom-3 left-3 right-3 text-[11px] text-slate-300 bg-slate-950/85 border border-slate-700 rounded p-2 grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-1 backdrop-blur-sm">
            <div><span className="text-slate-400">Renderer:</span> ThermalCanvas</div>
            <div><span className="text-slate-400">Canvas:</span> {document.querySelector('[data-thermal-canvas="true"]') ? 'Detected' : 'Not detected'}</div>
            <div><span className="text-slate-400">Palette:</span> aeris-v2-purple-green-yellow</div>
            <div><span className="text-slate-400">Frame status:</span> {frameStatus}</div>
            <div><span className="text-slate-400">Sensor:</span> {sensor?.connected ? 'Connected' : (sensor?.state || 'Unknown')}</div>
            <div><span className="text-slate-400">Dimensions:</span> {cols || frame?.width || '—'}x{rows || frame?.height || '—'}</div>
            <div><span className="text-slate-400">Pixels:</span> {(cols || frame?.width || 0) * (rows || frame?.height || 0) || '—'}</div>
            <div><span className="text-slate-400">Valid pixels:</span> {validPixels ?? '—'}</div>
            <div><span className="text-slate-400">Invalid pixels:</span> {invalidPixels ?? '—'}</div>
            <div><span className="text-slate-400">Frame age:</span> {frameAgeS != null ? `${frameAgeS.toFixed(2)} s` : '—'}</div>
            <div><span className="text-slate-400">Frame ts:</span> {typeof frame?.timestamp === 'number' ? new Date(frame.timestamp * 1000).toLocaleTimeString() : '—'}</div>
            <div><span className="text-slate-400">Frames read:</span> {typeof sensor?.frames_read === 'number' ? sensor.frames_read : '—'}</div>
            <div><span className="text-slate-400">Driver:</span> {sensor?.driver || '—'}</div>
            <div className="md:col-span-2"><span className="text-slate-400">Error:</span> <span className="break-all">{sensor?.error || 'None'}</span></div>
          </div>
        )}
      </div>
    </div>
  );
}
