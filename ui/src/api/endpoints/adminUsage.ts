import { http, type QueryParams } from "../http";
import type { Loose } from "../types";

export type UsageScope = "all" | "human" | "synthetic";

export const adminUsageApi = {
  summary: (scope: UsageScope) => http.get<Loose>("/admin/usage/summary", { scope }),
  events: (scope: UsageScope, query?: QueryParams) =>
    http.get<Loose>("/admin/usage/events", { scope, ...query }),
  pricing: () => http.get<Loose>("/admin/usage/pricing"),
};
