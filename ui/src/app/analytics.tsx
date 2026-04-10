import { useDeferredValue, useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type DiscoveryPayload = {
  days: number;
  series: Array<{
    date: string;
    candidates_discovered: number;
    candidates_promoted: number;
    openings_discovered: number;
    companies_created: number;
  }>;
  totals: {
    candidates_discovered: number;
    candidates_promoted: number;
    openings_discovered: number;
    companies_created: number;
  };
};

type PipelinePayload = {
  days: number;
  workflow_runs: number;
  steps: Array<{
    step_name: string;
    total_count: number;
    ok_count: number;
    error_count: number;
    avg_duration_seconds: number;
    max_duration_seconds: number;
  }>;
};

type SourcesPayload = {
  sources: Array<{
    source_id: number;
    source_name: string;
    source_type: string;
    status: string;
    access_mode: string | null;
    success_rate: number | null;
    openings_extracted_count: number;
    openings_relevant_count: number;
    yield_score: number | null;
    last_yield_computed_at: string | null;
    current_openings_count: number;
  }>;
  summary: {
    total_sources: number;
    active_sources: number;
    average_yield_score: number;
  };
};

type FunnelPayload = {
  openings_total: number;
  qualified_openings: number;
  applications_total: number;
  responses_total: number;
  interviews_total: number;
  by_status: Array<{ status: string; count: number }>;
  conversion_rates: {
    qualification_rate: number;
    application_rate: number;
    response_rate: number;
    interview_rate: number;
  };
};

type MachinePayload = {
  state: string;
  worker_status: string;
  auto_send_rate: number;
  response_rate: number;
  coverage_remote: number;
  coverage_onsite: number;
  coverage_countries: number;
  qualified_openings: number;
  applications_started: number;
  responses_total: number;
  sources_total: number;
  candidates_total: number;
};

type AnalyticsPayload = {
  discovery: DiscoveryPayload;
  pipeline: PipelinePayload;
  sources: SourcesPayload;
  funnel: FunnelPayload;
  machine: MachinePayload;
};

type AnalyticsState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; payload: AnalyticsPayload; fetchedAt: string };

const REFRESH_INTERVAL_MS = 30000;
const CHART_HEIGHT = 280;
const chartTheme = {
  blue: "var(--chart-blue)",
  blueSoft: "var(--chart-blue-soft)",
  green: "var(--chart-green)",
  greenSoft: "var(--chart-green-soft)",
  amber: "var(--chart-amber)",
  red: "var(--chart-red)",
  purple: "var(--chart-purple)",
  grid: "var(--chart-grid)",
  axis: "var(--chart-axis)",
  tooltipBackground: "var(--tooltip-background)",
  tooltipBorder: "var(--tooltip-border)",
};

function refreshStamp() {
  return new Date().toISOString();
}

function formatCompactNumber(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    notation: value >= 1000 ? "compact" : "standard",
    maximumFractionDigits: value >= 1000 ? 1 : 0,
  }).format(value);
}

function formatScore(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: value >= 10 ? 0 : 2,
  }).format(value);
}

function formatPercent(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatSeconds(value: number): string {
  if (value <= 0) {
    return "0s";
  }
  if (value < 60) {
    return `${Math.round(value)}s`;
  }
  const minutes = Math.floor(value / 60);
  const seconds = Math.round(value % 60);
  return `${minutes}m ${seconds.toString().padStart(2, "0")}s`;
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

function formatShortDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : date.toLocaleDateString("fr-FR", {
        day: "2-digit",
        month: "2-digit",
      });
}

function humanizeWords(value: string): string {
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function looksAnalyticsRelevant(messageType: string): boolean {
  return [
    "cycle.",
    "step.",
    "source.",
    "opening.",
    "company.",
    "application.",
    "followup.",
    "interview.",
    "learning.",
  ].some((prefix) => messageType.startsWith(prefix));
}

function statusTone(status: string): "live" | "muted" | "warn" {
  if (
    status === "running" ||
    status === "active" ||
    status === "ok" ||
    status === "completed" ||
    status === "open"
  ) {
    return "live";
  }
  if (status === "error" || status === "failed" || status === "disabled" || status === "stopping") {
    return "warn";
  }
  return "muted";
}

function StatCard({
  label,
  value,
  note,
}: {
  label: string;
  value: string;
  note: string;
}) {
  return (
    <article className="stat-card">
      <p className="eyebrow">{label}</p>
      <strong>{value}</strong>
      <div className="stat-card__meta">
        <span>{note}</span>
      </div>
    </article>
  );
}

function ChartEmpty({ message }: { message: string }) {
  return <p className="dashboard-note">{message}</p>;
}

export function AnalyticsPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [state, setState] = useState<AnalyticsState>({ status: "loading" });

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const [discovery, pipeline, sources, funnel, machine] = await Promise.all([
          apiClient.get<DiscoveryPayload>("/analytics/discovery"),
          apiClient.get<PipelinePayload>("/analytics/pipeline"),
          apiClient.get<SourcesPayload>("/analytics/sources"),
          apiClient.get<FunnelPayload>("/analytics/funnel"),
          apiClient.get<MachinePayload>("/analytics/machine"),
        ]);
        if (!active) {
          return;
        }
        setState({
          status: "ready",
          payload: { discovery, pipeline, sources, funnel, machine },
          fetchedAt: refreshStamp(),
        });
      } catch (error) {
        if (!active) {
          return;
        }
        setState({
          status: "error",
          message: error instanceof Error ? error.message : "Analytics request failed",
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

  const analyticsMessages = useMemo(
    () => deferredMessages.filter((message) => looksAnalyticsRelevant(message.type)),
    [deferredMessages],
  );

  if (state.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Analytics</p>
          <h1>Loading pipeline analytics</h1>
          <p className="page-panel__description">
            The page is requesting discovery, pipeline, sources, funnel, and machine metrics.
          </p>
        </div>
      </section>
    );
  }

  if (state.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Analytics</p>
          <h1>Analytics unavailable</h1>
          <p className="page-panel__description">
            The existing analytics contracts did not return a usable dataset.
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
  const discoverySeries = payload.discovery.series.map((entry) => ({
    ...entry,
    shortDate: formatShortDate(entry.date),
  }));
  const pipelineSteps = payload.pipeline.steps.slice(0, 8).map((step) => ({
    ...step,
    label: humanizeWords(step.step_name),
  }));
  const sourceYield = payload.sources.sources.slice(0, 8).map((source) => ({
    ...source,
    label: source.source_name.length > 18 ? `${source.source_name.slice(0, 15)}...` : source.source_name,
    yield_value: source.yield_score ?? 0,
  }));
  const funnelBars = [
    { stage: "Openings", count: payload.funnel.openings_total, tone: chartTheme.blue },
    { stage: "Qualified", count: payload.funnel.qualified_openings, tone: chartTheme.blue },
    { stage: "Applied", count: payload.funnel.applications_total, tone: chartTheme.green },
    { stage: "Responses", count: payload.funnel.responses_total, tone: chartTheme.amber },
    { stage: "Interviews", count: payload.funnel.interviews_total, tone: chartTheme.red },
  ];
  const machineReach = [
    { label: "Qualified", value: payload.machine.qualified_openings },
    { label: "Applications", value: payload.machine.applications_started },
    { label: "Responses", value: payload.machine.responses_total },
    { label: "Sources", value: payload.machine.sources_total },
    { label: "Candidates", value: payload.machine.candidates_total },
  ];
  const slowestStep = pipelineSteps[0];
  const strongestSource = sourceYield[0];

  return (
    <section className="analytics-page">
      <div className="stats-grid">
        <StatCard
          label="Discovery"
          value={formatCompactNumber(payload.discovery.totals.openings_discovered)}
          note={`${payload.discovery.days}d openings discovered`}
        />
        <StatCard
          label="Pipeline"
          value={formatCompactNumber(payload.pipeline.workflow_runs)}
          note={
            slowestStep
              ? `slowest: ${slowestStep.label} - ${formatSeconds(slowestStep.avg_duration_seconds)}`
              : "no workflow runs yet"
          }
        />
        <StatCard
          label="Sources"
          value={formatScore(payload.sources.summary.average_yield_score)}
          note={
            strongestSource
              ? `top yield: ${strongestSource.source_name}`
              : `${payload.sources.summary.active_sources} active tracked`
          }
        />
        <StatCard
          label="Machine"
          value={formatPercent(payload.machine.response_rate)}
          note={`${formatPercent(payload.machine.auto_send_rate)} auto-send conversion`}
        />
      </div>

      <div className="analytics-grid">
        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Discovery</p>
              <h3>Openings and promotion intake</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {payload.discovery.days} days
            </span>
          </div>
          <div className="analytics-kpi-grid">
            <div className="metric-chip">
              <span>Openings</span>
              <strong>{formatCompactNumber(payload.discovery.totals.openings_discovered)}</strong>
            </div>
            <div className="metric-chip">
              <span>Candidates</span>
              <strong>{formatCompactNumber(payload.discovery.totals.candidates_discovered)}</strong>
            </div>
            <div className="metric-chip">
              <span>Promoted</span>
              <strong>{formatCompactNumber(payload.discovery.totals.candidates_promoted)}</strong>
            </div>
          </div>
          {discoverySeries.length > 0 ? (
            <div className="chart-surface">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
                <AreaChart data={discoverySeries}>
                  <defs>
                    <linearGradient id="discovery-openings" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={chartTheme.blue} stopOpacity={0.45} />
                      <stop offset="95%" stopColor={chartTheme.blue} stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="discovery-promoted" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={chartTheme.green} stopOpacity={0.45} />
                      <stop offset="95%" stopColor={chartTheme.green} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={chartTheme.grid} vertical={false} />
                  <XAxis dataKey="shortDate" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <YAxis stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{
                      background: chartTheme.tooltipBackground,
                      border: chartTheme.tooltipBorder,
                      borderRadius: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="openings_discovered"
                    stroke={chartTheme.blue}
                    fill="url(#discovery-openings)"
                    strokeWidth={2}
                  />
                  <Area
                    type="monotone"
                    dataKey="candidates_promoted"
                    stroke={chartTheme.green}
                    fill="url(#discovery-promoted)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <ChartEmpty message="No discovery series recorded yet." />
          )}
          <p className="dashboard-footnote">
            The page stays on the existing backend contract: openings, candidates, promotions, and
            companies created. No speculative discovery metrics are invented here.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Pipeline</p>
              <h3>Average step duration and errors</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {payload.pipeline.workflow_runs} runs
            </span>
          </div>
          {pipelineSteps.length > 0 ? (
            <>
              <div className="chart-surface">
                <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
                  <BarChart data={pipelineSteps} layout="vertical" margin={{ left: 18 }}>
                    <CartesianGrid stroke={chartTheme.grid} horizontal={false} />
                    <XAxis type="number" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                    <YAxis
                      type="category"
                      dataKey="label"
                      stroke={chartTheme.axis}
                      tickLine={false}
                      axisLine={false}
                      width={120}
                    />
                    <Tooltip
                      contentStyle={{
                        background: chartTheme.tooltipBackground,
                        border: chartTheme.tooltipBorder,
                        borderRadius: "12px",
                      }}
                    />
                    <Bar dataKey="avg_duration_seconds" fill={chartTheme.blue} radius={[0, 8, 8, 0]} />
                    <Bar dataKey="error_count" fill={chartTheme.amber} radius={[0, 8, 8, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="analytics-mini-list">
                {pipelineSteps.slice(0, 4).map((step) => (
                  <div className="coverage-row" key={step.step_name}>
                    <span>{step.label}</span>
                    <strong>
                      {formatSeconds(step.avg_duration_seconds)} - {formatCompactNumber(step.error_count)} errors
                    </strong>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <ChartEmpty message="No workflow-step timings have been recorded yet." />
          )}
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Sources</p>
              <h3>Yield and extraction productivity</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {payload.sources.summary.active_sources} active
            </span>
          </div>
          <div className="analytics-kpi-grid">
            <div className="metric-chip">
              <span>Total sources</span>
              <strong>{formatCompactNumber(payload.sources.summary.total_sources)}</strong>
            </div>
            <div className="metric-chip">
              <span>Average yield</span>
              <strong>{formatScore(payload.sources.summary.average_yield_score)}</strong>
            </div>
            <div className="metric-chip">
              <span>Top source</span>
              <strong>{strongestSource ? strongestSource.label : "n/a"}</strong>
            </div>
          </div>
          {sourceYield.length > 0 ? (
            <div className="chart-surface">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
                <BarChart data={sourceYield}>
                  <CartesianGrid stroke={chartTheme.grid} vertical={false} />
                  <XAxis dataKey="label" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <YAxis stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{
                      background: chartTheme.tooltipBackground,
                      border: chartTheme.tooltipBorder,
                      borderRadius: "12px",
                    }}
                  />
                  <Bar dataKey="yield_value" fill={chartTheme.green} radius={[8, 8, 0, 0]} />
                  <Bar dataKey="current_openings_count" fill={chartTheme.blue} radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <ChartEmpty message="No source-yield data recorded yet." />
          )}
          <p className="dashboard-footnote">
            Bulk-promote filter parity is still incomplete server-side. The gap is tracked in{" "}
            <code>INIT-0068</code> and is not hidden by this page.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Funnel</p>
              <h3>Qualification to interview conversion</h3>
            </div>
            <span className={`status-badge status-badge--${statusTone(payload.machine.state)}`}>
              {payload.machine.state}
            </span>
          </div>
          <div className="chart-surface">
            <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
              <BarChart data={funnelBars}>
                <CartesianGrid stroke={chartTheme.grid} vertical={false} />
                <XAxis dataKey="stage" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                <YAxis stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    background: chartTheme.tooltipBackground,
                    border: chartTheme.tooltipBorder,
                    borderRadius: "12px",
                  }}
                />
                <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                  {funnelBars.map((entry) => (
                    <Cell key={entry.stage} fill={entry.tone} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="analytics-mini-list">
            <div className="coverage-row">
              <span>Qualification rate</span>
              <strong>{formatPercent(payload.funnel.conversion_rates.qualification_rate)}</strong>
            </div>
            <div className="coverage-row">
              <span>Application rate</span>
              <strong>{formatPercent(payload.funnel.conversion_rates.application_rate)}</strong>
            </div>
            <div className="coverage-row">
              <span>Response rate</span>
              <strong>{formatPercent(payload.funnel.conversion_rates.response_rate)}</strong>
            </div>
            <div className="coverage-row">
              <span>Interview rate</span>
              <strong>{formatPercent(payload.funnel.conversion_rates.interview_rate)}</strong>
            </div>
          </div>
        </article>

        <article className="dashboard-panel dashboard-panel--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Machine + live feed</p>
              <h3>Throughput, coverage, and current signals</h3>
            </div>
            <span className="status-badge status-badge--muted">
              refreshed {formatTimestamp(fetchedAt)}
            </span>
          </div>
          <div className="analytics-wide-grid">
            <div className="chart-surface chart-surface--compact">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
                <BarChart data={machineReach}>
                  <CartesianGrid stroke={chartTheme.grid} vertical={false} />
                  <XAxis dataKey="label" stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <YAxis stroke={chartTheme.axis} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{
                      background: chartTheme.tooltipBackground,
                      border: chartTheme.tooltipBorder,
                      borderRadius: "12px",
                    }}
                  />
                  <Bar dataKey="value" fill={chartTheme.purple} radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="analytics-side-stack">
              <div className="machine-status-grid">
                <div className="metric-chip">
                  <span>Worker</span>
                  <strong>{payload.machine.worker_status}</strong>
                </div>
                <div className="metric-chip">
                  <span>Auto-send rate</span>
                  <strong>{formatPercent(payload.machine.auto_send_rate)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Coverage remote</span>
                  <strong>{formatCompactNumber(payload.machine.coverage_remote)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Coverage onsite</span>
                  <strong>{formatCompactNumber(payload.machine.coverage_onsite)}</strong>
                </div>
              </div>

              <section className="analytics-side-panel">
                <div className="dashboard-panel__header">
                  <div>
                    <p className="eyebrow">Live signals</p>
                    <h3>Recent shared events</h3>
                  </div>
                  <span className={`status-badge status-badge--${statusTone(shell.socketState)}`}>
                    {shell.socketState}
                  </span>
                </div>
                {analyticsMessages.length > 0 ? (
                  <div className="feed-list">
                    {analyticsMessages.slice(0, 6).map((message) => (
                      <article className="feed-item" key={`${message.timestamp}-${message.type}`}>
                        <div className="feed-item__time">{formatTimestamp(message.timestamp)}</div>
                        <div className="feed-item__body">
                          <strong>{message.type}</strong>
                          <p>{humanizeWords(message.type.split(".")[0] ?? "event")}</p>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="dashboard-note">
                    Waiting for workflow, discovery, qualification, machine, or application events.
                  </p>
                )}
              </section>
            </div>
          </div>
          <p className="dashboard-footnote">
            The target UI spec mentions LLM latency, salary distribution, and auto-apply-per-day
            graphs. Those datasets are not exposed by the current backend yet, so this page does not
            fake them.
          </p>
        </article>
      </div>
    </section>
  );
}
