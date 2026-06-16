import { http } from "../http";
import type { Loose } from "../types";

export const systemApi = {
  health: () => http.get<Loose>("/health"),
  settings: () => http.get<Loose>("/settings"),
  resetWorkspace: () => http.post<Loose>("/settings/reset-workspace", { confirm: true }),
  topology: () => http.get<Loose>("/infra/topology"),
  topologyBrief: () => http.get<Loose>("/infra/topology/brief"),
};
