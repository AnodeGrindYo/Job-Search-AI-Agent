import { http, type QueryParams } from "../http";
import type {
  Loose,
  Source,
  SourceCrawlPayload,
  SourceCreatePayload,
  SourcePlanningPayload,
  SourceUpdatePayload,
} from "../types";

export interface SourceListResult extends Loose {
  items?: Source[];
  sources?: Source[];
  total?: number;
}

export const sourcesApi = {
  list: (query?: QueryParams) => http.get<SourceListResult>("/sources", query),
  create: (payload: SourceCreatePayload) =>
    http.post<Loose>("/sources", payload),
  get: (sourceId: number) => http.get<Loose>(`/sources/${sourceId}`),
  update: (sourceId: number, payload: SourceUpdatePayload) =>
    http.put<Loose>(`/sources/${sourceId}`, payload),
  crawl: (sourceId: number, payload: SourceCrawlPayload) =>
    http.post<Loose>(`/sources/${sourceId}/crawl`, payload),
  savePlanning: (sourceId: number, payload: SourcePlanningPayload) =>
    http.put<Loose>(`/sources/${sourceId}/planning`, payload),
  deletePlanning: (sourceId: number) =>
    http.delete<Loose>(`/sources/${sourceId}/planning`),
  setStatus: (sourceId: number, status: string) =>
    http.patch<Loose>(`/sources/${sourceId}/status`, { status }),
};
