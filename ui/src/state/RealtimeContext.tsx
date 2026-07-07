import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { RealtimeClient, type WsStatus } from "../api/ws";
import type { WsEvent } from "../api/types";

interface RealtimeContextValue {
  status: WsStatus;
  /** Subscribe to live events; returns an unsubscribe function. */
  subscribe: (listener: (event: WsEvent) => void) => () => void;
  /** Last few events, for live activity feeds. */
  recentEvents: WsEvent[];
}

const RealtimeContext = createContext<RealtimeContextValue | null>(null);

const RECENT_EVENTS_MAX = 60;

export function RealtimeProvider({ children }: { children: ReactNode }) {
  const clientRef = useRef<RealtimeClient | null>(null);
  if (!clientRef.current) {
    clientRef.current = new RealtimeClient();
  }
  const [status, setStatus] = useState<WsStatus>("closed");
  const [recentEvents, setRecentEvents] = useState<WsEvent[]>([]);

  useEffect(() => {
    const client = clientRef.current!;
    const offStatus = client.onStatus(setStatus);
    const offEvents = client.onEvent((event) => {
      if (event.type === "connection.ready" || event.type === "subscription.updated") {
        return;
      }
      setRecentEvents((current) => [event, ...current].slice(0, RECENT_EVENTS_MAX));
    });
    return () => {
      offStatus();
      offEvents();
      client.stop();
    };
  }, []);

  const value = useMemo(
    () => ({
      status,
      recentEvents,
      subscribe: (listener: (event: WsEvent) => void) => {
        const client = clientRef.current!;
        client.start();
        return client.onEvent(listener);
      },
    }),
    [status, recentEvents],
  );

  return (
    <RealtimeContext.Provider value={value}>{children}</RealtimeContext.Provider>
  );
}

export function useRealtime(): RealtimeContextValue {
  const context = useContext(RealtimeContext);
  if (!context) {
    throw new Error("useRealtime doit être utilisé sous <RealtimeProvider>");
  }
  return context;
}

/** Re-run `handler` whenever a live event matching `predicate` arrives. */
export function useRealtimeEffect(
  predicate: (event: WsEvent) => boolean,
  handler: (event: WsEvent) => void,
): void {
  const { subscribe } = useRealtime();
  const predicateRef = useRef(predicate);
  const handlerRef = useRef(handler);
  predicateRef.current = predicate;
  handlerRef.current = handler;

  useEffect(
    () =>
      subscribe((event) => {
        if (predicateRef.current(event)) {
          handlerRef.current(event);
        }
      }),
    [subscribe],
  );
}
