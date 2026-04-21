import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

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

type UpcomingInterviewsPayload = {
  data: InterviewSession[];
  total: number;
  limit: number;
  offset: number;
};

type PageState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | {
      status: "ready";
      sessions: InterviewSession[];
      total: number;
      fetchedAt: string;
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

function toneForSession(session: InterviewSession): "live" | "muted" | "warn" {
  if (contextWarnings(session).length > 0) {
    return "warn";
  }
  if (session.status === "in_progress") {
    return "live";
  }
  return "muted";
}

async function loadUpcomingInterviews(): Promise<UpcomingInterviewsPayload> {
  const query = new URLSearchParams({
    limit: String(INTERVIEW_FETCH_LIMIT),
    offset: "0",
  });
  return apiClient.get<UpcomingInterviewsPayload>(`/interview/upcoming?${query.toString()}`);
}

export function InterviewPrepPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);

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
            This page only uses stored local interview sessions. Company briefs, salary prep, and
            simulation controls are intentionally deferred to the next slices.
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
                  This slice proves route wiring and queue visibility. Rich company brief, salary
                  preparation, and simulation controls remain tracked follow-up work in this item.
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
