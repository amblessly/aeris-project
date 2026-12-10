import { useEffect } from 'react';
import { useAppStore } from '../stores/appStore';
import { Icon, IconFill } from './Icon';

export function SurvivorModal() {
  const { detectionAlert, dismissDetectionAlert, setActiveTab } = useAppStore();

  useEffect(() => {
    if (!detectionAlert) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') dismissDetectionAlert();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [detectionAlert, dismissDetectionAlert]);

  if (!detectionAlert) return null;

  const handleViewThermalFeed = () => {
    dismissDetectionAlert();
    setActiveTab('livefeed');
  };

  const confidence = Number(detectionAlert.confidence || 0);
  const timeLabel = detectionAlert.timestamp || 'Just now';

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Human Detection Alert"
    >
      <button
        className="absolute inset-0 bg-slate-900/40"
        aria-label="Dismiss notification"
        onClick={dismissDetectionAlert}
      />
      <div className="relative w-full max-w-md bg-white rounded-lg shadow-lg border border-slate-200 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 flex items-start gap-3">
          <div className="w-10 h-10 rounded-full bg-red-100 text-danger flex items-center justify-center shrink-0">
            <IconFill name="warning-circle" className="text-2xl" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[10px] font-bold text-danger uppercase tracking-[0.12em] mb-1">
                  Human Detection Alert
                </p>
                <h2 className="text-base font-bold text-slate-800 leading-tight">
                  Possible human presence detected
                </h2>
              </div>
              <button
                onClick={dismissDetectionAlert}
                className="p-1 -mr-1 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
                aria-label="Close alert"
              >
                <Icon name="x" className="text-lg" />
              </button>
            </div>
          </div>
        </div>

        <div className="px-5 py-4">
          <p className="text-sm text-slate-600 leading-relaxed">
            A possible human presence has been detected. Please review the thermal feed and verify the detection.
          </p>

          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <Icon name="info" className="text-slate-400" />
              <span className="font-medium text-slate-600">{timeLabel}</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Icon name="thermometer" className="text-slate-400" />
              <span>Thermal source: AMG8833</span>
            </span>
            {confidence > 0 && (
              <span className="inline-flex items-center gap-1.5">
                <Icon name="crosshair" className="text-slate-400" />
                <span>Confidence: <span className="font-semibold text-slate-700">{confidence.toFixed(1)}%</span></span>
              </span>
            )}
          </div>
        </div>

        <div className="px-5 py-4 bg-slate-50 border-t border-slate-100 flex flex-col-reverse sm:flex-row sm:justify-end gap-2">
          <button
            onClick={dismissDetectionAlert}
            className="inline-flex items-center justify-center px-4 py-2 rounded-lg border border-slate-200 bg-white text-sm font-semibold text-slate-700 hover:bg-slate-100 transition-colors"
          >
            Dismiss
          </button>
          <button
            onClick={handleViewThermalFeed}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-aeris text-white text-sm font-semibold hover:bg-aeris/90 transition-colors"
          >
            <IconFill name="video-camera" className="text-base" />
            View Thermal Feed
          </button>
        </div>
      </div>
    </div>
  );
}
