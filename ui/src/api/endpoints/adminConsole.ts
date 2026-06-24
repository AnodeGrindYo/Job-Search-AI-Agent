import { http, type QueryParams } from "../http";
import type { Loose } from "../types";

export const adminConsoleApi = {
  users: () => http.get<Loose>("/admin/console/users"),
  enableUser: (userId: number) =>
    http.post<Loose>(`/admin/console/users/${userId}/enable`),
  disableUser: (userId: number) =>
    http.post<Loose>(`/admin/console/users/${userId}/disable`),
  revokeUserSessions: (userId: number) =>
    http.post<Loose>(`/admin/console/users/${userId}/revoke-sessions`),
  userActivity: (userId: number) =>
    http.get<Loose>(`/admin/console/users/${userId}/activity`),
  bugReports: (query?: QueryParams) =>
    http.get<Loose>("/admin/console/bug-reports", query),
  diagnostics: (query?: QueryParams) =>
    http.get<Loose>("/admin/console/diagnostics", query),
  exportDiagnostics: () => http.get<Loose>("/admin/console/export-diagnostics"),
  funnel: (since?: string) => http.get<Loose>("/admin/console/funnel", { since }),
  health: () => http.get<Loose>("/admin/console/health"),
};
