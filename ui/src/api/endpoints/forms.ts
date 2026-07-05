import { http, type QueryParams } from "../http";
import type {
  FormAnalyzePayload,
  FormAnalyzeUrlPayload,
  FormFillPlanPayload,
  Loose,
} from "../types";

export const formsApi = {
  analyze: (payload: FormAnalyzePayload) =>
    http.post<Loose>("/forms/analyze", payload),
  analyzeUrl: (payload: FormAnalyzeUrlPayload) =>
    http.post<Loose>("/forms/analyze-url", payload),
  fillPlan: (payload: FormFillPlanPayload) =>
    http.post<Loose>("/forms/fill-plan", payload),
  known: (query?: QueryParams) => http.get<Loose>("/forms/known", query),
};
