export interface UAVTelemetry {
  altitude: number | null;
  speed: number | null;
  heading: number | null;
  battery: number | null;
  lat: number | null;
  lng: number | null;
}

export interface LinkHealth {
  latency: number | null;
  rssi: number | null;
  bitrate?: number | null;
  plr?: number | null;
  status?: string;
  detail?: string;
}

export interface CommLinks {
  wifi: LinkHealth;
  lora: LinkHealth;
}

export interface SurvivorDetection {
  id: string;
  timestamp: string;
  confidence: number;
  lat: number | null;
  lng: number | null;
  altitude: number | null;
  distance: number | null;
  status: 'new' | 'acknowledged';
  detection_type?: string;
  thermal?: {
    min_c?: number | null;
    max_c?: number | null;
    avg_c?: number | null;
  };
  source?: string;
  imageUrl?: string;
  thermalImageUrl?: string;
}

export interface Mission {
  id: string;
  name: string;
  startedAt: string;
  endedAt?: string;
  status: 'active' | 'ended' | 'degraded';
}

export interface DetectionPacket {
  timestamp: string;
  confidence: number;
  lat?: number | null;
  lng?: number | null;
  altitude?: number | null;
  distance?: number | null;
  frameNumber?: number;
}

export type ThermalSensorState = 'initializing' | 'connected' | 'disconnected';

export interface AMG8833SensorStatus {
  connected: boolean;
  sensor: 'AMG8833';
  state: ThermalSensorState;
  bus: number;
  address: number;
  address_hex: string;
  resolution: '8x8';
  refresh_hz?: number | null;
  last_read_ts?: number | null;
  frames_read?: number;
  error?: string | null;
  driver?: string | null;
  frame_age_s?: number | null;
  expected_pixels?: number;
  last_valid_pixels?: number | null;
  last_invalid_pixels?: number | null;
}

export interface ThermalFrameMeta {
  width: number;
  height: number;
  min_c: number;
  max_c: number;
  avg_c: number;
  timestamp: number;
  age_s?: number;
  valid_pixels: number;
  invalid_pixels: number;
  pixel_count: number;
}

export interface AMG8833ThermalState {
  available: boolean;
  stale: boolean;
  sensor: 'AMG8833';
  address: string;
  resolution: '8x8';
  connected: boolean;
  unit: 'C';
  timestamp?: number | string | null;
  timestamp_iso?: string | null;
  frame: ThermalFrameMeta | null;
  heatmap: Array<Array<number | null>> | null;
  pixels: Array<Array<number | null>> | null;
  min_c: number | null;
  max_c: number | null;
  avg_c: number | null;
  valid_pixels?: number | null;
  invalid_pixels?: number | null;
  frame_age_s?: number | null;
}
