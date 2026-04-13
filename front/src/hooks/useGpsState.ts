import { useEffect, useMemo, useState } from "react";
import { SATELLITE_REFRESH_MS } from "../app/constants";
import type {
  ClockSourceState,
  ConnectionState,
  FixState,
  GpsCurrent,
  SatelliteInfo
} from "../app/types";
import { getGpsCurrent, getGpsSatellites } from "../api/gpsApi";
import { GpsWsClient } from "../api/gpsWs";

const EMPTY_CURRENT: GpsCurrent = {
  gps_connected: false,
  port: "",
  utc_datetime: null,
  local_datetime: null,
  fix_status: "Unknown",
  fix_quality: null,
  satellites_in_use: null,
  satellites_in_view: null,
  latitude: null,
  longitude: null,
  altitude: null,
  speed_knots: null,
  speed_kmh: null,
  course: null,
  hdop: null,
  vdop: null,
  pdop: null,
  raw_nmea_latest: null
};

function deriveFixState(current: GpsCurrent, wsConnected: boolean): FixState {
  if (!current.gps_connected) {
    return "DISCONNECTED";
  }
  const text = current.fix_status.toUpperCase();
  if (text.includes("3D") || text.includes("2D")) {
    return "LOCKED";
  }
  if (!wsConnected) {
    return "HOLDOVER";
  }
  return "NO FIX";
}

function deriveConnectionState(current: GpsCurrent, wsConnected: boolean): ConnectionState {
  if (!current.gps_connected) {
    return "DISCONNECTED";
  }
  if (!wsConnected) {
    return "DEGRADED";
  }
  return "CONNECTED";
}

function sortSatellites(input: SatelliteInfo[]): SatelliteInfo[] {
  return [...input].sort((a, b) => {
    const aQzss = /qzss|みちびき/i.test(a.system + a.satellite_name) ? 1 : 0;
    const bQzss = /qzss|みちびき/i.test(b.system + b.satellite_name) ? 1 : 0;
    if (aQzss !== bQzss) {
      return bQzss - aQzss;
    }
    const aSnr = a.snr ?? -1;
    const bSnr = b.snr ?? -1;
    return bSnr - aSnr;
  });
}

export function useGpsState(): {
  current: GpsCurrent;
  satellites: SatelliteInfo[];
  connectionState: ConnectionState;
  fixState: FixState;
  sourceState: ClockSourceState;
  errorMessage: string | null;
} {
  const [current, setCurrent] = useState<GpsCurrent>(EMPTY_CURRENT);
  const [satellites, setSatellites] = useState<SatelliteInfo[]>([]);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [apiReachable, setApiReachable] = useState<boolean>(false);
  const [lastUpdateIso, setLastUpdateIso] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;

    const loadInitial = async () => {
      try {
        const [gpsCurrent, satResponse] = await Promise.all([
          getGpsCurrent(),
          getGpsSatellites()
        ]);
        if (!alive) {
          return;
        }
        setCurrent(gpsCurrent);
        setSatellites(sortSatellites(satResponse.items));
        setApiReachable(true);
        setLastUpdateIso(new Date().toISOString());
        setErrorMessage(null);
      } catch {
        if (!alive) {
          return;
        }
        setApiReachable(false);
        setErrorMessage("API取得失敗");
      }
    };

    const refreshSatellites = async () => {
      try {
        const satResponse = await getGpsSatellites();
        if (!alive) {
          return;
        }
        setSatellites(sortSatellites(satResponse.items));
      } catch {
        if (!alive) {
          return;
        }
        setErrorMessage("衛星情報の更新失敗");
      }
    };

    void loadInitial();

    const ws = new GpsWsClient({
      onOpen: () => {
        if (!alive) {
          return;
        }
        setWsConnected(true);
      },
      onClose: () => {
        if (!alive) {
          return;
        }
        setWsConnected(false);
      },
      onError: () => {
        if (!alive) {
          return;
        }
        setErrorMessage("WebSocket受信エラー");
      },
      onMessage: (payload) => {
        if (!alive) {
          return;
        }
        setCurrent((prev) => ({ ...prev, ...payload }));
        setApiReachable(true);
        setLastUpdateIso(new Date().toISOString());
        setErrorMessage(null);
      }
    });

    ws.start();

    const timer = window.setInterval(() => {
      void refreshSatellites();
    }, SATELLITE_REFRESH_MS);

    return () => {
      alive = false;
      ws.stop();
      window.clearInterval(timer);
    };
  }, []);

  const connectionState = useMemo(
    () => deriveConnectionState(current, wsConnected),
    [current, wsConnected]
  );

  const fixState = useMemo(() => deriveFixState(current, wsConnected), [current, wsConnected]);

  const sourceState = useMemo<ClockSourceState>(() => {
    let syncState: ClockSourceState["syncState"] = "UNSYNCED";
    if (fixState === "LOCKED") {
      syncState = "GPS_SYNC";
    } else if (fixState === "HOLDOVER") {
      syncState = "HOLDOVER";
    }
    return {
      websocketConnected: wsConnected,
      apiReachable,
      syncState,
      lastUpdateIso
    };
  }, [apiReachable, fixState, lastUpdateIso, wsConnected]);

  return {
    current,
    satellites,
    connectionState,
    fixState,
    sourceState,
    errorMessage
  };
}
