import { http } from "../http";
import type { GithubExtractPayload, GithubTokenPayload, Loose } from "../types";

export const githubApi = {
  saveToken: (payload: GithubTokenPayload) =>
    http.put<Loose>("/github/token", payload),
  extract: (payload: GithubExtractPayload) =>
    http.post<Loose>("/github/extract", payload),
  status: () => http.get<Loose>("/github/status"),
  repos: (limit?: number) => http.get<Loose>("/github/repos", { limit }),
  skills: (category?: string, limit?: number) =>
    http.get<Loose>("/github/skills", { category, limit }),
};
