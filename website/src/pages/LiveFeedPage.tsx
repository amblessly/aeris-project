import { useState } from 'react';
import { useAppStore } from '../stores/appStore';
import { ThermalCanvas } from '../components/ThermalCanvas';

type Heatmap = Array<Array<number | null>>;

export function LiveFeedPage() {
  const { system, wsConnected } = useAppStore();
  const [showDiagnostics, setShowDiagnostics] = useState(false);

  const thermal = system?.thermal;
  const sensor = system?.sensor;
  const heatmap = (thermal?.heatmap ?? thermal?.pixels) as Heatmap | null | undefined;
  const minC = typeof thermal?.min_c === 'number' ? thermal.min_c : undefined;
  const maxC = typeof thermal?.max_c === 'number' ? thermal.max_c : undefined;
  const avgC = typeof thermal?.avg_c === 'number' ? thermal.avg_c : undefined;
  const available = !!(heatmap && heatmap.length > 0 && (heatmap[0]?.length ?? 0) > 0 && minC != null && maxC != null);

  const rows = heatmap?.length ?? 0;
  const cols = heatmap?.[0]?.length ?? 0;
  const frame = thermal?.frame;
  const validPixels = typeof thermal?.valid_pixels === 'number' ? thermal.valid_pixels : (typeof frame?.valid_pixels === 'number' ? frame.valid_pixels : null);
  const invalidPixels = typeof thermal?.invalid_pixels === 'number' ? thermal.invalid_pixels : (typeof frame?.invalid_pixels === 'number' ? frame.invalid_pixels : null);
  const frameAgeS = typeof thermal?.frame_age_s === 'number' ? thermal.frame_age_s : (typeof frame?.age_s === 'number' ? frame.age_s : null);
  const stale = !!thermal?.stale;
  const sensorState = String(sensor?.state || (sensor?.connected ? 'connected' : 'disconnected')).toLowerCase();
  const sensorConnected = !!sensor?.connected && sensorState === 'connected';
  const sensorStatusLabel = !wsConnected ? 'Connecting' : sensorConnected ? (stale ? 'Disconnected (stale)' : 'Connected') : sensorState === 'initializing' ? 'Connecting' : 'Disconnected';
  const resolution = String(thermal?.resolution || sensor?.resolution || `${cols || 8}x${rows || 8}`);
  const totalPixels = (cols || frame?.width || 8) * (rows || frame?.height || 8);
  const tsText = typeof frame?.timestamp === 'number'
    ? new Date(frame.timestamp * 1000).toLocaleString()
    : (typeof thermal?.timestamp === 'number' ? new Date(thermal.timestamp * 1000).toLocaleString() : 'N/A');

  const frameStatus = !wsConnected
    ? 'Disconnected from backend'
    : sensorState === 'initializing'
      ? 'Connecting to sensor'
      : !sensor?.connected
        ? 'Sensor disconnected'
        : stale
          ? 'Stale (last valid frame)'
          : available
            ? 'Live'
            : 'Waiting for frame';

  return (
    <div className="h-full flex flex-col min-h-0">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base sm:text-lg font-bold text-slate-800 leading-tight">Live Thermal Feed (AMG8833)</h2>
        </div>
        <div className="flex items-center justify-between sm:justify-end gap-3 text-xs">
          <button
            type="button"
            onClick={() => setShowDiagnostics((v) => !v)}
            className="px-2.5 py-1.5 rounded border border-slate-300 text-slate-600 hover:bg-slate-100 whitespace-nowrap"
          >
            {showDiagnostics ? 'Hide diagnostics' : 'Diagnostics'}
          </button>
          <div className="flex items-center gap-2 min-w-0">
            <span className={`w-2 h-2 rounded-full shrink-0 ${sensorStatusLabel === 'Connected' ? 'bg-green-400' : sensorStatusLabel === 'Connecting' ? 'bg-amber-400 animate-pulse' : 'bg-red-400'}`} />
            <span className={`truncate ${sensorStatusLabel === 'Connected' ? 'text-aeris' : 'text-slate-500'}`}>
              {sensorStatusLabel}
            </span>
          </div>
        </div>
      </div>

      <div className="flex-1 min-h-0">
        <div className="panel-card !bg-white relative overflow-hidden p-3 sm:p-4 w-full h-full min-h-0">
          <div className="flex flex-col lg:flex-row gap-6 lg:gap-10 h-full min-h-0 items-center justify-center">
            <div className="order-2 lg:order-1 lg:w-[260px] xl:w-[300px] shrink-0 min-w-0">
              <div className="text-[12px]">
                <div className="text-[11px] uppercase tracking-wide text-slate-400 mb-3">Sensor Data</div>
                <div className="divide-y divide-slate-100">
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Min temp</span>
                    <span className="font-medium text-slate-800">{minC != null ? `${minC.toFixed(2)} °C` : 'N/A'}</span>
                  </div>
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Max temp</span>
                    <span className="font-medium text-slate-800">{maxC != null ? `${maxC.toFixed(2)} °C` : 'N/A'}</span>
                  </div>
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Avg temp</span>
                    <span className="font-medium text-slate-800">{avgC != null ? `${avgC.toFixed(2)} °C` : 'N/A'}</span>
                  </div>
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Resolution</span>
                    <span className="font-medium text-slate-800">{resolution} ({totalPixels}px)</span>
                  </div>
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Sensor</span>
                    <span className={`font-medium ${sensorStatusLabel === 'Connected' ? 'text-green-700' : sensorStatusLabel === 'Connecting' ? 'text-amber-700' : 'text-red-700'}`}>{sensorStatusLabel}</span>
                  </div>
                  <div className="flex items-baseline justify-between gap-4 py-2">
                    <span className="text-slate-500">Last reading</span>
                    <span className="font-medium text-slate-800 text-right">{tsText}</span>
                  </div>
                </div>
              </div>

              {showDiagnostics && (
                <div className="mt-3 text-[11px] text-slate-300 bg-slate-950/90 border border-slate-700 rounded p-2 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-x-4 gap-y-1">
                  <div><span className="text-slate-400">Renderer:</span> ThermalCanvas (bilinear 8x8→32x32, Ironbow)</div>
                  <div><span className="text-slate-400">Sensor:</span> AMG8833 (0x69)</div>
                  <div><span className="text-slate-400">Palette:</span> aeris-thermal-v3</div>
                  <div><span className="text-slate-400">Frame status:</span> {frameStatus}</div>
                  <div><span className="text-slate-400">Connection:</span> {sensorStatusLabel}</div>
                  <div><span className="text-slate-400">Dimensions:</span> {cols || frame?.width || '—'}x{rows || frame?.height || '—'}</div>
                  <div><span className="text-slate-400">Pixels:</span> {totalPixels || '—'}</div>
                  <div><span className="text-slate-400">Valid pixels:</span> {validPixels ?? '—'}</div>
                  <div><span className="text-slate-400">Invalid pixels:</span> {invalidPixels ?? '—'}</div>
                  <div><span className="text-slate-400">Frame age:</span> {frameAgeS != null ? `${frameAgeS.toFixed(2)} s` : '—'}</div>
                  <div><span className="text-slate-400">Frame ts:</span> {typeof frame?.timestamp === 'number' ? new Date(frame.timestamp * 1000).toLocaleTimeString() : '—'}</div>
                  <div><span className="text-slate-400">Frames read:</span> {typeof sensor?.frames_read === 'number' ? sensor.frames_read : '—'}</div>
                  <div><span className="text-slate-400">Driver:</span> {sensor?.driver || '—'}</div>
                  <div><span className="text-slate-400">Error:</span> <span className="break-all">{sensor?.error || 'None'}</span></div>
                </div>
              )}
            </div>

            <div className="order-1 lg:order-2 min-w-0 min-h-[260px] lg:min-h-0 flex items-center justify-center lg:h-full">
              {available ? (
                <div className="relative aspect-square h-full max-h-full max-w-full w-auto" style={{ maxHeight: '100%' }} data-thermal-mount="livefeed-page">
                  <ThermalCanvas heatmap={heatmap} minC={minC} maxC={maxC} className="!h-full !w-full" />
                  {stale && (
                    <div className="absolute top-2 right-2 text-[10px] px-2 py-0.5 rounded bg-white/90 border border-amber-200 text-amber-700">
                      Stale
                    </div>
                  )}
                </div>
              ) : (
                <div
                  className="aspect-square h-full max-h-full max-w-full flex flex-col items-center justify-center text-slate-400 p-8 text-center"
                  data-thermal-mount="livefeed-page-empty"
                >
                  <div className="w-14 h-14 sm:w-16 sm:h-16 mb-4 rounded-full border-4 border-slate-200 border-t-aeris animate-spin" />
                  <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-1">
                    {!wsConnected ? 'Connecting to backend...' : sensorState === 'initializing' ? 'Connecting to AMG8833...' : 'Waiting for AMG8833 data...'}
                  </h3>
                  <p className="text-sm text-slate-500 max-w-md">
                    {!wsConnected ? 'Connecting to AERIS backend...' : (sensor?.error || 'Waiting for real thermal sensor readings')}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
