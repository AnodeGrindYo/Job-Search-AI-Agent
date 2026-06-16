import { http, type QueryParams } from "../http";
import type {
  ClarificationTaskAnswerResult,
  ClarificationTasksResponse,
  CompanyToSheetPayload,
  GenerateLettersPayload,
  Loose,
  OpeningToSheetPayload,
  RefreshToSheetsPayload,
  WorkflowControlPayload,
  WorkflowRun,
  WorkflowStatus,
  WorkflowStepPayload,
} from "../types";

export const workflowApi = {
  status: () => http.get<WorkflowStatus>("/workflow/status"),
  start: (payload: WorkflowControlPayload) =>
    http.post<Loose>("/workflow/start", payload),
  stop: () => http.post<Loose>("/workflow/stop"),
  pause: () => http.post<Loose>("/workflow/pause"),
  resume: (payload: WorkflowControlPayload) =>
    http.post<Loose>("/workflow/resume", payload),
  step: (payload: WorkflowStepPayload) =>
    http.post<Loose>("/workflow/step", payload),
  runs: (query?: QueryParams) => http.get<Loose>("/workflow/runs", query),
  latestRun: (workflowName?: string) =>
    http.get<WorkflowRun>("/workflow/runs/latest", {
      workflow_name: workflowName,
    }),
  run: (runId: number) => http.get<WorkflowRun>(`/workflow/runs/${runId}`),
  clarificationTasks: (status = "open") =>
    http.get<ClarificationTasksResponse>("/workflow/clarification-tasks", { status }),
  answerClarificationTask: (
    clarificationKey: string,
    payload: {
      answer_value: string;
      answer_source?: string;
      apply_to_profile?: boolean;
    },
  ) =>
    http.post<ClarificationTaskAnswerResult>(
      `/workflow/clarification-tasks/${encodeURIComponent(clarificationKey)}/answer`,
      payload,
    ),
  generateLetters: (payload: GenerateLettersPayload) =>
    http.post<Loose>("/workflow/artifacts/generate-letters", payload),
  convertLettersPdf: () =>
    http.post<Loose>("/workflow/artifacts/convert-letters-pdf", {}),
  openingToSheet: (payload: OpeningToSheetPayload) =>
    http.post<Loose>("/workflow/composite/opening-to-sheet", payload),
  companyToSheet: (payload: CompanyToSheetPayload) =>
    http.post<Loose>("/workflow/composite/company-to-sheet", payload),
  refreshToSheets: (payload: RefreshToSheetsPayload) =>
    http.post<Loose>("/workflow/composite/refresh-to-sheets", payload),
};
