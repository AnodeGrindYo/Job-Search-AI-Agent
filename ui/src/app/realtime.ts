export type EventChannel =
  | "workflow"
  | "discovery"
  | "intelligence"
  | "qualification"
  | "machine"
  | "followup"
  | "cv"
  | "interview"
  | "learning"
  | "applications";

export type RealtimeMessage = {
  type: string;
  timestamp: string;
  data: Record<string, unknown>;
};

type EventHandler = (message: RealtimeMessage) => void;
type StateHandler = (state: "connecting" | "open" | "closed") => void;

const INITIAL_DELAY_MS = 1000;
const MAX_DELAY_MS = 30000;

export class RealtimeClient {
  private socket: WebSocket | null = null;
  private reconnectTimer: number | null = null;
  private reconnectDelayMs = INITIAL_DELAY_MS;
  private desiredChannels = new Set<EventChannel>();

  constructor(
    private readonly url: string,
    private readonly onMessage: EventHandler,
    private readonly onStateChange: StateHandler,
  ) {}

  connect() {
    this.clearReconnectTimer();
    this.onStateChange("connecting");
    this.socket = new WebSocket(this.url);

    this.socket.addEventListener("open", () => {
      this.reconnectDelayMs = INITIAL_DELAY_MS;
      this.onStateChange("open");
      if (this.desiredChannels.size > 0) {
        this.send({
          type: "subscribe",
          channels: Array.from(this.desiredChannels),
        });
      }
    });

    this.socket.addEventListener("message", (event) => {
      const payload = JSON.parse(event.data) as RealtimeMessage;
      this.onMessage(payload);
    });

    this.socket.addEventListener("close", () => {
      this.onStateChange("closed");
      this.scheduleReconnect();
    });

    this.socket.addEventListener("error", () => {
      this.socket?.close();
    });
  }

  disconnect() {
    this.clearReconnectTimer();
    this.socket?.close();
    this.socket = null;
  }

  subscribe(channels: EventChannel[]) {
    this.desiredChannels = new Set(channels);
    this.send({
      type: "subscribe",
      channels,
    });
  }

  private send(payload: Record<string, unknown>) {
    if (this.socket?.readyState !== WebSocket.OPEN) {
      return;
    }
    this.socket.send(JSON.stringify(payload));
  }

  private scheduleReconnect() {
    this.clearReconnectTimer();
    this.reconnectTimer = window.setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, this.reconnectDelayMs);
    this.reconnectDelayMs = Math.min(this.reconnectDelayMs * 2, MAX_DELAY_MS);
  }

  private clearReconnectTimer() {
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }
}
