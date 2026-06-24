import { http } from "../http";
import type { Loose } from "../types";

export type UiTelemetryEvent =
  | "ui.page_view"
  | "ui.action"
  | "ui.navigation"
  | "ui.error"
  | "ui.session";

export interface UiTelemetryPayload {
  event: UiTelemetryEvent;
  path?: string;
  target?: string;
  value?: string;
  duration_ms?: number;
  properties?: Record<string, string | number | boolean | null>;
}

export const telemetryApi = {
  event: (payload: UiTelemetryPayload) => http.post<Loose>("/telemetry/events", payload),
};
