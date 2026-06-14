import { http, type QueryParams } from "../http";
import type {
  ActiveDiscoveryPayload,
  CrawlRunPayload,
  ExpandRegistryPayload,
  HarvestDiscoveryPayload,
  Loose,
} from "../types";

export const adminSourcesApi = {
  catalogSummary: () => http.get<Loose>("/admin/sources/catalog-summary"),
  coverageReport: () => http.get<Loose>("/admin/sources/coverage-report"),
  readiness: (query?: QueryParams) =>
    http.get<Loose>("/admin/sources/readiness", query),
  seed: () => http.post<Loose>("/admin/sources/seed"),
  crawlRun: (payload: CrawlRunPayload) =>
    http.post<Loose>("/admin/sources/crawl-run", payload),
  discoverActive: (payload: ActiveDiscoveryPayload) =>
    http.post<Loose>("/admin/sources/discover-active", payload),
  expandRegistry: (payload: ExpandRegistryPayload) =>
    http.post<Loose>("/admin/sources/expand-registry", payload),
  harvestDiscovery: (payload: HarvestDiscoveryPayload) =>
    http.post<Loose>("/admin/sources/harvest-discovery", payload),
};
