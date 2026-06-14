import { http, type QueryParams } from "../http";
import type {
  Company,
  CompanyBatchBuildPayload,
  CompanyBatchHarvestPayload,
  CompanyImportPayload,
  CompanyRecrawlPayload,
  CompanyUpdatePayload,
  Loose,
} from "../types";

export interface CompanyListResult extends Loose {
  items?: Company[];
  companies?: Company[];
  total?: number;
}

export const companiesApi = {
  list: (query?: QueryParams) =>
    http.get<CompanyListResult>("/companies", query),
  get: (companyId: number) => http.get<Loose>(`/companies/${companyId}`),
  update: (companyId: number, payload: CompanyUpdatePayload) =>
    http.put<Loose>(`/companies/${companyId}`, payload),
  openings: (companyId: number) =>
    http.get<Loose>(`/companies/${companyId}/openings`),
  applications: (companyId: number) =>
    http.get<Loose>(`/companies/${companyId}/applications`),
  intelligence: (companyId: number) =>
    http.get<Loose>(`/companies/${companyId}/intelligence`),
  recrawl: (companyId: number, payload: CompanyRecrawlPayload) =>
    http.post<Loose>(`/companies/${companyId}/recrawl`, payload),
  batchBuildIntelligence: (payload: CompanyBatchBuildPayload) =>
    http.post<Loose>("/companies/batch/build-intelligence", payload),
  batchHarvestIntelligence: (payload: CompanyBatchHarvestPayload) =>
    http.post<Loose>("/companies/batch/harvest-intelligence", payload),
  importCompanies: (payload: CompanyImportPayload) =>
    http.post<Loose>("/companies/import", payload),
  syncFromOpenings: () => http.post<Loose>("/companies/sync-from-openings"),
};
