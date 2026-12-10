import { useEffect, useRef } from 'react';
import { useAppStore } from '../stores/appStore';
import type { SurvivorDetection } from '../types';

function defaultWsUrl() {
  if (typeof window === 'undefined') return 'ws://localhost:5000/ws';
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws`;
}

const DETECTION_UPDATE_INTERVAL_MS = 2000;

export function useWebSocket(url?: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const pendingDetectionsRef = useRef<Map<string, SurvivorDetection>>(new Map());
  const setSystemState = useAppStore((s) => s.setSystemState);
  const setWsConnected = useAppStore((s) => s.setWsConnected);
  const upsertDetection = useAppStore((s) => s.upsertDetection);
  const resolvedUrl = url || defaultWsUrl();

  useEffect(() => {
    let closed = false;
    let reconnectTimer: number | undefined;

    const flushDetections = () => {
      if (pendingDetectionsRef.current.size === 0) return;
      const pending = Array.from(pendingDetectionsRef.current.values());
      pendingDetectionsRef.current.clear();
      for (const detection of pending) {
        upsertDetection(detection);
      }
    };

    const flushTimer = window.setInterval(flushDetections, DETECTION_UPDATE_INTERVAL_MS);

    const connect = () => {
      if (closed) return;
      try {
        const ws = new WebSocket(resolvedUrl);
        wsRef.current = ws;

        ws.onopen = () => {
          setWsConnected(true);
        };

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data?.type === 'system_state') {
              setSystemState(data);
            } else if (data?.type === 'detection') {
              // Only accept real detections from local system payloads
              if (data.source === 'amg8833' || data.detection_type === 'thermal_presence' || data.detection_type === 'thermal_object') {
                const detection: SurvivorDetection = {
                  id: String(data.id || `THERM-${Date.now()}`),
                  timestamp: typeof data.timestamp === 'string' ? data.timestamp : new Date().toLocaleTimeString(),
                  confidence: Number(data.confidence ?? 0),
                  lat: data.lat ?? null,
                  lng: data.lng ?? null,
                  altitude: data.altitude ?? null,
                  distance: data.distance ?? null,
                  status: 'new',
                  detection_type: data.detection_type,
                  thermal: data.thermal,
                  source: data.source || 'amg8833',
                };
                // Throttle UI/store updates to every 2s (one-by-one).
                pendingDetectionsRef.current.set(detection.id, detection);
              }
            } else if (data?.type === 'telemetry') {
              // Legacy telemetry is redundant with system_state; ignore to avoid partial overwrites.
            }
          } catch (err) {
            console.error('WS parse error:', err);
          }
        };

        ws.onerror = () => {
          setWsConnected(false);
        };

        ws.onclose = () => {
          setWsConnected(false);
          if (!closed) reconnectTimer = window.setTimeout(connect, 3000);
        };
      } catch {
        setWsConnected(false);
        if (!closed) reconnectTimer = window.setTimeout(connect, 3000);
      }
    };

    connect();

    return () => {
      closed = true;
      window.clearInterval(flushTimer);
      pendingDetectionsRef.current.clear();
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      if (wsRef.current) wsRef.current.close();
    };
  }, [resolvedUrl, setSystemState, setWsConnected, upsertDetection]);

  const send = (data: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  };

  return { send, ws: wsRef };
}
