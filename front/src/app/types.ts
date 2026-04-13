export type ConnectionState = "CONNECTED" | "DISCONNECTED" | "DEGRADED";

export type FixState = "LOCKED" | "NO FIX" | "HOLDOVER" | "DISCONNECTED";

export type ClockSourceState = {
  websocketConnected: boolean;
  apiReachable: boolean;
  syncState: "GPS_SYNC" | "HOLDOVER" | "UNSYNCED";
  lastUpdateIso: string | null;
};

export type GpsCurrent = {
  gps_connected: boolean;
  port: string;
  utc_datetime: string | null;
  local_datetime: string | null;
  fix_status: string;
  fix_quality: number | null;
  satellites_in_use: number | null;
  satellites_in_view: number | null;
  latitude: number | null;
  longitude: number | null;
  altitude: number | null;
  speed_knots: number | null;
  speed_kmh: number | null;
  course: number | null;
  hdop: number | null;
  vdop: number | null;
  pdop: number | null;
  raw_nmea_latest: string | null;
};

export type SatelliteInfo = {
  system: string;
  prn: number;
  satellite_name: string;
  flag: string;
  elevation: number | null;
  azimuth: number | null;
  snr: number | null;
};

export type GpsSatelliteResponse = {
  count: number;
  items: SatelliteInfo[];
};
