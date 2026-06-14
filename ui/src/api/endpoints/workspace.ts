import { http } from "../http";
import type { Loose } from "../types";

export const workspaceApi = {
  reset: () => http.post<Loose>("/workspace/reset", { confirm: true }),
};
