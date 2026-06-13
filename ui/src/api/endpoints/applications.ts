import { http, type QueryParams } from "../http";
import type {
  Application,
  ApplicationCreatePayload,
  ApplicationLetterPayload,
  ApplicationPatchPayload,
  FollowupPayload,
  Loose,
} from "../types";

export interface ApplicationListResult extends Loose {
  items?: Application[];
  applications?: Application[];
  total?: number;
}

export const applicationsApi = {
  list: (query?: QueryParams) =>
    http.get<ApplicationListResult>("/applications", query),
  get: (applicationId: number) =>
    http.get<Loose>(`/applications/${applicationId}`),
  create: (payload: ApplicationCreatePayload) =>
    http.post<Loose>("/applications", payload),
  patch: (applicationId: number, payload: ApplicationPatchPayload) =>
    http.patch<Loose>(`/applications/${applicationId}`, payload),
  saveLetter: (applicationId: number, payload: ApplicationLetterPayload) =>
    http.put<Loose>(`/applications/${applicationId}/letter`, payload),
  send: (applicationId: number, dryRun: boolean) =>
    http.post<Loose>(`/applications/${applicationId}/send`, undefined, {
      dry_run: dryRun,
    }),
  followup: (applicationId: number, payload: FollowupPayload) =>
    http.post<Loose>(`/applications/${applicationId}/followup`, payload),
};
