import { http, type QueryParams } from "../http";
import type {
  BulkPromotePayload,
  CandidateReviewPayload,
  Loose,
  SourceCandidate,
} from "../types";

export interface CandidateListResult extends Loose {
  items?: SourceCandidate[];
  candidates?: SourceCandidate[];
  total?: number;
}

export const candidatesApi = {
  list: (query?: QueryParams) =>
    http.get<CandidateListResult>("/candidates", query),
  get: (candidateId: number) => http.get<Loose>(`/candidates/${candidateId}`),
  promote: (candidateId: number) =>
    http.post<Loose>(`/candidates/${candidateId}/promote`),
  review: (candidateId: number, payload: CandidateReviewPayload) =>
    http.patch<Loose>(`/candidates/${candidateId}/review`, payload),
  bulkPromote: (payload: BulkPromotePayload) =>
    http.post<Loose>("/candidates/bulk-promote", payload),
};
