import { http, type QueryParams } from "../http";
import type { LearningFeedbackCreatePayload, Loose } from "../types";

export const learningApi = {
  list: (query?: QueryParams) => http.get<Loose>("/learning/feedback", query),
  create: (payload: LearningFeedbackCreatePayload) =>
    http.post<Loose>("/learning/feedback", payload),
  summary: (query?: QueryParams) =>
    http.get<Loose>("/learning/feedback/summary", query),
};
