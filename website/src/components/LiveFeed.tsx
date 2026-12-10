import { useAppStore } from '../stores/appStore';
import { Icon } from './Icon';
import { ThermalCanvas } from './ThermalCanvas';

type Heatmap = Array<Array<number | null>>;

/**
 * Dashboard Thermal Feed card.
 * Renders live AMG8833 thermal data from the backend WebSocket state.
 */
export function LiveFeed() {
  const setActiveTab = useAppStore((s) => s.setActiveTab);
  const wsConnected = useAppStore((s) => s.wsConnected);
  const thermal = useAppStore((s) => s.system?.thermal);
  const sensor = useAppStore((s) => s.system?.sensor);

  const heatmap = (thermal?.heatmap ?? thermal?.pixels) as Heatmap | null | undefined;
  const minC = typeof thermal?.min_c === 'number' ? thermal.min_c : undefined;
  const maxC = typeof thermal?.max_c === 'number' ? thermal.max_c : undefined;
  const avgC = typeof thermal?.avg_c === 'number' ? thermal.avg_c : undefined;
  const hasFrame = !!(heatmap && heatmap.length > 0 && (heatmap[0]?.length ?? 0) > 0 && minC != null && maxC != null);
  const stale = !!thermal?.stale;
  const resolution = String(thermal?.resolution || sensor?.resolution || '8x8');
  const totalPixels = (() => {
    const parts = resolution.toLowerCase().split('x').map((n) => Number(n));
    if (parts.length === 2 && parts.every((n) => Number.isFinite(n) && n > 0)) return parts[0] * parts[1];
    return 64;
  })();

  const sensorState = String(sensor?.state || (sensor?.connected ? 'connected' : 'disconnected')).toLowerCase();
  const sensorStatusLabel = !wsConnected
    ? 'Connecting'
    : sensorState === 'connected' && sensor?.connected
      ? (stale ? 'Disconnected (stale)' : 'Connected')
      : sensorState === 'initializing'
        ? 'Connecting'
        : 'Disconnected';

  const badgeLabel = !wsConnected ? 'Connecting' : hasFrame ? (stale ? 'Stale' : 'Connected') : sensorState === 'initializing' ? 'Connecting' : 'Disconnected';
  const badgeColor = badgeLabel === 'Connected' ? 'bg-green-400' : badgeLabel === 'Disconnected' ? 'bg-red-400' : 'bg-amber-400';

  const friendlySensorMessage = (() => {
    if (!wsConnected) return 'Connecting to AERIS backend...';
    if (sensor?.connected && hasFrame) return stale ? 'Stale frame (last valid sensor data)' : 'Live thermal feed';
    const err = String(sensor?.error || '').toLowerCase();
    if (sensorState === 'initializing') return 'Connecting to AMG8833 thermal camera...';
    if (err.includes('disabled')) return 'AMG8833 thermal camera is disabled';
    if (err.includes('unavailable') || err.includes('failed') || err.includes('i/o') || err.includes('errno')) return 'AMG8833 thermal camera unavailable';
    if (!sensor?.connected) return 'AMG8833 thermal camera disconnected';
    return 'Waiting for thermal data...';
  })();

  const statusMessage = hasFrame ? (stale ? 'Stale frame (last valid sensor data)' : 'Live thermal feed') : friendlySensorMessage;
  const ts = (thermal?.timestamp_iso as string | undefined) || (typeof thermal?.timestamp === 'number' ? new Date(thermal.timestamp * 1000).toLocaleString() : null);

  return (
    <div
      className="lg:col-span-4 panel-card !bg-white p-4 overflow-hidden relative group min-h-[300px] lg:min-h-0 flex flex-col"
      data-thermal-card="dashboard-livefeed"
      data-thermal-renderer="ThermalCanvas"
    >
      <div className="flex justify-between items-start gap-2 mb-3">
        <div>
          <h2 className="text-sm font-bold text-slate-800">THERMAL FEED (AMG8833)</h2>
        </div>
        <div className="flex items-center gap-2 bg-white/90 border border-slate-200 px-2 py-1 rounded text-xs text-slate-600 shadow-sm shrink-0">
          <span className={`w-1.5 h-1.5 rounded-full ${badgeColor}`} />
          <span>{badgeLabel}</span>
        </div>
      </div>

      <div className="flex-1 min-h-0 flex flex-col xl:flex-row items-stretch gap-3">
        <div className="flex items-center justify-center flex-1 min-h-[220px] min-w-0" data-thermal-mount="dashboard">
          {hasFrame ? (
            <div className="relative aspect-square h-full max-h-full max-w-full">
              <ThermalCanvas heatmap={heatmap} minC={minC} maxC={maxC} className="!h-full !w-full" />
              {stale && (
                <div className="absolute top-2 right-2 text-[10px] px-2 py-0.5 rounded bg-white/90 border border-amber-200 text-amber-700">
                  Stale
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center text-slate-400 px-6 text-center w-full h-full" data-thermal-mount="dashboard-empty">
              <div className="w-12 h-12 mb-4 rounded-full border-4 border-slate-200 border-t-aeris animate-spin" />
              <div className="font-semibold max-w-xs text-slate-600">{statusMessage}</div>
              <div className="text-[11px] text-slate-500 mt-2">Sensor: {sensorStatusLabel}</div>
            </div>
          )}
        </div>

        <div className="xl:w-[170px] shrink-0 min-w-0 flex flex-col justify-center gap-1.5 text-[10px] text-slate-700 md:hidden">
          <div className="flex items-center justify-between gap-2 mb-1">
            <span className="font-semibold text-slate-800 text-[10px] leading-tight">{statusMessage}</span>
            <button
              onClick={() => setActiveTab('livefeed')}
              className="bg-white hover:bg-slate-50 border border-slate-200 p-1 rounded transition-colors text-slate-600 shrink-0"
              aria-label="Open live feed"
              title="Open live feed"
            >
              <Icon name="corners-out" className="text-[11px]" />
            </button>
          </div>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1">
            <div className="flex justify-between gap-2 border-b border-slate-100 pb-0.5"><span className="text-slate-500">Min</span><span className="font-mono text-slate-800">{minC != null ? `${minC.toFixed(2)} °C` : 'N/A'}</span></div>
            <div className="flex justify-between gap-2 border-b border-slate-100 pb-0.5"><span className="text-slate-500">Max</span><span className="font-mono text-slate-800">{maxC != null ? `${maxC.toFixed(2)} °C` : 'N/A'}</span></div>
            <div className="flex justify-between gap-2 border-b border-slate-100 pb-0.5"><span className="text-slate-500">Avg</span><span className="font-mono text-slate-800">{avgC != null ? `${avgC.toFixed(2)} °C` : 'N/A'}</span></div>
            <div className="flex justify-between gap-2 border-b border-slate-100 pb-0.5"><span className="text-slate-500">Resolution</span><span className="font-mono text-slate-800">{resolution} / {totalPixels}px</span></div>
            <div className="flex justify-between gap-2 border-b border-slate-100 pb-0.5"><span className="text-slate-500">Sensor</span><span className={`font-medium ${sensorStatusLabel === 'Connected' ? 'text-green-700' : sensorStatusLabel === 'Connecting' ? 'text-amber-700' : 'text-red-700'}`}>{sensorStatusLabel}</span></div>
            <div className="flex justify-between gap-2"><span className="text-slate-500">Updated</span><span className="font-mono text-slate-800 text-right leading-tight">{ts || 'N/A'}</span></div>
          </div>
        </div>
      </div>
    </div>
  );
}
