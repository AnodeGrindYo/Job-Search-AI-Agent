import { http, type QueryParams } from "../http";
import type { Loose, QualificationRunPayload } from "../types";

export const qualificationApi = {
  queue: (query?: QueryParams) => http.get<Loose>("/qualification/queue", query),
  matched: (query?: QueryParams) =>
    http.get<Loose>("/qualification/matched", query),
  rejected: (query?: QueryParams) =>
    http.get<Loose>("/qualification/rejected", query),
  run: (payload: QualificationRunPayload) =>
    http.post<Loose>("/qualification/run", payload),
  stats: () => http.get<Loose>("/qualification/stats"),
  summary: () => http.get<Loose>("/qualification/summary"),
};
