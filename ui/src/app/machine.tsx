import { useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext, type ShellOutletContext } from "./App";
import {
  DEFAULT_WORKFLOW_START_PRESET,
  type WorkflowStartPreset,
  readWorkflowStartPreset,
} from "./workflow-presets";

type WorkflowStatusPayload = {
  running: boolean;
  pid: number | null;
  started_at: string | null;
  stop_requested: boolean;
  current_cycle: number | null;
  current_step: string | null;
  uptime_seconds: number | null;
  workflow_run_status: string | null;
};

type WorkflowRunDetail = {
  id: number;
  workflow_name: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  duration_seconds: number | null;
  triggered_by: string | null;
  dry_run: boolean;
  summary: Record<string, unknown> | null;
  error_message: string | null;
  steps: Array<{
    id: number;
    step_name: string;
    status: string;
    started_at: string;
    finished_at: string | null;
    duration_seconds: number | null;
    summary: Record<string, unknown> | null;
    error_message: string | null;
  }>;
};

type MachinePageState =
  | { status: "loading" }
  | {
      status: "ready";
      workflowStatus: WorkflowStatusPayload;
      latestRun: WorkflowRunDetail | null;
      fetchedAt: string;
    }
  | { status: "error"; message: string };

type WorkflowActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

type LogFilter = "all" | "workflow" | "discovery" | "applications" | "machine";

const MACHINE_REFRESH_INTERVAL_MS = 10000;
const WORKFLOW_STEPS = [
  "seed_discovery",
  "source_expansion",
  "candidate_promotion",
  "crawl_openings",
  "qualification",
  "company_evidence_harvest",
  "company_intelligence",
  "motivation_letters",
  "master_tracker_refresh",
  "sheets_sync",
] as const;

function humanizeStepName(stepName: string): string {
  return stepName
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function statusTone(status: string | null): "live" | "muted" | "warn" {
  if (status === "ok" || status === "completed" || status === "running" || status === "starting") {
    return "live";
  }
  if (
    status === "error" ||
    status === "failed" ||
    status === "stop_requested" ||
    status === "stopping"
  ) {
    return "warn";
  }
  return "muted";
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

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "n/a";
  }
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : date.toLocaleTimeString("fr-FR", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });
}

function formatUptime(seconds: number | null): string {
  if (seconds === null || seconds < 0) {
    return "n/a";
  }
  return formatDuration(seconds);
}

function inferLogFilter(message: ShellOutletContext["liveMessages"][number]): LogFilter {
  const [prefix] = message.type.split(".");
  if (prefix === "cycle" || prefix === "step" || prefix === "connection" || prefix === "subscription") {
    return "workflow";
  }
  if (prefix === "opening" || prefix === "source" || prefix === "company") {
    return "discovery";
  }
  if (prefix === "application") {
    return "applications";
  }
  if (prefix === "followup" || prefix === "machine") {
    return "machine";
  }
  return "workflow";
}

function describeEvent(message: ShellOutletContext["liveMessages"][number]): string {
  const data = message.data;
  if ("step" in data && typeof data.step === "string") {
    return humanizeStepName(data.step);
  }
  if ("step_name" in data && typeof data.step_name === "string") {
    return humanizeStepName(data.step_name);
  }
  if ("run_id" in data && typeof data.run_id === "number") {
    return `Run #${data.run_id}`;
  }
  if ("application_id" in data && typeof data.application_id === "number") {
    return `Application #${data.application_id}`;
  }
  if ("opening_id" in data && typeof data.opening_id === "number") {
    return `Opening #${data.opening_id}`;
  }
  return "Live event";
}

function normalizeActionDetail(payload: unknown): string {
  if (payload && typeof payload === "object") {
    return JSON.stringify(payload);
  }
  if (typeof payload === "string") {
    return payload;
  }
  return "No additional details";
}

async function loadMachineData(): Promise<{
  workflowStatus: WorkflowStatusPayload;
  latestRun: WorkflowRunDetail | null;
}> {
  const workflowStatus = await apiClient.get<WorkflowStatusPayload>("/workflow/status");
  try {
    const latestRun = await apiClient.get<WorkflowRunDetail>("/workflow/runs/latest");
    return { workflowStatus, latestRun };
  } catch (error) {
    if (error instanceof Error && error.message.includes("404")) {
      return { workflowStatus, latestRun: null };
    }
    throw error;
  }
}

export function MachinePage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [pageState, setPageState] = useState<MachinePageState>({ status: "loading" });
  const [actionState, setActionState] = useState<WorkflowActionState>({ status: "idle" });
  const [controlMode, setControlMode] = useState<"autopilot" | "step">("autopilot");
  const [selectedStep, setSelectedStep] =
    useState<(typeof WORKFLOW_STEPS)[number]>("seed_discovery");
  const [stepDryRun, setStepDryRun] = useState(true);
  const [logFilter, setLogFilter] = useState<LogFilter>("all");

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      try {
        const payload = await loadMachineData();
        if (!active) {
          return;
        }
        setPageState({
          status: "ready",
          workflowStatus: payload.workflowStatus,
          latestRun: payload.latestRun,
          fetchedAt: new Date().toISOString(),
        });
      } catch (error) {
        if (!active) {
          return;
        }
        setPageState({
          status: "error",
          message: error instanceof Error ? error.message : "Machine request failed",
        });
      }
    };

    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, MACHINE_REFRESH_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const filteredLogs = useMemo(() => {
    return deferredMessages.filter((message) => {
      if (logFilter === "all") {
        return true;
      }
      return inferLogFilter(message) === logFilter;
    });
  }, [deferredMessages, logFilter]);

  const timelineRows = useMemo(() => {
    if (pageState.status !== "ready") {
      return WORKFLOW_STEPS.map((stepName, index) => ({
        stepName,
        status: index === 0 ? "idle" : "pending",
        durationSeconds: null,
        note: "Waiting for workflow data",
      }));
    }

    const latestStepMap = new Map(
      (pageState.latestRun?.steps ?? []).map((step) => [step.step_name, step]),
    );
    return WORKFLOW_STEPS.map((stepName) => {
      const latestStep = latestStepMap.get(stepName);
      if (pageState.workflowStatus.running && pageState.workflowStatus.current_step === stepName) {
        return {
          stepName,
          status: "running",
          durationSeconds: latestStep?.duration_seconds ?? null,
          note: "Current live step",
        };
      }
      if (latestStep) {
        return {
          stepName,
          status: latestStep.status,
          durationSeconds: latestStep.duration_seconds,
          note: latestStep.error_message ?? "Last recorded state",
        };
      }
      return {
        stepName,
        status: "pending",
        durationSeconds: null,
        note: "Not executed in the latest run",
      };
    });
  }, [pageState]);

  const handleRefresh = async () => {
    setActionState({ status: "running", label: "Refreshing", detail: "Reloading workflow state" });
    try {
      const payload = await loadMachineData();
      setPageState({
        status: "ready",
        workflowStatus: payload.workflowStatus,
        latestRun: payload.latestRun,
        fetchedAt: new Date().toISOString(),
      });
      setActionState({ status: "ok", label: "Refresh complete", detail: "Workflow state updated" });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Refresh failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  };

  const handleStart = async () => {
    setActionState({ status: "running", label: "Starting", detail: "Booting autopilot worker" });
    try {
      const preset = readWorkflowStartPreset(DEFAULT_WORKFLOW_START_PRESET);
      const payload = await apiClient.post<WorkflowStartPreset, Record<string, unknown>>(
        "/workflow/start",
        preset,
      );
      setActionState({
        status: "ok",
        label: "Autopilot started",
        detail: normalizeActionDetail(payload),
      });
      await handleRefresh();
    } catch (error) {
      setActionState({
        status: "error",
        label: "Start failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  };

  const handleStop = async () => {
    setActionState({
      status: "running",
      label: "Stop requested",
      detail: "Asking the worker to stop gracefully",
    });
    try {
      const payload = await apiClient.post<Record<string, never>, Record<string, unknown>>(
        "/workflow/stop",
        {},
      );
      setActionState({
        status: "ok",
        label: "Graceful stop requested",
        detail: normalizeActionDetail(payload),
      });
      await handleRefresh();
    } catch (error) {
      setActionState({
        status: "error",
        label: "Stop failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  };

  const handleRunStep = async () => {
    setActionState({
      status: "running",
      label: "Running single step",
      detail: `Executing ${humanizeStepName(selectedStep)}`,
    });
    try {
      const preset = readWorkflowStartPreset(DEFAULT_WORKFLOW_START_PRESET);
      const payload = await apiClient.post<
        { step_name: string; dry_run: boolean } & typeof DEFAULT_WORKFLOW_START_PRESET,
        Record<string, unknown>
      >("/workflow/step", {
        ...preset,
        step_name: selectedStep,
        dry_run: stepDryRun,
      });
      setActionState({
        status: "ok",
        label: `Step ${humanizeStepName(selectedStep)} completed`,
        detail: normalizeActionDetail(payload),
      });
      await handleRefresh();
    } catch (error) {
      setActionState({
        status: "error",
        label: "Single step failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  };

  if (pageState.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Machine</p>
          <h1>Loading workflow control room</h1>
          <p className="page-panel__description">
            The machine page is requesting the workflow status and the latest run detail.
          </p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Machine</p>
          <h1>Workflow control unavailable</h1>
          <p className="page-panel__description">
            The machine page could not load the workflow API contract.
          </p>
        </div>
        <div className="dashboard-error">
          <span className="status-badge status-badge--warn">API error</span>
          <p>{pageState.message}</p>
        </div>
      </section>
    );
  }

  const { workflowStatus, latestRun, fetchedAt } = pageState;

  return (
    <section className="machine-page">
      <div className="machine-grid">
        <article className="dashboard-panel machine-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Workflow control</p>
              <h3>Autopilot and step-by-step execution</h3>
            </div>
            <span className={`status-badge status-badge--${statusTone(workflowStatus.workflow_run_status)}`}>
              {workflowStatus.running ? "running" : workflowStatus.stop_requested ? "stopping" : "idle"}
            </span>
          </div>

          <div className="machine-status-grid">
            <div className="metric-chip">
              <span>Current cycle</span>
              <strong>{workflowStatus.current_cycle ? `#${workflowStatus.current_cycle}` : "n/a"}</strong>
            </div>
            <div className="metric-chip">
              <span>Current step</span>
              <strong>
                {workflowStatus.current_step ? humanizeStepName(workflowStatus.current_step) : "Idle"}
              </strong>
            </div>
            <div className="metric-chip">
              <span>Uptime</span>
              <strong>{formatUptime(workflowStatus.uptime_seconds)}</strong>
            </div>
            <div className="metric-chip">
              <span>PID</span>
              <strong>{workflowStatus.pid ?? "n/a"}</strong>
            </div>
          </div>

          <div className="control-mode-toggle">
            <button
              type="button"
              className={controlMode === "autopilot" ? "control-pill control-pill--active" : "control-pill"}
              onClick={() => setControlMode("autopilot")}
            >
              Autopilot
            </button>
            <button
              type="button"
              className={controlMode === "step" ? "control-pill control-pill--active" : "control-pill"}
              onClick={() => setControlMode("step")}
            >
              Step mode
            </button>
          </div>

          {controlMode === "autopilot" ? (
            <div className="control-actions">
              <button
                type="button"
                className="primary-action"
                disabled={workflowStatus.running || actionState.status === "running"}
                onClick={() => void handleStart()}
              >
                Start autopilot
              </button>
              <button
                type="button"
                className="secondary-action"
                disabled={(!workflowStatus.running && !workflowStatus.stop_requested) || actionState.status === "running"}
                onClick={() => void handleStop()}
              >
                Stop graceful
              </button>
              <button
                type="button"
                className="secondary-action"
                disabled={actionState.status === "running"}
                onClick={() => void handleRefresh()}
              >
                Refresh state
              </button>
            </div>
          ) : (
            <div className="step-control-panel">
              <label className="field">
                <span>Step</span>
                <select
                  value={selectedStep}
                  onChange={(event) =>
                    setSelectedStep(event.target.value as (typeof WORKFLOW_STEPS)[number])
                  }
                >
                  {WORKFLOW_STEPS.map((stepName) => (
                    <option key={stepName} value={stepName}>
                      {humanizeStepName(stepName)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="checkbox-field">
                <input
                  type="checkbox"
                  checked={stepDryRun}
                  onChange={(event) => setStepDryRun(event.target.checked)}
                />
                <span>Dry run single-step execution</span>
              </label>
              <div className="control-actions">
                <button
                  type="button"
                  className="primary-action"
                  disabled={workflowStatus.running || actionState.status === "running"}
                  onClick={() => void handleRunStep()}
                >
                  Run selected step
                </button>
                <button
                  type="button"
                  className="secondary-action"
                  disabled={actionState.status === "running"}
                  onClick={() => void handleRefresh()}
                >
                  Refresh state
                </button>
              </div>
            </div>
          )}

          <div className={`action-banner action-banner--${actionState.status === "error" ? "error" : actionState.status === "ok" ? "ok" : "neutral"}`}>
            <strong>
              {actionState.status === "idle" ? "No pending action" : actionState.label}
            </strong>
            <span>
              {actionState.status === "idle"
                ? "Use autopilot or step mode to control the worker."
                : actionState.detail}
            </span>
          </div>

          <p className="dashboard-footnote">
            Autopilot starts reuse the browser-local presets saved from <code>/settings</code>.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Pipeline timeline</p>
              <h3>Ordered workflow steps</h3>
            </div>
            <span className="status-badge status-badge--muted">{WORKFLOW_STEPS.length} tracked steps</span>
          </div>

          <div className="timeline-list">
            {timelineRows.map((row, index) => (
              <div className="timeline-item" key={row.stepName}>
                <div className={`timeline-marker timeline-marker--${statusTone(row.status)}`} />
                <div className="timeline-body">
                  <div className="timeline-body__header">
                    <strong>
                      {index + 1}. {humanizeStepName(row.stepName)}
                    </strong>
                    <span className={`status-badge status-badge--${statusTone(row.status)}`}>
                      {row.status}
                    </span>
                  </div>
                  <p>{row.note}</p>
                  <small>{formatDuration(row.durationSeconds)}</small>
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Latest recorded cycle</p>
              <h3>Run summary and step outcomes</h3>
            </div>
            <span className={`status-badge status-badge--${statusTone(latestRun?.status ?? null)}`}>
              {latestRun?.status ?? "no run"}
            </span>
          </div>

          {latestRun ? (
            <>
              <div className="cycle-summary">
                <div>
                  <span>Run</span>
                  <strong>#{latestRun.id}</strong>
                </div>
                <div>
                  <span>Duration</span>
                  <strong>{formatDuration(latestRun.duration_seconds)}</strong>
                </div>
                <div>
                  <span>Started</span>
                  <strong>{formatTimestamp(latestRun.started_at)}</strong>
                </div>
                <div>
                  <span>Mode</span>
                  <strong>{latestRun.dry_run ? "dry run" : "live"}</strong>
                </div>
              </div>

              <div className="step-list">
                {latestRun.steps.map((step) => (
                  <div className="step-row" key={step.id}>
                    <div className="step-row__main">
                      <strong>{humanizeStepName(step.step_name)}</strong>
                      <span>{step.error_message ?? formatDuration(step.duration_seconds)}</span>
                    </div>
                    <span className={`status-badge status-badge--${statusTone(step.status)}`}>
                      {step.status}
                    </span>
                  </div>
                ))}
              </div>

              {latestRun.error_message ? (
                <p className="dashboard-note dashboard-note--warn">{latestRun.error_message}</p>
              ) : null}
            </>
          ) : (
            <p className="dashboard-note">
              No workflow run has been recorded yet. Start the worker or execute a single step to
              populate this panel.
            </p>
          )}
        </article>

        <article className="dashboard-panel dashboard-panel--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Detailed logs</p>
              <h3>Filterable live event stream</h3>
            </div>
            <label className="field field--inline">
              <span>Filter</span>
              <select value={logFilter} onChange={(event) => setLogFilter(event.target.value as LogFilter)}>
                <option value="all">All</option>
                <option value="workflow">Workflow</option>
                <option value="discovery">Discovery</option>
                <option value="applications">Applications</option>
                <option value="machine">Machine</option>
              </select>
            </label>
          </div>

          {filteredLogs.length > 0 ? (
            <div className="feed-list">
              {filteredLogs.map((message) => (
                <article className="feed-item" key={`${message.timestamp}-${message.type}`}>
                  <div className="feed-item__time">{formatTimestamp(message.timestamp)}</div>
                  <div className="feed-item__body">
                    <strong>{message.type}</strong>
                    <p>{describeEvent(message)}</p>
                  </div>
                  <span className={`status-badge status-badge--${statusTone(inferLogFilter(message))}`}>
                    {inferLogFilter(message)}
                  </span>
                </article>
              ))}
            </div>
          ) : (
            <p className="dashboard-note">
              No live event matches the current filter yet. The page reuses the shared WebSocket
              stream from the shell.
            </p>
          )}

          <p className="dashboard-footnote">
            Workflow data refreshed at {formatTimestamp(fetchedAt)} from <code>/api/v1/workflow/*</code>.
          </p>
        </article>
      </div>
    </section>
  );
}
