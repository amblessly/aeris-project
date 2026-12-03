import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { UAVTelemetry, CommLinks, SurvivorDetection, Mission } from '../types';

export interface Settings {
  comm: {
    wifiSSID: string;
    wifiBandwidth: number;
    loraFrequency: number;
    loraSpreadingFactor: number;
    videoBitrate: number;
    autoReconnect: boolean;
  };
  mission: {
    autoAcknowledge: boolean;
    minConfidence: number;
    detectionCooldown: number;
    homeLat: number;
    homeLng: number;
    geofenceRadius: number;
  };
  alerts: {
    lowBatteryThreshold: number;
    lowSignalThreshold: number;
    maxAltitude: number;
    soundAlerts: boolean;
    popupsEnabled: boolean;
  };
}

export interface SystemState {
  timestamp?: number;
  device?: any;
  network?: any;
  wifi?: any;
  sensor?: any;
  thermal?: any;
  detection?: any;
  lora?: any;
  host?: any;
  recent_detections?: any[];
}

interface AppState {
  activeTab: 'dashboard' | 'livefeed' | 'detections' | 'map' | 'settings';
  sidebarOpen: boolean;
  modalOpen: boolean;
  alertAcknowledged: boolean;
  missionTimeSeconds: number;

  wsConnected: boolean;
  system: SystemState | null;

  uav: UAVTelemetry;
  survivor: { lat: number | null; lng: number | null };
  home: { lat: number; lng: number };

  link: CommLinks;

  detections: SurvivorDetection[];
  mission: Mission;

  environment: {
    temperature: number | null;
    condition: string;
  };

  settings: Settings;
  updateSettings: (section: keyof Settings, data: Partial<Settings[keyof Settings]>) => void;
  resetSettings: () => void;

  endMission: () => void;
  startMission: (name: string) => void;
  updateEnvironment: (data: Partial<{ temperature: number | null; condition: string }>) => void;

  setActiveTab: (tab: AppState['activeTab']) => void;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  setModalOpen: (open: boolean) => void;
  acknowledgeAlert: () => void;
  incrementMissionTime: () => void;
  updateUAV: (data: Partial<UAVTelemetry>) => void;
  updateLink: (type: 'wifi' | 'lora', data: Partial<CommLinks['wifi']>) => void;
  addDetection: (detection: SurvivorDetection) => void;
  upsertDetection: (detection: SurvivorDetection) => void;
  setWsConnected: (connected: boolean) => void;
  setSystemState: (state: SystemState | null) => void;
}

const defaultSettings: Settings = {
  comm: {
    wifiSSID: 'AERIS-AP',
    wifiBandwidth: 20,
    loraFrequency: 433,
    loraSpreadingFactor: 7,
    videoBitrate: 0,
    autoReconnect: true,
  },
  mission: {
    autoAcknowledge: false,
    minConfidence: 50,
    detectionCooldown: 10,
    homeLat: 0,
    homeLng: 0,
    geofenceRadius: 500,
  },
  alerts: {
    lowBatteryThreshold: 30,
    lowSignalThreshold: -120,
    maxAltitude: 150,
    soundAlerts: true,
    popupsEnabled: true,
  },
};

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === 'object' && !Array.isArray(v);
}

function isValidScalar(v: unknown): boolean {
  if (v === null || v === undefined) return false;
  if (typeof v === 'number') return Number.isFinite(v);
  if (typeof v === 'string') return v.trim().length > 0;
  if (typeof v === 'boolean') return true;
  return false;
}

function mergeTelemetry<T>(prev: T, incoming: unknown): T {
  if (incoming === null || incoming === undefined) return prev;
  if (Array.isArray(incoming)) {
    // Arrays are valid explicit updates (e.g. heatmap rows, recent_detections)
    return incoming as T;
  }
  if (isPlainObject(prev) && isPlainObject(incoming)) {
    const out: Record<string, unknown> = { ...prev };
    for (const [k, v] of Object.entries(incoming)) {
      const pv = (prev as Record<string, unknown>)[k];
      if (v === null || v === undefined) {
        // Keep previous valid value; do not overwrite with null/undefined
        if (pv !== undefined) out[k] = pv;
        continue;
      }
      if (Array.isArray(v)) {
        out[k] = mergeTelemetry(pv, v);
        continue;
      }
      if (isPlainObject(v)) {
        out[k] = mergeTelemetry(isPlainObject(pv) ? pv : {}, v);
        continue;
      }
      if (typeof v === 'number') {
        out[k] = Number.isFinite(v) ? v : pv;
        continue;
      }
      if (typeof v === 'string') {
        out[k] = v; // allow strings including status; UI decides display
        continue;
      }
      // booleans and other scalars
      out[k] = v;
    }
    return out as T;
  }
  if (isValidScalar(incoming) || typeof incoming === 'boolean') return incoming as T;
  // For other invalid/unknown, keep prev
  return prev;
}

function mapSystemToDetections(system: SystemState | null): SurvivorDetection[] {
  const events = system?.recent_detections || [];
  const mapped: SurvivorDetection[] = [];
  for (const ev of events) {
    if (!ev?.person_detected) continue;
    const ts = typeof ev.ts === 'number' ? new Date(ev.ts * 1000).toLocaleString() : String(ev.ts || '');
    mapped.push({
      id: String(ev.id ?? `DET-${ts}`),
      timestamp: ts,
      confidence: Math.round(Number(ev.confidence ?? 0) * 1000) / 10,
      lat: null,
      lng: null,
      altitude: null,
      distance: null,
      status: 'new',
      detection_type: ev.detection_type,
      thermal: {
        min_c: ev.min_c,
        max_c: ev.max_c,
        avg_c: ev.avg_c,
      },
      source: 'mlx90640',
    });
  }
  return mapped;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      activeTab: 'dashboard',
      sidebarOpen: false,
      modalOpen: false,
      alertAcknowledged: false,
      missionTimeSeconds: 0,

      wsConnected: false,
      system: null,

      uav: {
        altitude: null,
        speed: null,
        heading: null,
        battery: null,
        lat: null,
        lng: null,
      },
      survivor: {
        lat: null,
        lng: null,
      },
      home: {
        lat: 0,
        lng: 0,
      },

      link: {
        wifi: { latency: null, rssi: null, bitrate: null },
        lora: { latency: null, rssi: null, plr: null },
      },

      detections: [],

      mission: {
        id: 'local-mission',
        name: 'AERIS Local Monitoring',
        startedAt: '',
        status: 'active',
      },

      environment: {
        temperature: null,
        condition: 'Unavailable',
      },

      settings: defaultSettings,

      updateSettings: (section, data) =>
        set((s) => ({
          settings: {
            ...s.settings,
            [section]: { ...s.settings[section], ...data },
          },
        })),

      resetSettings: () => set({ settings: defaultSettings }),

      endMission: () => {
        const now = new Date();
        const endedAt = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        set((s) => ({
          mission: {
            ...s.mission,
            status: 'ended' as const,
            endedAt,
          },
        }));
      },

      startMission: (name: string) => {
        const now = new Date();
        const startedAt = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        set({
          mission: {
            id: `mission-${Date.now()}`,
            name,
            startedAt,
            status: 'active' as const,
          },
        });
      },

      setActiveTab: (tab) => set({ activeTab: tab, sidebarOpen: false }),
      toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setModalOpen: (open) => set({ modalOpen: open }),
      acknowledgeAlert: () => {
        set((s) => ({
          alertAcknowledged: true,
          detections: s.detections.map((d) =>
            d.status === 'new' ? { ...d, status: 'acknowledged' as const } : d
          ),
        }));
        setTimeout(() => {
          set({ modalOpen: false });
        }, 300);
      },
      incrementMissionTime: () => set((s) => ({ missionTimeSeconds: s.missionTimeSeconds + 1 })),

      updateUAV: (data) => set((s) => ({ uav: { ...s.uav, ...data } })),
      updateLink: (type, data) =>
        set((s) => ({ link: { ...s.link, [type]: { ...s.link[type], ...data } } })),
      addDetection: (detection) => set((s) => ({ detections: [detection, ...s.detections] })),
      upsertDetection: (detection) => set((s) => {
        const idx = s.detections.findIndex((d) => d.id === detection.id);
        if (idx >= 0) {
          const next = [...s.detections];
          next[idx] = { ...next[idx], ...detection };
          return { detections: next };
        }
        return { detections: [detection, ...s.detections].slice(0, 100) };
      }),
      updateEnvironment: (data) => set((s) => ({ environment: { ...s.environment, ...data } })),
      setWsConnected: (connected) => set({ wsConnected: connected }),
      setSystemState: (incoming) => set((s) => {
        if (!incoming) return {};
        const prev = s.system;
        const merged = (prev ? mergeTelemetry(prev, incoming) : incoming) as SystemState;

        // Preserve last valid thermal frame/heatmap to avoid UI resets on transient gaps
        const prevThermal: any = (prev as any)?.thermal;
        const nextThermal: any = (merged as any)?.thermal || {};
        const incomingThermal: any = (incoming as any)?.thermal || {};
        const prevHasFrame = !!(prevThermal?.heatmap && prevThermal?.heatmap.length);
        const nextHasFrame = !!(nextThermal?.heatmap && nextThermal?.heatmap.length);
        if (prevHasFrame && !nextHasFrame) {
          const sensorState = (merged as any)?.sensor?.state;
          const sensorConnected = !!(merged as any)?.sensor?.connected;
          // Keep last frame visible unless explicitly cleared by a real full reset (no sensor object at all)
          if ((incoming as any).thermal !== undefined) {
            (merged as any).thermal = {
              ...prevThermal,
              ...nextThermal,
              available: prevThermal.available ?? true,
              heatmap: prevThermal.heatmap,
              frame: prevThermal.frame ?? nextThermal.frame ?? null,
              min_c: nextThermal.min_c ?? prevThermal.min_c,
              max_c: nextThermal.max_c ?? prevThermal.max_c,
              avg_c: nextThermal.avg_c ?? prevThermal.avg_c,
              stale: nextThermal.stale ?? (!sensorConnected || sensorState !== 'connected'),
            };
          }
        } else if (nextHasFrame) {
          (merged as any).thermal = { ...nextThermal, stale: !!incomingThermal.stale };
        }

        const detections = mapSystemToDetections(merged);
        return {
          system: merged,
          detections: detections.length ? detections : s.detections,
        };
      }),
    }),
    {
      name: 'aeris-settings-v2',
      partialize: (state) => ({ settings: state.settings }),
    }
  )
);
