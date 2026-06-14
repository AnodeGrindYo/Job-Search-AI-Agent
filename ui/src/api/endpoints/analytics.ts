import { http } from "../http";
import type { Loose } from "../types";

export const analyticsApi = {
  discovery: (days?: number) => http.get<Loose>("/analytics/discovery", { days }),
  discoveryMonitoring: (limitSessions?: number) =>
    http.get<Loose>("/analytics/discovery-monitoring", {
      limit_sessions: limitSessions,
    }),
  funnel: () => http.get<Loose>("/analytics/funnel"),
  machine: () => http.get<Loose>("/analytics/machine"),
  pipeline: (days?: number) => http.get<Loose>("/analytics/pipeline", { days }),
  sources: (limit?: number) => http.get<Loose>("/analytics/sources", { limit }),
};
