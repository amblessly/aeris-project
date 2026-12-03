import { useAppStore } from '../stores/appStore';
import { Icon } from './Icon';
import { ThermalCanvas } from './ThermalCanvas';

type Heatmap = Array<Array<number | null>>;

/**
 * Dashboard Thermal Feed card.
 * Uses the same ThermalCanvas renderer and mount structure as LiveFeedPage
 * so both views produce identical thermal visualization.
 */
export function LiveFeed() {
  const setActiveTab = useAppStore((s) => s.setActiveTab);
  const wsConnected = useAppStore((s) => s.wsConnected);
  const thermal = useAppStore((s) => s.system?.thermal);
  const sensor = useAppStore((s) => s.system?.sensor);

  const heatmap = thermal?.heatmap as Heatmap | null | undefined;
  const minC = typeof thermal?.min_c === 'number' ? thermal.min_c : undefined;
  const maxC = typeof thermal?.max_c === 'number' ? thermal.max_c : undefined;
  const hasFrame = !!(heatmap && heatmap.length > 0 && (heatmap[0]?.length ?? 0) > 0 && minC != null && maxC != null);
  const stale = !!thermal?.stale;

  const statusMessage = !wsConnected
    ? 'Connecting to AERIS backend...'
    : hasFrame
      ? (stale ? 'Stale frame (last valid sensor data)' : 'Live thermal feed')
      : (sensor?.error || 'Waiting for MLX90640...');

  const badgeLabel = !wsConnected ? 'Connecting' : hasFrame ? (stale ? 'Stale' : 'Connected') : 'Waiting';
  const badgeColor = hasFrame && wsConnected && !stale ? 'bg-green-400' : 'bg-amber-400';

  return (
    <div
      className="lg:col-span-4 panel-card !bg-[#0d1b2a] p-0 overflow-hidden relative group min-h-[300px] lg:min-h-0"
      data-thermal-card="dashboard-livefeed"
      data-thermal-renderer="ThermalCanvas"
    >
      <div className="absolute top-4 left-4 right-4 flex justify-between items-start z-10">
        <h2 className="text-sm font-bold text-slate-100">THERMAL FEED (MLX90640)</h2>
        <div className="flex items-center gap-2 bg-slate-950/70 border border-slate-700 backdrop-blur-sm px-2 py-1 rounded text-xs text-slate-200">
          <span className={`w-1.5 h-1.5 rounded-full ${badgeColor}`} />
          <span>{badgeLabel}</span>
        </div>
      </div>

      <div className="absolute inset-0 flex items-center justify-center p-4 pt-14 pb-12">
        {hasFrame ? (
          <div className="w-full h-full max-w-full max-h-full flex flex-col items-center justify-center" data-thermal-mount="dashboard">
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
          <div className="flex flex-col items-center justify-center text-slate-400 px-6 text-center" data-thermal-mount="dashboard-empty">
            <div className="w-12 h-12 mb-4 rounded-full border-4 border-slate-700 border-t-cyan-400 animate-spin" />
            <div className="font-semibold max-w-xs text-slate-200">{statusMessage}</div>
          </div>
        )}
      </div>

      <div className="absolute bottom-3 left-4 right-4 flex justify-between items-center z-10 text-slate-300 text-xs">
        <div className="bg-slate-950/60 border border-slate-700 backdrop-blur px-2 py-1 rounded">
          {statusMessage}
        </div>
        <button
          onClick={() => setActiveTab('livefeed')}
          className="bg-slate-950/60 hover:bg-slate-800 border border-slate-700 backdrop-blur p-2 rounded transition-colors text-slate-200"
          aria-label="Open live feed"
        >
          <Icon name="corners-out" className="text-lg" />
        </button>
      </div>
    </div>
  );
}
