import { http, type QueryParams } from "../http";
import type { InterviewSchedulePayload, Loose } from "../types";

export const interviewApi = {
  schedule: (payload: InterviewSchedulePayload) =>
    http.post<Loose>("/interview/schedule", payload),
  upcoming: (query?: QueryParams) =>
    http.get<Loose>("/interview/upcoming", query),
  get: (sessionId: number) => http.get<Loose>(`/interview/${sessionId}`),
  techniques: (category?: string) =>
    http.get<Loose>("/interview/techniques", { category }),
  technique: (techniqueId: string) =>
    http.get<Loose>(`/interview/techniques/${encodeURIComponent(techniqueId)}`),
  companyBrief: (sessionId: number) =>
    http.get<Loose>(`/interview/${sessionId}/company-brief`),
  salaryPrep: (sessionId: number) =>
    http.post<Loose>(`/interview/${sessionId}/salary-prep`),
  simulate: (sessionId: number) =>
    http.post<Loose>(`/interview/${sessionId}/simulate`),
  respond: (sessionId: number, answerText: string) =>
    http.post<Loose>(`/interview/${sessionId}/simulate/respond`, {
      answer_text: answerText,
    }),
  simulationFeedback: (sessionId: number) =>
    http.get<Loose>(`/interview/${sessionId}/simulate/feedback`),
};
