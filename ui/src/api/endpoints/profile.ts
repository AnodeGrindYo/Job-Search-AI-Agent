import { http } from "../http";
import type {
  CVImportPayload,
  DiplomaResearchPayload,
  Loose,
  ProfilePayload,
} from "../types";

export const profileApi = {
  get: () => http.get<Loose>("/profile"),
  update: (payload: ProfilePayload) => http.put<Loose>("/profile", payload),
  importCvText: (payload: CVImportPayload) =>
    http.post<Loose>("/profile/import-cv", payload),
  importCvFile: (
    file: File,
    options: {
      overwrite: boolean;
      skipLlm: boolean;
      confirm: boolean;
      degraded?: boolean;
    },
  ) => {
    const form = new FormData();
    form.set("file", file);
    form.set("overwrite", String(options.overwrite));
    form.set("skip_llm", String(options.skipLlm));
    form.set("confirm", String(options.confirm));
    form.set("degraded", String(options.degraded ?? false));
    return http.postForm<Loose>("/profile/import-cv-file", form);
  },
  researchDiplomas: (payload: DiplomaResearchPayload) =>
    http.post<Loose>("/profile/research-diplomas", payload),
  researchDiplomasStart: (payload: DiplomaResearchPayload) =>
    http.post<Loose>("/profile/research-diplomas/start", payload),
  researchDiplomasStatus: () =>
    http.get<Loose>("/profile/research-diplomas/status"),
  skillGaps: () => http.get<Loose>("/profile/skill-gaps"),
};
