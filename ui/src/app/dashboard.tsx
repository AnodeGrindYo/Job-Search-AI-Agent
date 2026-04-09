import { useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext, type ShellOutletContext } from "./App";

type DashboardPayload = {
  counts: {
    openings: number;
    qualified: number;
    applied: number;
    responses: number;
    companies: number;
    sources: number;
    candidates: number;
  };
  machine_status: {
    state: string;
    auto_send_rate: number;
    response_rate: number;
    coverage_remote: number;
    coverage_onsite: number;
    coverage_countries: number;
  };
  deltas_since_last_cycle: {
    openings: number;
    qualified: number;
    applied: number;
    responses: number;
  };
  last_cycle: {
    workflow_run_id: number;
    workflow_name: string;
    status: string;
    started_at: string;
    finished_at: string | null;
    duration_seconds: number | null;
    triggered_by: string | null;
    dry_run: boolean;
    error_message: string | null;
    steps: Array<{
      step_name: string;
      status: string;
      duration_seconds: number | null;
    }>;
  } | null;
  worker_status: string;
};

type DashboardState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; payload: DashboardPayload; fetchedAt: string };

const REFRESH_INTERVAL_MS = 30000;

function formatCompactNumber(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    notation: value >= 1000 ? "compact" : "standard",
    maximumFractionDigits: value >= 1000 ? 1 : 0,
  }).format(value);
}

function formatPercent(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatDelta(value: number): string {
  if (value > 0) {
    return `+${value}`;
  }
  return `${value}`;
}

function formatDuration(durationSeconds: number | null): string {
  if (durationSeconds === null || durationSeconds <= 0) {
    return "n/a";
  }

  if (durationSeconds < 60) {
    return `${Math.round(durationSeconds)}s`;
  }

  const minutes = Math.floor(durationSeconds / 60);
  const seconds = Math.round(durationSeconds % 60);
  return `${minutes}m ${seconds.toString().padStart(2, "0")}s`;
}

function humanizeStepName(stepName: string): string {
  return stepName
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function machineTone(state: string): "live" | "muted" | "warn" {
  if (state === "running") {
    return "live";
  }
  if (state === "stopping") {
    return "warn";
  }
  return "muted";
}

function statusTone(status: string): "live" | "muted" | "warn" {
  if (status === "ok" || status === "completed" || status === "running") {
    return "live";
  }
  if (status === "error" || status === "failed" || status === "stop_requested") {
    return "warn";
  }
  return "muted";
}

function formatTimestamp(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : date.toLocaleTimeString("fr-FR", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });
}

function describeLiveMessage(message: ShellOutletContext["liveMessages"][number]): string {
  const data = message.data;
  if ("step" in data && typeof data.step === "string") {
    return humanizeStepName(data.step);
  }
  if ("step_name" in data && typeof data.step_name === "string") {
    return humanizeStepName(data.step_name);
  }
  if ("company_name" in data && typeof data.company_name === "string") {
    return data.company_name;
  }
  if ("opening_title" in data && typeof data.opening_title === "string") {
    return data.opening_title;
  }
  return "Event received";
}

function StatCard({
  label,
  value,
  delta,
  note,
}: {
  label: string;
  value: number;
  delta: number;
  note: string;
}) {
  return (
    <article className="stat-card">
      <p className="eyebrow">{label}</p>
      <strong>{formatCompactNumber(value)}</strong>
      <div className="stat-card__meta">
        <span className={delta > 0 ? "delta delta--up" : "delta"}>{formatDelta(delta)}</span>
        <span>{note}</span>
      </div>
    </article>
  );
}

export function DashboardPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [state, setState] = useState<DashboardState>({ status: "loading" });

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const payload = await apiClient.get<DashboardPayload>("/dashboard");
        if (!active) {
          return;
        }
        setState({
          status: "ready",
          payload,
          fetchedAt: new Date().toISOString(),
        });
      } catch (error) {
        if (!active) {
          return;
        }
        setState({
          status: "error",
          message: error instanceof Error ? error.message : "Dashboard request failed",
        });
      }
    };

    void load();
    const timer = window.setInterval(() => {
      void load();
    }, REFRESH_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const machineCardTone = useMemo(() => {
    if (state.status !== "ready") {
      return "muted";
    }
    return machineTone(state.payload.machine_status.state);
  }, [state]);

  if (state.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Dashboard</p>
          <h1>Loading live system overview</h1>
          <p className="page-panel__description">
            The dashboard is requesting counts, machine status, and the last workflow cycle.
          </p>
        </div>
      </section>
    );
  }

  if (state.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Dashboard</p>
          <h1>Dashboard unavailable</h1>
          <p className="page-panel__description">
            The dashboard contract did not return usable data.
          </p>
        </div>
        <div className="dashboard-error">
          <span className="status-badge status-badge--warn">API error</span>
          <p>{state.message}</p>
        </div>
      </section>
    );
  }

  const { payload, fetchedAt } = state;
  const { counts, deltas_since_last_cycle: deltas, last_cycle: lastCycle, machine_status: machine } =
    payload;

  return (
    <section className="dashboard-page">
      <div className="stats-grid">
        <StatCard
          label="Openings"
          value={counts.openings}
          delta={deltas.openings}
          note="tracked in the local database"
        />
        <StatCard
          label="Qualified"
          value={counts.qualified}
          delta={deltas.qualified}
          note="matching the current machine filters"
        />
        <StatCard
          label="Applied"
          value={counts.applied}
          delta={deltas.applied}
          note="started or sent beyond draft state"
        />
        <StatCard
          label="Responses"
          value={counts.responses}
          delta={deltas.responses}
          note="positive signal or response status"
        />
      </div>

      <div className="dashboard-grid">
        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Application machine</p>
              <h3>Current operating state</h3>
            </div>
            <span className={`status-badge status-badge--${machineCardTone}`}>
              {machine.state}
            </span>
          </div>

          <div className="metric-grid">
            <div className="metric-chip">
              <span>Worker</span>
              <strong>{payload.worker_status}</strong>
            </div>
            <div className="metric-chip">
              <span>Auto-send rate</span>
              <strong>{formatPercent(machine.auto_send_rate)}</strong>
            </div>
            <div className="metric-chip">
              <span>Response rate</span>
              <strong>{formatPercent(machine.response_rate)}</strong>
            </div>
            <div className="metric-chip">
              <span>Coverage countries</span>
              <strong>{machine.coverage_countries}</strong>
            </div>
          </div>

          <div className="machine-coverage">
            <div>
              <span>Remote openings covered</span>
              <strong>{machine.coverage_remote}</strong>
            </div>
            <div>
              <span>Onsite openings covered</span>
              <strong>{machine.coverage_onsite}</strong>
            </div>
            <div>
              <span>Companies mapped</span>
              <strong>{counts.companies}</strong>
            </div>
            <div>
              <span>Sources active</span>
              <strong>{counts.sources}</strong>
            </div>
          </div>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Last cycle</p>
              <h3>Most recent workflow run</h3>
            </div>
            <span
              className={`status-badge status-badge--${
                lastCycle ? statusTone(lastCycle.status) : "muted"
              }`}
            >
              {lastCycle ? lastCycle.status : "idle"}
            </span>
          </div>

          {lastCycle ? (
            <>
              <div className="cycle-summary">
                <div>
                  <span>Run</span>
                  <strong>#{lastCycle.workflow_run_id}</strong>
                </div>
                <div>
                  <span>Duration</span>
                  <strong>{formatDuration(lastCycle.duration_seconds)}</strong>
                </div>
                <div>
                  <span>Started</span>
                  <strong>{formatTimestamp(lastCycle.started_at)}</strong>
                </div>
                <div>
                  <span>Triggered by</span>
                  <strong>{lastCycle.triggered_by ?? "n/a"}</strong>
                </div>
              </div>

              <div className="step-list">
                {lastCycle.steps.map((step) => (
                  <div className="step-row" key={`${lastCycle.workflow_run_id}-${step.step_name}`}>
                    <div className="step-row__main">
                      <strong>{humanizeStepName(step.step_name)}</strong>
                      <span>{formatDuration(step.duration_seconds)}</span>
                    </div>
                    <span className={`status-badge status-badge--${statusTone(step.status)}`}>
                      {step.status}
                    </span>
                  </div>
                ))}
              </div>

              {lastCycle.error_message ? (
                <p className="dashboard-note dashboard-note--warn">{lastCycle.error_message}</p>
              ) : null}
            </>
          ) : (
            <p className="dashboard-note">
              No workflow cycle has been recorded yet. The dashboard will fill in as soon as the
              worker runs.
            </p>
          )}
        </article>

        <article className="dashboard-panel dashboard-panel--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Activity feed</p>
              <h3>Shared live WebSocket stream</h3>
            </div>
            <span className={`status-badge status-badge--${statusTone(shell.socketState)}`}>
              {shell.socketState}
            </span>
          </div>

          {deferredMessages.length > 0 ? (
            <div className="feed-list">
              {deferredMessages.map((message) => (
                <article className="feed-item" key={`${message.timestamp}-${message.type}`}>
                  <div className="feed-item__time">{formatTimestamp(message.timestamp)}</div>
                  <div className="feed-item__body">
                    <strong>{message.type}</strong>
                    <p>{describeLiveMessage(message)}</p>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <p className="dashboard-note">
              Waiting for live workflow, discovery, or application events on the shared socket.
            </p>
          )}
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Coverage</p>
              <h3>Geography and prospecting footprint</h3>
            </div>
            <span className="status-badge status-badge--muted">SQLite source of truth</span>
          </div>

          <div className="coverage-stack">
            <div className="coverage-row">
              <span>Toulouse / onsite-compatible footprint</span>
              <strong>{machine.coverage_onsite}</strong>
            </div>
            <div className="coverage-row">
              <span>Remote-friendly openings</span>
              <strong>{machine.coverage_remote}</strong>
            </div>
            <div className="coverage-row">
              <span>Countries represented in candidates</span>
              <strong>{machine.coverage_countries}</strong>
            </div>
            <div className="coverage-row">
              <span>Source candidates tracked</span>
              <strong>{counts.candidates}</strong>
            </div>
          </div>

          <p className="dashboard-footnote">
            Dashboard data refreshed at {formatTimestamp(fetchedAt)} from <code>/api/v1/dashboard</code>.
          </p>
        </article>
      </div>
    </section>
  );
}
