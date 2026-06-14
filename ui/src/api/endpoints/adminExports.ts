import { http, requestBlob, type QueryParams } from "../http";
import type {
  InitSheetPayload,
  Loose,
  ProofPackPayload,
  SheetSyncPayload,
} from "../types";

export type SheetProjection =
  | "applications"
  | "openings"
  | "companies"
  | "master-tracker";

export const adminExportsApi = {
  /** Raw export downloads (json or csv) — returned as Blob for download. */
  exportApplications: (query: QueryParams) =>
    requestBlob("/api/v1/admin/exports/applications", query),
  exportApplicationsShortlist: (query: QueryParams) =>
    requestBlob("/api/v1/admin/exports/applications/shortlist", query),
  exportCompaniesShortlist: (query: QueryParams) =>
    requestBlob("/api/v1/admin/exports/companies/shortlist", query),
  exportOpenings: (query: QueryParams) =>
    requestBlob("/api/v1/admin/exports/openings", query),
  masterTracker: (query: QueryParams) =>
    requestBlob("/api/v1/admin/reporting/master-tracker", query),
  proofPack: (payload: ProofPackPayload) =>
    http.post<Loose>("/admin/reporting/proof-pack", payload),
  sheetsInit: (payload: InitSheetPayload) =>
    http.post<Loose>("/admin/sheets/init", payload),
  sheetsSync: (projection: SheetProjection, payload: SheetSyncPayload) =>
    http.post<Loose>(`/admin/sheets/${projection}/sync`, payload),
};
