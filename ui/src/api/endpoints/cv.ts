import { http, requestBlob, type QueryParams } from "../http";
import type { CVGeneratePayload, CVProfilePayload, Loose } from "../types";

export const cvApi = {
  getProfile: () => http.get<Loose>("/cv/profile"),
  saveProfile: (payload: CVProfilePayload) =>
    http.put<Loose>("/cv/profile", payload),
  generate: (payload: CVGeneratePayload) =>
    http.post<Loose>("/cv/generate", payload),
  listDocuments: (query?: QueryParams) =>
    http.get<Loose>("/cv/documents", query),
  documentPdf: (cvDocumentId: number) =>
    requestBlob(`/api/v1/cv/documents/${cvDocumentId}/pdf`),
  referencePdf: (template = "modern", language = "fr") =>
    requestBlob(
      `/api/v1/cv/reference/pdf?template=${encodeURIComponent(template)}&language=${encodeURIComponent(language)}`,
    ),
};
