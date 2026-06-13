import { http } from "../http";
import type { Loose } from "../types";

export const dashboardApi = {
  get: () => http.get<Loose>("/dashboard"),
};
