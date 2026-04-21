import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { ApiClientError, apiClient } from "./api";
import { useShellContext } from "./App";

type EvidencePayload = {
  level?: string;
  warnings?: string[];
  sources?: string[];
  llm_used?: boolean;
  external_research_used?: boolean;
  market_benchmark_used?: boolean;
};

type InterviewSession = {
  id: number;
  application_id: number | null;
  company_id: number;
  opening_id: number | null;
  scheduled_at: string | null;
  status: string;
  interview_type: string;
  interviewer_persona: string | null;
  context_snapshot: Record<string, unknown>;
  questions: Array<Record<string, unknown>>;
  question_count: number;
  overall_score: number | null;
  notes: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string | null;
  updated_at: string | null;
};

type InterviewResponse = {
  id: number;
  interview_session_id: number;
  question_order: number;
  question_text: string;
  answer_text: string;
  feedback: Record<string, unknown>;
  score: number;
  created_at: string | null;
};

type InterviewSessionDetail = InterviewSession & {
  responses: InterviewResponse[];
};

type UpcomingInterviewsPayload = {
  data: InterviewSession[];
  total: number;
  limit: number;
  offset: number;
};

type CompanyBrief = {
  interview_session_id: number;
  company: Record<string, unknown>;
  role: Record<string, unknown>;
  application: Record<string, unknown>;
  summary: string;
  culture_notes: string[];
  positioning: {
    primary_angle?: string | null;
    secondary_angle?: string | null;
    matched_skills?: string[];
    keywords?: string[];
  };
  likely_questions: Array<{
    category: string;
    question: string;
    preparation_hint: string;
  }>;
  preparation_checklist: string[];
  evidence: EvidencePayload;
  llm_used: boolean;
};

type SalaryPreparation = {
  interview_session_id: number;
  company: Record<string, unknown>;
  role: Record<string, unknown>;
  application: Record<string, unknown>;
  constraints: {
    currency: string;
    opening_range: {
      raw: string | null;
      min: number | null;
      max: number | null;
      source: string | null;
    };
    profile_range: {
      min: number | null;
      max: number | null;
      source: string | null;
    };
    negotiation_floor: number | null;
    preferred_ceiling: number | null;
    external_benchmark: null;
  };
  strategy: {
    alignment: string;
    recommended_stance: string;
    benchmark_policy: string;
    floor: string;
    preferred_ceiling: string;
  };
  talking_points: string[];
  risks: Array<{
    risk: string;
    mitigation: string;
  }>;
  scripts: Record<string, string>;
  questions_to_ask: string[];
  evidence: EvidencePayload;
  llm_used: boolean;
};

type InterviewTechnique = {
  id: string;
  title: string;
  category: string;
  goal: string;
  when_to_use: string[];
  steps: string[];
  usage_guidance: string[];
  example_prompts: string[];
  common_pitfalls: string[];
};

type TechniquesPayload = {
  data: InterviewTechnique[];
  total: number;
};

type SimulationFeedback = {
  interview_session_id: number;
  overall_score: number;
  answered: number;
  total_questions: number;
  strengths: string[];
  improvements: string[];
  question_feedback: Array<{
    question_order: number;
    question: string;
    score: number;
    feedback: Record<string, unknown>;
  }>;
  context_warnings: string[];
  llm_used: boolean;
};

type SimulationStartPayload = InterviewSession & {
  first_question: string | null;
  current_question: Record<string, unknown> | null;
  tips: string[];
};

type SimulationRespondPayload = {
  session: InterviewSession;
  response: InterviewResponse;
  completed: boolean;
  next_question: Record<string, unknown> | null;
  answered: number;
  total_questions: number;
};

type SimulationActionState = {
  status: "idle" | "starting" | "submitting";
  answerText: string;
  message: string | null;
  error: string | null;
};

type ResourceState<T> =
  | { status: "ready"; data: T }
  | { status: "error"; message: string };

type PageState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | {
      status: "ready";
      sessions: InterviewSession[];
      total: number;
      fetchedAt: string;
    };

type WorkspaceState =
  | { status: "idle" }
  | { status: "loading"; sessionId: number }
  | {
      status: "ready";
      sessionId: number;
      fetchedAt: string;
      detail: ResourceState<InterviewSessionDetail>;
      companyBrief: ResourceState<CompanyBrief>;
      salaryPrep: ResourceState<SalaryPreparation>;
      techniques: ResourceState<InterviewTechnique[]>;
      feedback: ResourceState<SimulationFeedback>;
    };

const INTERVIEW_FETCH_LIMIT = 50;
const INTERVIEW_REFRESH_MS = 30000;

function refreshStamp() {
  return new Date().toISOString();
}

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "unscheduled";
  }
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : date.toLocaleString("fr-FR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
}

function formatScore(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return "n/a";
  }
  return `${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 }).format(value)} / 100`;
}

function formatMoney(value: number | null, currency: string): string {
  if (value === null || Number.isNaN(value)) {
    return "unknown";
  }
  return `${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(value)} ${currency}`;
}

function humanize(value: string): string {
  return value
    .split("_")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function nestedRecord(source: Record<string, unknown>, key: string): Record<string, unknown> {
  const value = source[key];
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function nestedString(source: Record<string, unknown>, key: string): string | null {
  const value = source[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function valueLabel(value: unknown): string {
  if (typeof value === "string" && value.trim()) {
    return value;
  }
  if (typeof value === "number") {
    return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 }).format(value);
  }
  if (typeof value === "boolean") {
    return value ? "yes" : "no";
  }
  return "n/a";
}

function sessionCompanyName(session: InterviewSession): string {
  const company = nestedRecord(session.context_snapshot, "company");
  return nestedString(company, "name") ?? `Company #${session.company_id}`;
}

function sessionOpeningTitle(session: InterviewSession): string {
  const opening = nestedRecord(session.context_snapshot, "opening");
  return (
    nestedString(opening, "normalized_title") ??
    nestedString(opening, "raw_title") ??
    (session.opening_id ? `Opening #${session.opening_id}` : "Company-level preparation")
  );
}

function contextWarnings(session: InterviewSession): string[] {
  const warnings = session.context_snapshot.warnings;
  return Array.isArray(warnings) ? warnings.map(String).filter(Boolean) : [];
}

function evidenceWarnings(evidence: EvidencePayload | undefined): string[] {
  return Array.isArray(evidence?.warnings) ? evidence.warnings.map(String).filter(Boolean) : [];
}

function evidenceSources(evidence: EvidencePayload | undefined): string[] {
  return Array.isArray(evidence?.sources) ? evidence.sources.map(String).filter(Boolean) : [];
}

function stringArray(value: unknown): string[] {
  return Array.isArray(value) ? value.map(String).filter(Boolean) : [];
}

function questionField(question: Record<string, unknown>, key: string): string | null {
  const value = question[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function questionOrder(question: Record<string, unknown>, fallback: number): number {
  const value = question.order;
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function currentQuestion(detail: InterviewSessionDetail): Record<string, unknown> | null {
  if (detail.questions.length === 0 || detail.responses.length >= detail.questions.length) {
    return null;
  }
  return detail.questions[detail.responses.length] ?? null;
}

function toneForSession(session: InterviewSession): "live" | "muted" | "warn" {
  if (contextWarnings(session).length > 0) {
    return "warn";
  }
  if (session.status === "in_progress") {
    return "live";
  }
  return "muted";
}

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiClientError && error.status === 409) {
    return "Not available yet for this session state.";
  }
  if (error instanceof Error) {
    return error.message;
  }
  return fallback;
}

function fromSettled<T>(
  settled: PromiseSettledResult<T>,
  fallback: string,
): ResourceState<T> {
  if (settled.status === "fulfilled") {
    return { status: "ready", data: settled.value };
  }
  return {
    status: "error",
    message: errorMessage(settled.reason, fallback),
  };
}

function renderPills(values: string[], emptyLabel = "none stored", tone: "live" | "muted" | "warn" = "muted") {
  if (values.length === 0) {
    return <span className="status-badge status-badge--muted">{emptyLabel}</span>;
  }
  return values.map((value) => (
    <span className={`status-badge status-badge--${tone}`} key={value}>
      {humanize(value)}
    </span>
  ));
}

async function loadUpcomingInterviews(): Promise<UpcomingInterviewsPayload> {
  const query = new URLSearchParams({
    limit: String(INTERVIEW_FETCH_LIMIT),
    offset: "0",
  });
  return apiClient.get<UpcomingInterviewsPayload>(`/interview/upcoming?${query.toString()}`);
}

async function loadWorkspace(sessionId: number) {
  const [detail, companyBrief, salaryPrep, techniques, feedback] = await Promise.allSettled([
    apiClient.get<InterviewSessionDetail>(`/interview/${sessionId}`),
    apiClient.get<CompanyBrief>(`/interview/${sessionId}/company-brief`),
    apiClient.post<Record<string, never>, SalaryPreparation>(`/interview/${sessionId}/salary-prep`, {}),
    apiClient.get<TechniquesPayload>("/interview/techniques"),
    apiClient.get<SimulationFeedback>(`/interview/${sessionId}/simulate/feedback`),
  ]);

  return {
    detail: fromSettled(detail, "Session detail unavailable."),
    companyBrief: fromSettled(companyBrief, "Company brief unavailable."),
    salaryPrep: fromSettled(salaryPrep, "Salary preparation unavailable."),
    techniques: fromSettled(
      techniques.status === "fulfilled"
        ? { status: "fulfilled", value: techniques.value.data }
        : techniques,
      "Interview techniques unavailable.",
    ),
    feedback: fromSettled(feedback, "Simulation feedback unavailable."),
  };
}

async function startSimulation(sessionId: number): Promise<SimulationStartPayload> {
  return apiClient.post<Record<string, never>, SimulationStartPayload>(`/interview/${sessionId}/simulate`, {});
}

async function submitSimulationAnswer(sessionId: number, answerText: string): Promise<SimulationRespondPayload> {
  return apiClient.post<{ answer_text: string }, SimulationRespondPayload>(
    `/interview/${sessionId}/simulate/respond`,
    { answer_text: answerText },
  );
}

function ResourceError({ message }: { message: string }) {
  return (
    <div className="interview-empty-state">
      <strong>Resource unavailable</strong>
      <p>{message}</p>
    </div>
  );
}

function EvidenceBlock({ evidence }: { evidence: EvidencePayload }) {
  const warnings = evidenceWarnings(evidence);
  const sources = evidenceSources(evidence);
  return (
    <div className="interview-evidence-card">
      <div>
        <span>Evidence</span>
        <strong>{evidence.level ?? "stored_local_fields"}</strong>
      </div>
      <div className="interview-warning-list">
        {renderPills(sources, "no source listed", "live")}
        {renderPills(warnings, "no warning", warnings.length > 0 ? "warn" : "live")}
        <span className="status-badge status-badge--muted">
          llm {evidence.llm_used ? "used" : "not used"}
        </span>
        <span className="status-badge status-badge--muted">
          external research {evidence.external_research_used ? "used" : "not used"}
        </span>
        {typeof evidence.market_benchmark_used === "boolean" ? (
          <span className="status-badge status-badge--muted">
            market benchmark {evidence.market_benchmark_used ? "used" : "not used"}
          </span>
        ) : null}
      </div>
    </div>
  );
}

function Workspace({
  state,
  simulationActions,
  onAnswerChange,
  onStartSimulation,
  onSubmitAnswer,
}: {
  state: WorkspaceState;
  simulationActions: SimulationActionState;
  onAnswerChange: (value: string) => void;
  onStartSimulation: () => void;
  onSubmitAnswer: () => void;
}) {
  if (state.status === "idle") {
    return (
      <div className="interview-empty-state">
        <strong>No local interview context selected</strong>
        <p>The richer workspace activates once a local upcoming session exists.</p>
      </div>
    );
  }

  if (state.status === "loading") {
    return (
      <div className="interview-empty-state">
        <strong>Loading session workspace</strong>
        <p>Reading detail, company brief, salary prep, techniques, and feedback for session #{state.sessionId}.</p>
      </div>
    );
  }

  return (
    <>
      <div className="interview-workspace-meta">
        <span className="status-badge status-badge--muted">session #{state.sessionId}</span>
        <span className="status-badge status-badge--muted">{formatTimestamp(state.fetchedAt)}</span>
      </div>
      <div className="interview-workspace-grid">
        <SessionDetailCard resource={state.detail} />
        <CompanyBriefCard resource={state.companyBrief} />
        <SalaryPrepCard resource={state.salaryPrep} />
        <TechniquesCard resource={state.techniques} />
        <SimulationCard
          detail={state.detail}
          feedback={state.feedback}
          actionState={simulationActions}
          onAnswerChange={onAnswerChange}
          onStartSimulation={onStartSimulation}
          onSubmitAnswer={onSubmitAnswer}
        />
      </div>
    </>
  );
}

function SessionDetailCard({ resource }: { resource: ResourceState<InterviewSessionDetail> }) {
  if (resource.status === "error") {
    return (
      <article className="interview-resource-card">
        <h4>Session detail</h4>
        <ResourceError message={resource.message} />
      </article>
    );
  }

  const detail = resource.data;
  return (
    <article className="interview-resource-card">
      <div className="interview-resource-card__header">
        <div>
          <span>Session detail</span>
          <h4>{sessionOpeningTitle(detail)}</h4>
        </div>
        <span className={`status-badge status-badge--${toneForSession(detail)}`}>
          {humanize(detail.status)}
        </span>
      </div>
      <div className="interview-detail-grid">
        <div className="metric-chip">
          <span>Questions</span>
          <strong>{detail.question_count}</strong>
        </div>
        <div className="metric-chip">
          <span>Answers</span>
          <strong>{detail.responses.length}</strong>
        </div>
        <div className="metric-chip">
          <span>Score</span>
          <strong>{formatScore(detail.overall_score)}</strong>
        </div>
      </div>
      <div className="interview-kv-list">
        <span>Scheduled: {formatTimestamp(detail.scheduled_at)}</span>
        <span>Started: {formatTimestamp(detail.started_at)}</span>
        <span>Completed: {formatTimestamp(detail.completed_at)}</span>
        <span>Interviewer: {detail.interviewer_persona ?? "not assigned"}</span>
      </div>
      <div className="interview-warning-list">
        {renderPills(contextWarnings(detail), "no stored context warning", "warn")}
      </div>
    </article>
  );
}

function CompanyBriefCard({ resource }: { resource: ResourceState<CompanyBrief> }) {
  if (resource.status === "error") {
    return (
      <article className="interview-resource-card">
        <h4>Company brief</h4>
        <ResourceError message={resource.message} />
      </article>
    );
  }

  const brief = resource.data;
  const companyName = valueLabel(brief.company.name);
  return (
    <article className="interview-resource-card">
      <div className="interview-resource-card__header">
        <div>
          <span>Company brief</span>
          <h4>{companyName}</h4>
        </div>
        <span className="status-badge status-badge--muted">local evidence</span>
      </div>
      <p>{brief.summary}</p>
      <div className="interview-kv-list">
        <span>Role: {valueLabel(brief.role.title)}</span>
        <span>Sector: {valueLabel(brief.company.sector)}</span>
        <span>Domain: {valueLabel(brief.company.domain)}</span>
        <span>Primary angle: {brief.positioning.primary_angle ?? "n/a"}</span>
      </div>
      <div className="interview-section-list">
        <strong>Likely questions</strong>
        {brief.likely_questions.slice(0, 4).map((item) => (
          <p key={`${item.category}-${item.question}`}>
            <span>{humanize(item.category)}:</span> {item.question}
          </p>
        ))}
      </div>
      <div className="interview-warning-list">
        {renderPills(brief.positioning.matched_skills ?? [], "no matched skill", "live")}
      </div>
      <EvidenceBlock evidence={brief.evidence} />
    </article>
  );
}

function SalaryPrepCard({ resource }: { resource: ResourceState<SalaryPreparation> }) {
  if (resource.status === "error") {
    return (
      <article className="interview-resource-card">
        <h4>Salary preparation</h4>
        <ResourceError message={resource.message} />
      </article>
    );
  }

  const prep = resource.data;
  const currency = prep.constraints.currency;
  return (
    <article className="interview-resource-card">
      <div className="interview-resource-card__header">
        <div>
          <span>Salary preparation</span>
          <h4>{humanize(prep.strategy.alignment)}</h4>
        </div>
        <span className="status-badge status-badge--muted">no benchmark</span>
      </div>
      <p>{prep.strategy.recommended_stance}</p>
      <div className="interview-detail-grid">
        <div className="metric-chip">
          <span>Opening min</span>
          <strong>{formatMoney(prep.constraints.opening_range.min, currency)}</strong>
        </div>
        <div className="metric-chip">
          <span>Opening max</span>
          <strong>{formatMoney(prep.constraints.opening_range.max, currency)}</strong>
        </div>
        <div className="metric-chip">
          <span>Profile floor</span>
          <strong>{formatMoney(prep.constraints.negotiation_floor, currency)}</strong>
        </div>
      </div>
      <div className="interview-section-list">
        <strong>Recommended first response</strong>
        <p>{prep.scripts.recommended_first_response ?? prep.scripts.range_request}</p>
      </div>
      <div className="interview-section-list">
        <strong>Talking points</strong>
        {prep.talking_points.slice(0, 5).map((item) => (
          <p key={item}>{item}</p>
        ))}
      </div>
      <EvidenceBlock evidence={prep.evidence} />
    </article>
  );
}

function TechniquesCard({ resource }: { resource: ResourceState<InterviewTechnique[]> }) {
  if (resource.status === "error") {
    return (
      <article className="interview-resource-card">
        <h4>Techniques</h4>
        <ResourceError message={resource.message} />
      </article>
    );
  }

  return (
    <article className="interview-resource-card interview-resource-card--wide">
      <div className="interview-resource-card__header">
        <div>
          <span>Technique library</span>
          <h4>{resource.data.length} deterministic techniques</h4>
        </div>
        <span className="status-badge status-badge--muted">static library</span>
      </div>
      <div className="interview-technique-grid">
        {resource.data.map((technique) => (
          <div className="interview-technique-card" key={technique.id}>
            <span>{humanize(technique.category)}</span>
            <strong>{technique.title}</strong>
            <p>{technique.goal}</p>
            <div className="interview-warning-list">
              {renderPills(technique.when_to_use.slice(0, 3), "no trigger", "muted")}
            </div>
          </div>
        ))}
      </div>
    </article>
  );
}

function FeedbackSummary({ resource }: { resource: ResourceState<SimulationFeedback> }) {
  if (resource.status === "error") {
    return (
      <div className="interview-simulation-feedback">
        <ResourceError message={resource.message} />
      </div>
    );
  }

  const feedback = resource.data;
  return (
    <div className="interview-simulation-feedback">
      <div className="interview-simulation-feedback__header">
        <strong>{formatScore(feedback.overall_score)}</strong>
        <span className="status-badge status-badge--muted">
          {feedback.answered}/{feedback.total_questions} answered
        </span>
      </div>
      <div className="interview-section-list">
        <strong>Strengths</strong>
        {feedback.strengths.length > 0 ? feedback.strengths.map((item) => <p key={item}>{item}</p>) : <p>None yet.</p>}
      </div>
      <div className="interview-section-list">
        <strong>Improvements</strong>
        {feedback.improvements.map((item) => (
          <p key={item}>{item}</p>
        ))}
      </div>
      <div className="interview-warning-list">
        {renderPills(feedback.context_warnings, "no feedback context warning", "warn")}
        <span className="status-badge status-badge--muted">
          llm {feedback.llm_used ? "used" : "not used"}
        </span>
      </div>
    </div>
  );
}

function SimulationCard({
  detail,
  feedback,
  actionState,
  onAnswerChange,
  onStartSimulation,
  onSubmitAnswer,
}: {
  detail: ResourceState<InterviewSessionDetail>;
  feedback: ResourceState<SimulationFeedback>;
  actionState: SimulationActionState;
  onAnswerChange: (value: string) => void;
  onStartSimulation: () => void;
  onSubmitAnswer: () => void;
}) {
  if (detail.status === "error") {
    return (
      <article className="interview-resource-card">
        <h4>Simulation</h4>
        <ResourceError message={detail.message} />
      </article>
    );
  }

  const session = detail.data;
  const started = session.questions.length > 0;
  const answered = session.responses.length;
  const total = session.questions.length || session.question_count;
  const completed = started && total > 0 && answered >= total;
  const question = currentQuestion(session);
  const order = question ? questionOrder(question, answered) : answered;
  const category = question ? questionField(question, "category") : null;
  const text = question ? questionField(question, "text") : null;
  const keywords = question ? stringArray(question.keywords) : [];
  const lastResponse =
    session.responses.length > 0 ? session.responses[session.responses.length - 1] : null;
  const busy = actionState.status === "starting" || actionState.status === "submitting";
  const canSubmit = started && !completed && actionState.answerText.trim().length > 0 && !busy;

  return (
    <article className="interview-resource-card interview-resource-card--wide">
      <div className="interview-resource-card__header">
        <div>
          <span>Simulation</span>
          <h4>{started ? "Deterministic practice session" : "Start local simulation"}</h4>
        </div>
        <span className={`status-badge status-badge--${completed ? "live" : started ? "warn" : "muted"}`}>
          {completed ? "completed" : started ? "in progress" : "not started"}
        </span>
      </div>

      <div className="interview-simulation-notice">
        <strong>Scope lock</strong>
        <p>
          Answers are scored by deterministic local rules from stored evidence. No live research,
          external benchmark, or hidden LLM call is triggered by these controls.
        </p>
      </div>

      {actionState.error ? (
        <div className="interview-action-message interview-action-message--error">{actionState.error}</div>
      ) : null}
      {actionState.message ? (
        <div className="interview-action-message">{actionState.message}</div>
      ) : null}

      {!started ? (
        <div className="interview-simulation-start">
          <p>
            Start the simulation to generate local questions from the session context snapshot and
            unlock answer submission.
          </p>
          <button className="primary-action" type="button" disabled={busy} onClick={onStartSimulation}>
            {actionState.status === "starting" ? "Starting..." : "Start simulation"}
          </button>
        </div>
      ) : (
        <>
          <div className="interview-detail-grid">
            <div className="metric-chip">
              <span>Answered</span>
              <strong>{answered}</strong>
            </div>
            <div className="metric-chip">
              <span>Total</span>
              <strong>{total}</strong>
            </div>
            <div className="metric-chip">
              <span>Current score</span>
              <strong>{formatScore(session.overall_score)}</strong>
            </div>
          </div>

          {lastResponse ? (
            <div className="interview-simulation-last">
              <span>Last answer score</span>
              <strong>{formatScore(lastResponse.score)}</strong>
              <div className="interview-warning-list">
                {renderPills(stringArray(lastResponse.feedback.matched_keywords), "no matched keyword", "live")}
              </div>
            </div>
          ) : null}

          {completed ? (
            <div className="interview-empty-state">
              <strong>All simulation questions answered</strong>
              <p>Feedback below is computed from the stored local responses.</p>
            </div>
          ) : (
            <form
              className="interview-answer-form"
              onSubmit={(event) => {
                event.preventDefault();
                if (canSubmit) {
                  onSubmitAnswer();
                }
              }}
            >
              <div className="interview-current-question">
                <span>
                  Question {order + 1}
                  {category ? ` - ${humanize(category)}` : ""}
                </span>
                <strong>{text ?? "Question unavailable from local session state."}</strong>
                <div className="interview-warning-list">
                  {renderPills(keywords, "no stored keyword", "muted")}
                </div>
              </div>
              <label className="interview-answer-field">
                <span>Local answer draft</span>
                <textarea
                  value={actionState.answerText}
                  onChange={(event) => onAnswerChange(event.target.value)}
                  placeholder="Answer with context, action, result, and local evidence from the role or company."
                  rows={6}
                />
              </label>
              <div className="interview-simulation-actions">
                <button className="primary-action" type="submit" disabled={!canSubmit}>
                  {actionState.status === "submitting" ? "Submitting..." : "Submit answer"}
                </button>
                <span className="status-badge status-badge--muted">
                  {actionState.answerText.trim().length} chars
                </span>
              </div>
            </form>
          )}
        </>
      )}

      <div className="interview-section-list">
        <strong>Feedback</strong>
        <FeedbackSummary resource={feedback} />
      </div>
    </article>
  );
}

export function InterviewPrepPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [workspaceState, setWorkspaceState] = useState<WorkspaceState>({ status: "idle" });
  const [simulationActions, setSimulationActions] = useState<SimulationActionState>({
    status: "idle",
    answerText: "",
    message: null,
    error: null,
  });

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      try {
        const payload = await loadUpcomingInterviews();
        if (!active) {
          return;
        }
        startTransition(() => {
          setPageState({
            status: "ready",
            sessions: payload.data,
            total: payload.total,
            fetchedAt: refreshStamp(),
          });
        });
      } catch (error) {
        if (active) {
          setPageState({
            status: "error",
            message: error instanceof Error ? error.message : "Interview API request failed",
          });
        }
      }
    };

    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, INTERVIEW_REFRESH_MS);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    if (pageState.status !== "ready") {
      return;
    }
    if (pageState.sessions.length === 0) {
      setSelectedSessionId(null);
      return;
    }
    if (!selectedSessionId || !pageState.sessions.some((session) => session.id === selectedSessionId)) {
      setSelectedSessionId(pageState.sessions[0].id);
    }
  }, [pageState, selectedSessionId]);

  useEffect(() => {
    if (selectedSessionId === null) {
      setWorkspaceState({ status: "idle" });
      setSimulationActions({
        status: "idle",
        answerText: "",
        message: null,
        error: null,
      });
      return;
    }

    let active = true;
    setWorkspaceState({ status: "loading", sessionId: selectedSessionId });
    setSimulationActions({
      status: "idle",
      answerText: "",
      message: null,
      error: null,
    });

    loadWorkspace(selectedSessionId)
      .then((workspace) => {
        if (!active) {
          return;
        }
        startTransition(() => {
          setWorkspaceState({
            status: "ready",
            sessionId: selectedSessionId,
            fetchedAt: refreshStamp(),
            ...workspace,
          });
        });
      })
      .catch(() => {
        if (active) {
          setWorkspaceState({
            status: "ready",
            sessionId: selectedSessionId,
            fetchedAt: refreshStamp(),
            detail: { status: "error", message: "Session detail unavailable." },
            companyBrief: { status: "error", message: "Company brief unavailable." },
            salaryPrep: { status: "error", message: "Salary preparation unavailable." },
            techniques: { status: "error", message: "Interview techniques unavailable." },
            feedback: { status: "error", message: "Simulation feedback unavailable." },
          });
        }
      });

    return () => {
      active = false;
    };
  }, [selectedSessionId]);

  const refreshWorkspace = async (sessionId: number, message: string) => {
    const workspace = await loadWorkspace(sessionId);
    startTransition(() => {
      setWorkspaceState({
        status: "ready",
        sessionId,
        fetchedAt: refreshStamp(),
        ...workspace,
      });
      setSimulationActions(() => ({
        status: "idle",
        answerText: "",
        message,
        error: null,
      }));
    });
  };

  const handleStartSimulation = async () => {
    if (selectedSessionId === null) {
      return;
    }
    const sessionId = selectedSessionId;
    setSimulationActions((current) => ({
      ...current,
      status: "starting",
      message: null,
      error: null,
    }));
    try {
      const started = await startSimulation(sessionId);
      await refreshWorkspace(
        sessionId,
        started.first_question
          ? "Simulation started from stored local evidence."
          : "Simulation started; no first question was returned.",
      );
    } catch (error) {
      setSimulationActions((current) => ({
        ...current,
        status: "idle",
        error: errorMessage(error, "Simulation start failed."),
      }));
    }
  };

  const handleSubmitAnswer = async () => {
    if (selectedSessionId === null || simulationActions.answerText.trim().length === 0) {
      return;
    }
    const sessionId = selectedSessionId;
    const answerText = simulationActions.answerText.trim();
    setSimulationActions((current) => ({
      ...current,
      status: "submitting",
      message: null,
      error: null,
    }));
    try {
      const result = await submitSimulationAnswer(sessionId, answerText);
      await refreshWorkspace(
        sessionId,
        result.completed
          ? "Answer stored. Simulation completed and feedback is ready."
          : `Answer stored. Question ${result.answered + 1} is ready.`,
      );
    } catch (error) {
      setSimulationActions((current) => ({
        ...current,
        status: "idle",
        error: errorMessage(error, "Answer submission failed."),
      }));
    }
  };

  const selectedSession = useMemo(() => {
    if (pageState.status !== "ready" || selectedSessionId === null) {
      return null;
    }
    return pageState.sessions.find((session) => session.id === selectedSessionId) ?? null;
  }, [pageState, selectedSessionId]);

  const stats = useMemo(() => {
    if (pageState.status !== "ready") {
      return null;
    }
    const sessions = pageState.sessions;
    const warningCount = sessions.filter((session) => contextWarnings(session).length > 0).length;
    const inProgressCount = sessions.filter((session) => session.status === "in_progress").length;
    const scheduledCount = sessions.filter((session) => session.status === "scheduled").length;
    return {
      warningCount,
      inProgressCount,
      scheduledCount,
    };
  }, [pageState]);

  if (pageState.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Interview Prep</p>
          <h1>Loading upcoming sessions</h1>
          <p className="page-panel__description">
            The UI is reading the local interview queue from the existing API contract.
          </p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Interview Prep</p>
          <h1>Interview queue unavailable</h1>
          <p className="page-panel__description">{pageState.message}</p>
          <span className="status-badge status-badge--warn">API error</span>
        </div>
      </section>
    );
  }

  return (
    <section className="interview-page">
      <div className="interview-grid">
        <article className="dashboard-panel interview-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Interview Prep</p>
              <h3>Local coaching workspace</h3>
            </div>
            <span className="status-badge status-badge--muted">{formatTimestamp(pageState.fetchedAt)}</span>
          </div>
          <p>
            This page only uses stored local interview sessions and local evidence endpoints. It
            does not perform live research, external salary benchmarking, or hidden LLM calls.
          </p>
          <div className="interview-stats-grid">
            <div className="metric-chip">
              <span>Upcoming</span>
              <strong>{pageState.total}</strong>
            </div>
            <div className="metric-chip">
              <span>Scheduled</span>
              <strong>{stats?.scheduledCount ?? 0}</strong>
            </div>
            <div className="metric-chip">
              <span>In progress</span>
              <strong>{stats?.inProgressCount ?? 0}</strong>
            </div>
            <div className="metric-chip">
              <span>Warnings</span>
              <strong>{stats?.warningCount ?? 0}</strong>
            </div>
          </div>
        </article>

        <article className="dashboard-panel interview-list-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Queue</p>
              <h3>Upcoming sessions</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {pageState.sessions.length} loaded
            </span>
          </div>

          {pageState.sessions.length === 0 ? (
            <div className="interview-empty-state">
              <strong>No upcoming interview session</strong>
              <p>
                Schedule an interview through the existing backend contract before using this
                workspace.
              </p>
            </div>
          ) : (
            <div className="interview-session-list">
              {pageState.sessions.map((session) => (
                <button
                  className={
                    session.id === selectedSessionId
                      ? "interview-session-card interview-session-card--selected"
                      : "interview-session-card"
                  }
                  key={session.id}
                  type="button"
                  onClick={() => setSelectedSessionId(session.id)}
                >
                  <div className="interview-session-card__header">
                    <div>
                      <strong>{sessionCompanyName(session)}</strong>
                      <span>{sessionOpeningTitle(session)}</span>
                    </div>
                    <span className={`status-badge status-badge--${toneForSession(session)}`}>
                      {humanize(session.status)}
                    </span>
                  </div>
                  <div className="interview-session-card__meta">
                    <span>{formatTimestamp(session.scheduled_at)}</span>
                    <span>{humanize(session.interview_type)}</span>
                    <span>{session.question_count} questions</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel interview-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Selected session</p>
              <h3>{selectedSession ? sessionCompanyName(selectedSession) : "No session selected"}</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {shell.subscribedChannels.includes("interview") ? "interview channel" : "channel missing"}
            </span>
          </div>

          {selectedSession ? (
            <>
              <div className="interview-detail-grid">
                <div className="metric-chip">
                  <span>Session</span>
                  <strong>#{selectedSession.id}</strong>
                </div>
                <div className="metric-chip">
                  <span>Opening</span>
                  <strong>{selectedSession.opening_id ?? "n/a"}</strong>
                </div>
                <div className="metric-chip">
                  <span>Score</span>
                  <strong>{formatScore(selectedSession.overall_score)}</strong>
                </div>
              </div>
              <div className="interview-profile-summary">
                <span>Scope lock</span>
                <strong>No live research, no external salary benchmark, no hidden LLM call.</strong>
                <p>
                  The selected workspace below reads only existing session detail, company brief,
                  salary preparation, techniques, and feedback endpoints.
                </p>
              </div>
              <div className="interview-warning-list">
                {contextWarnings(selectedSession).length > 0 ? (
                  contextWarnings(selectedSession).map((warning) => (
                    <span className="status-badge status-badge--warn" key={warning}>
                      {humanize(warning)}
                    </span>
                  ))
                ) : (
                  <span className="status-badge status-badge--live">No stored context warning</span>
                )}
              </div>
            </>
          ) : (
            <div className="interview-empty-state">
              <strong>No local interview context selected</strong>
              <p>The richer workspace activates once a local upcoming session exists.</p>
            </div>
          )}
        </article>

        <article className="dashboard-panel interview-workspace-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Preparation workspace</p>
              <h3>Evidence, salary, techniques, simulation, and feedback</h3>
            </div>
            <span className="status-badge status-badge--muted">existing endpoints</span>
          </div>
          <Workspace
            state={workspaceState}
            simulationActions={simulationActions}
            onAnswerChange={(value) =>
              setSimulationActions((current) => ({
                ...current,
                answerText: value,
                error: null,
              }))
            }
            onStartSimulation={handleStartSimulation}
            onSubmitAnswer={handleSubmitAnswer}
          />
        </article>

        <article className="dashboard-panel interview-feed-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Realtime</p>
              <h3>Interview channel visibility</h3>
            </div>
            <span className={`status-badge status-badge--${shell.socketState === "open" ? "live" : "muted"}`}>
              {shell.socketState}
            </span>
          </div>
          <div className="interview-feed-list">
            {deferredMessages.filter((message) => message.type.startsWith("interview")).length > 0 ? (
              deferredMessages
                .filter((message) => message.type.startsWith("interview"))
                .slice(0, 5)
                .map((message) => (
                  <div className="interview-feed-item" key={`${message.type}-${message.timestamp}`}>
                    <strong>{message.type}</strong>
                    <span>{formatTimestamp(message.timestamp)}</span>
                  </div>
                ))
            ) : (
              <div className="interview-empty-state">
                <strong>No interview event received yet</strong>
                <p>The shell is subscribed; this panel stays silent until the backend emits events.</p>
              </div>
            )}
          </div>
        </article>
      </div>
    </section>
  );
}
