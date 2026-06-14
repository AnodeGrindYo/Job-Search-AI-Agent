import { http, type QueryParams } from "../http";
import type { FormAnalyzePayload, FormFillPlanPayload, Loose } from "../types";

export const formsApi = {
  analyze: (payload: FormAnalyzePayload) =>
    http.post<Loose>("/forms/analyze", payload),
  fillPlan: (payload: FormFillPlanPayload) =>
    http.post<Loose>("/forms/fill-plan", payload),
  known: (query?: QueryParams) => http.get<Loose>("/forms/known", query),
};
