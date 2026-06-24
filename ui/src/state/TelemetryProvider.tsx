import { useEffect, useRef, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { telemetryApi, type UiTelemetryEvent } from "../api/endpoints/telemetry";
import { useAuth } from "./AuthContext";

function sendTelemetry(
  event: UiTelemetryEvent,
  payload: {
    path?: string;
    target?: string;
    value?: string;
    duration_ms?: number;
    properties?: Record<string, string | number | boolean | null>;
  },
): void {
  void telemetryApi.event({ event, ...payload }).catch(() => undefined);
}

function targetName(element: Element): string {
  const explicit = element.getAttribute("data-telemetry");
  if (explicit) {
    return explicit.slice(0, 80);
  }
  const aria = element.getAttribute("aria-label");
  if (aria) {
    return aria.slice(0, 80);
  }
  const text = (element.textContent || "").replace(/\s+/g, " ").trim();
  return (text || element.tagName.toLowerCase()).slice(0, 80);
}

export function TelemetryProvider({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  const location = useLocation();
  const pageStartedAt = useRef<number>(performance.now());
  const lastPath = useRef<string>("");

  useEffect(() => {
    if (status !== "authenticated") {
      return;
    }
    const path = `${location.pathname}${location.search}`;
    const previousPath = lastPath.current;
    const duration = Math.round(performance.now() - pageStartedAt.current);
    if (previousPath) {
      sendTelemetry("ui.session", {
        path: previousPath,
        duration_ms: duration,
      });
    }
    pageStartedAt.current = performance.now();
    lastPath.current = path;
    sendTelemetry("ui.page_view", { path });
  }, [location.pathname, location.search, status]);

  useEffect(() => {
    if (status !== "authenticated") {
      return;
    }

    const onClick = (event: MouseEvent) => {
      const target = event.target instanceof Element
        ? event.target.closest("a,button,[role='button']")
        : null;
      if (!target) {
        return;
      }
      const tag = target.tagName.toLowerCase();
      sendTelemetry(tag === "a" ? "ui.navigation" : "ui.action", {
        path: `${window.location.pathname}${window.location.search}`,
        target: targetName(target),
        value: tag,
      });
    };

    const onError = (event: ErrorEvent) => {
      sendTelemetry("ui.error", {
        path: `${window.location.pathname}${window.location.search}`,
        target: "window.error",
        value: event.message.slice(0, 120),
      });
    };

    const onRejection = () => {
      sendTelemetry("ui.error", {
        path: `${window.location.pathname}${window.location.search}`,
        target: "promise.rejection",
      });
    };

    window.addEventListener("click", onClick, { capture: true });
    window.addEventListener("error", onError);
    window.addEventListener("unhandledrejection", onRejection);
    return () => {
      window.removeEventListener("click", onClick, { capture: true });
      window.removeEventListener("error", onError);
      window.removeEventListener("unhandledrejection", onRejection);
    };
  }, [status]);

  return <>{children}</>;
}
