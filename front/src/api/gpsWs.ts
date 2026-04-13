import { WS_GPS_URL, WS_RECONNECT_MS } from "../app/constants";
import type { GpsCurrent } from "../app/types";

type GpsWsCallbacks = {
  onOpen?: () => void;
  onClose?: () => void;
  onError?: () => void;
  onMessage?: (payload: GpsCurrent) => void;
};

export class GpsWsClient {
  private ws: WebSocket | null = null;
  private reconnectTimer: number | null = null;
  private active = false;

  constructor(private readonly callbacks: GpsWsCallbacks) {}

  start(): void {
    this.active = true;
    this.connect();
  }

  stop(): void {
    this.active = false;
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  private connect(): void {
    this.ws = new WebSocket(WS_GPS_URL);

    this.ws.onopen = () => {
      this.callbacks.onOpen?.();
    };

    this.ws.onmessage = (event: MessageEvent<string>) => {
      try {
        const payload = JSON.parse(event.data) as GpsCurrent;
        this.callbacks.onMessage?.(payload);
      } catch {
        this.callbacks.onError?.();
      }
    };

    this.ws.onerror = () => {
      this.callbacks.onError?.();
    };

    this.ws.onclose = () => {
      this.callbacks.onClose?.();
      this.ws = null;
      if (!this.active) {
        return;
      }
      this.reconnectTimer = window.setTimeout(() => {
        this.connect();
      }, WS_RECONNECT_MS);
    };
  }
}
