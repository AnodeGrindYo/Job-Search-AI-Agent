/** Realtime client for /ws: subscribes to all event channels, auto-reconnects. */

import { getStoredToken } from "./http";
import { WS_CHANNELS, type WsEvent } from "./types";

export type WsStatus = "connecting" | "open" | "closed";

type EventListener = (event: WsEvent) => void;
type StatusListener = (status: WsStatus) => void;

const RECONNECT_BASE_MS = 1000;
const RECONNECT_MAX_MS = 15000;

export class RealtimeClient {
  private socket: WebSocket | null = null;
  private eventListeners = new Set<EventListener>();
  private statusListeners = new Set<StatusListener>();
  private reconnectAttempt = 0;
  private reconnectTimer: number | null = null;
  private stopped = false;

  start(): void {
    if (this.socket || this.reconnectTimer !== null) {
      return;
    }
    this.stopped = false;
    this.connect();
  }

  stop(): void {
    this.stopped = true;
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.socket?.close();
    this.socket = null;
  }

  onEvent(listener: EventListener): () => void {
    this.eventListeners.add(listener);
    return () => this.eventListeners.delete(listener);
  }

  onStatus(listener: StatusListener): () => void {
    this.statusListeners.add(listener);
    return () => this.statusListeners.delete(listener);
  }

  private connect(): void {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const url = new URL(`${protocol}://${window.location.host}/ws`);
    const token = getStoredToken();
    if (token) {
      url.searchParams.set("token", token);
    }
    this.notifyStatus("connecting");

    const socket = new WebSocket(url.toString());
    this.socket = socket;

    socket.onopen = () => {
      this.reconnectAttempt = 0;
      this.notifyStatus("open");
      socket.send(
        JSON.stringify({ type: "subscribe", channels: [...WS_CHANNELS] }),
      );
    };

    socket.onmessage = (message) => {
      let parsed: WsEvent;
      try {
        parsed = JSON.parse(message.data as string) as WsEvent;
      } catch {
        return;
      }
      for (const listener of this.eventListeners) {
        listener(parsed);
      }
    };

    socket.onclose = () => {
      this.notifyStatus("closed");
      if (!this.stopped) {
        this.scheduleReconnect();
      }
    };

    socket.onerror = () => {
      socket.close();
    };
  }

  private scheduleReconnect(): void {
    const delay = Math.min(
      RECONNECT_BASE_MS * 2 ** this.reconnectAttempt,
      RECONNECT_MAX_MS,
    );
    this.reconnectAttempt += 1;
    this.reconnectTimer = window.setTimeout(() => this.connect(), delay);
  }

  private notifyStatus(status: WsStatus): void {
    for (const listener of this.statusListeners) {
      listener(status);
    }
  }
}
