import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type SourceListItem = {
  id: number;
  source_name: string;
  root_url: string | null;
  source_type: string;
  access_mode: string | null;
  query_template: string | null;
  parser_name: string | null;
  status: string;
  success_rate: number | null;
  last_checked_at: string | null;
  next_check_at: string | null;
  notes: string | null;
  openings_extracted_count: number;
  openings_relevant_count: number;
  yield_score: number | null;
  last_yield_computed_at: string | null;
  openings_count: number;
  promoted_candidates_count: number;
  has_planning_override: boolean;
};

type SourcePlanningOverride = {
  source_id: number;
  crawl_priority: string | null;
  source_classification: string | null;
  target_page_type: string | null;
  target_scope: string | null;
  parser_strategy: string | null;
  pagination_expectation: string | null;
  notes: string[] | null;
  todos: string[] | null;
};

type SourceDetail = SourceListItem & {
  planning_override: SourcePlanningOverride | null;
};

type Candidate = {
  id: number;
  discovered_url: string;
  source_name: string | null;
  source_type_candidate: string | null;
  domain: string | null;
  title_hint: string | null;
  description_hint: string | null;
  remote_friendly_hint: boolean | null;
  confidence_score: number | null;
  is_promotable: boolean;
  promotion_reason: string | null;
  rejection_reason: string | null;
  promoted_source_id: number | null;
  llm_score: number | null;
  llm_reasoning: string | null;
  llm_site_type: string | null;
  llm_geography: string | null;
  llm_job_domain: string | null;
  updated_at: string;
  promoted_source_name: string | null;
};

type SourcesPayload = { data: SourceListItem[]; total: number; limit: number; offset: number };
type CandidatesPayload = { data: Candidate[]; total: number; limit: number; offset: number };
type BulkPromoteResult = {
  candidates_seen: number;
  candidates_eligible: number;
  candidates_promoted: number;
  candidates_skipped_existing: number;
  candidates_skipped_already_promoted: number;
  candidates_rejected: number;
};

type SourceState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; items: SourceListItem[]; total: number; fetchedAt: string };
type CandidateState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; items: Candidate[]; total: number; fetchedAt: string };
type DetailState<T> =
  | { status: "idle" }
  | { status: "loading"; id: number }
  | { status: "error"; id: number; message: string }
  | { status: "ready"; id: number; item: T; fetchedAt: string };
type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

const REFRESH_MS = 30000;

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "n/a";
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
  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: value > 10 ? 0 : 2,
  }).format(value);
}

function formatPercent(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 0,
  }).format(value);
}

function truncate(value: string | null, maxLength = 110): string {
  if (!value) {
    return "n/a";
  }
  return value.length > maxLength ? `${value.slice(0, maxLength - 3)}...` : value;
}

function parseTextItems(value: string): string[] | null {
  const items = value
    .split(/\r?\n|;/)
    .map((item) => item.trim())
    .filter(Boolean);
  return items.length > 0 ? items : null;
}

function refreshStamp() {
  return new Date().toISOString();
}

async function loadSources(params: {
  sourceType: string;
  status: string;
  accessMode: string;
  sort: string;
  order: string;
}): Promise<SourcesPayload> {
  const query = new URLSearchParams();
  if (params.sourceType.trim()) {
    query.set("source_type", params.sourceType.trim());
  }
  if (params.status.trim()) {
    query.set("status", params.status.trim());
  }
  if (params.accessMode.trim()) {
    query.set("access_mode", params.accessMode.trim());
  }
  query.set("sort", params.sort);
  query.set("order", params.order);
  query.set("limit", "40");
  query.set("offset", "0");
  return apiClient.get<SourcesPayload>(`/sources?${query.toString()}`);
}

async function loadCandidates(params: {
  sourceType: string;
  promotable: string;
  promoted: string;
  domain: string;
  minConfidence: string;
  minLlmScore: string;
  sort: string;
  order: string;
}): Promise<CandidatesPayload> {
  const query = new URLSearchParams();
  if (params.sourceType.trim()) {
    query.set("source_type", params.sourceType.trim());
  }
  if (params.promotable !== "all") {
    query.set("is_promotable", params.promotable === "yes" ? "true" : "false");
  }
  if (params.promoted !== "all") {
    query.set("promoted", params.promoted === "yes" ? "true" : "false");
  }
  if (params.domain.trim()) {
    query.set("domain", params.domain.trim());
  }
  if (params.minConfidence.trim()) {
    query.set("min_confidence", params.minConfidence.trim());
  }
  if (params.minLlmScore.trim()) {
    query.set("min_llm_score", params.minLlmScore.trim());
  }
  query.set("sort", params.sort);
  query.set("order", params.order);
  query.set("limit", "60");
  query.set("offset", "0");
  return apiClient.get<CandidatesPayload>(`/candidates?${query.toString()}`);
}

export function SourcesPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [sourceSearch, setSourceSearch] = useState("");
  const deferredSourceSearch = useDeferredValue(sourceSearch);
  const [sourceType, setSourceType] = useState("");
  const [sourceStatus, setSourceStatus] = useState("");
  const [sourceAccessMode, setSourceAccessMode] = useState("");
  const [sourceSort, setSourceSort] = useState("yield_score");
  const [sourceOrder, setSourceOrder] = useState("desc");
  const [candidateType, setCandidateType] = useState("");
  const [candidatePromotable, setCandidatePromotable] = useState("yes");
  const [candidatePromoted, setCandidatePromoted] = useState("no");
  const [candidateDomain, setCandidateDomain] = useState("");
  const [candidateMinConfidence, setCandidateMinConfidence] = useState("");
  const [candidateMinLlmScore, setCandidateMinLlmScore] = useState("");
  const [candidateSort, setCandidateSort] = useState("llm_score");
  const [candidateOrder, setCandidateOrder] = useState("desc");
  const [sourcesState, setSourcesState] = useState<SourceState>({ status: "loading" });
  const [candidatesState, setCandidatesState] = useState<CandidateState>({ status: "loading" });
  const [selectedSourceId, setSelectedSourceId] = useState<number | null>(null);
  const [selectedCandidateId, setSelectedCandidateId] = useState<number | null>(null);
  const [sourceDetailState, setSourceDetailState] = useState<DetailState<SourceDetail>>({
    status: "idle",
  });
  const [candidateDetailState, setCandidateDetailState] = useState<DetailState<Candidate>>({
    status: "idle",
  });
  const [planningDraft, setPlanningDraft] = useState({
    crawl_priority: "",
    source_classification: "",
    target_page_type: "",
    target_scope: "",
    parser_strategy: "",
    pagination_expectation: "",
    notes: "",
    todos: "",
  });
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const payload = await loadSources({
          sourceType,
          status: sourceStatus,
          accessMode: sourceAccessMode,
          sort: sourceSort,
          order: sourceOrder,
        });
        if (!active) {
          return;
        }
        startTransition(() => {
          setSourcesState({
            status: "ready",
            items: payload.data,
            total: payload.total,
            fetchedAt: refreshStamp(),
          });
        });
        setSelectedSourceId((current) => {
          if (payload.data.length === 0) {
            return null;
          }
          if (current !== null && payload.data.some((item) => item.id === current)) {
            return current;
          }
          return payload.data[0].id;
        });
      } catch (error) {
        if (active) {
          setSourcesState({
            status: "error",
            message: error instanceof Error ? error.message : "Sources request failed",
          });
        }
      }
    };
    void load();
    const timer = window.setInterval(() => {
      void load();
    }, REFRESH_MS);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [sourceAccessMode, sourceOrder, sourceSort, sourceStatus, sourceType]);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const payload = await loadCandidates({
          sourceType: candidateType,
          promotable: candidatePromotable,
          promoted: candidatePromoted,
          domain: candidateDomain,
          minConfidence: candidateMinConfidence,
          minLlmScore: candidateMinLlmScore,
          sort: candidateSort,
          order: candidateOrder,
        });
        if (!active) {
          return;
        }
        startTransition(() => {
          setCandidatesState({
            status: "ready",
            items: payload.data,
            total: payload.total,
            fetchedAt: refreshStamp(),
          });
        });
        setSelectedCandidateId((current) => {
          if (payload.data.length === 0) {
            return null;
          }
          if (current !== null && payload.data.some((item) => item.id === current)) {
            return current;
          }
          return payload.data[0].id;
        });
      } catch (error) {
        if (active) {
          setCandidatesState({
            status: "error",
            message: error instanceof Error ? error.message : "Candidates request failed",
          });
        }
      }
    };
    void load();
    const timer = window.setInterval(() => {
      void load();
    }, REFRESH_MS);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [
    candidateDomain,
    candidateMinConfidence,
    candidateMinLlmScore,
    candidateOrder,
    candidatePromotable,
    candidatePromoted,
    candidateSort,
    candidateType,
  ]);

  useEffect(() => {
    if (selectedSourceId === null) {
      setSourceDetailState({ status: "idle" });
      return;
    }
    let active = true;
    setSourceDetailState({ status: "loading", id: selectedSourceId });
    apiClient
      .get<SourceDetail>(`/sources/${selectedSourceId}`)
      .then((item) => {
        if (!active) {
          return;
        }
        setSourceDetailState({ status: "ready", id: selectedSourceId, item, fetchedAt: refreshStamp() });
        const override = item.planning_override;
        setPlanningDraft({
          crawl_priority: override?.crawl_priority ?? "",
          source_classification: override?.source_classification ?? "",
          target_page_type: override?.target_page_type ?? "",
          target_scope: override?.target_scope ?? "",
          parser_strategy: override?.parser_strategy ?? "",
          pagination_expectation: override?.pagination_expectation ?? "",
          notes: override?.notes?.join("\n") ?? "",
          todos: override?.todos?.join("\n") ?? "",
        });
      })
      .catch((error) => {
        if (active) {
          setSourceDetailState({
            status: "error",
            id: selectedSourceId,
            message: error instanceof Error ? error.message : "Source detail request failed",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [selectedSourceId]);

  useEffect(() => {
    if (selectedCandidateId === null) {
      setCandidateDetailState({ status: "idle" });
      return;
    }
    let active = true;
    setCandidateDetailState({ status: "loading", id: selectedCandidateId });
    apiClient
      .get<Candidate>(`/candidates/${selectedCandidateId}`)
      .then((item) => {
        if (active) {
          setCandidateDetailState({
            status: "ready",
            id: selectedCandidateId,
            item,
            fetchedAt: refreshStamp(),
          });
        }
      })
      .catch((error) => {
        if (active) {
          setCandidateDetailState({
            status: "error",
            id: selectedCandidateId,
            message: error instanceof Error ? error.message : "Candidate detail request failed",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [selectedCandidateId]);

  const visibleSources = useMemo(() => {
    if (sourcesState.status !== "ready") {
      return [];
    }
    const term = deferredSourceSearch.trim().toLowerCase();
    if (!term) {
      return sourcesState.items;
    }
    return sourcesState.items.filter((item) =>
      [item.source_name, item.root_url, item.source_type, item.notes, item.parser_name, item.query_template]
        .join(" ")
        .toLowerCase()
        .includes(term),
    );
  }, [deferredSourceSearch, sourcesState]);

  const sourceLiveMessages = useMemo(
    () =>
      deferredMessages
        .filter((message) => {
          const data = message.data as Record<string, unknown>;
          return (
            data.source_id === selectedSourceId ||
            message.type.includes("source") ||
            message.type.includes("crawl") ||
            message.type.includes("discovery")
          );
        })
        .slice(0, 6),
    [deferredMessages, selectedSourceId],
  );

  const candidateLiveMessages = useMemo(
    () =>
      deferredMessages
        .filter((message) => {
          const data = message.data as Record<string, unknown>;
          return (
            data.candidate_id === selectedCandidateId ||
            message.type.includes("candidate") ||
            message.type.includes("promotion") ||
            message.type.includes("discovery")
          );
        })
        .slice(0, 6),
    [deferredMessages, selectedCandidateId],
  );

  const sourceStats =
    sourcesState.status === "ready"
      ? {
          active: sourcesState.items.filter((item) =>
            ["active", "seed", "discovered", "promoted"].includes(item.status),
          ).length,
          overrides: sourcesState.items.filter((item) => item.has_planning_override).length,
          relevant: sourcesState.items.reduce((sum, item) => sum + item.openings_relevant_count, 0),
        }
      : null;

  const candidateStats =
    candidatesState.status === "ready"
      ? {
          promotable: candidatesState.items.filter((item) => item.is_promotable).length,
          promoted: candidatesState.items.filter((item) => item.promoted_source_id !== null).length,
          qualified: candidatesState.items.filter((item) => (item.llm_score ?? 0) >= 0.6).length,
        }
      : null;

  async function refreshSource(id: number) {
    const item = await apiClient.get<SourceDetail>(`/sources/${id}`);
    setSourceDetailState({ status: "ready", id, item, fetchedAt: refreshStamp() });
    setSourcesState((current) =>
      current.status !== "ready"
        ? current
        : { ...current, items: current.items.map((entry) => (entry.id === id ? item : entry)) },
    );
  }

  async function refreshCandidate(id: number) {
    const item = await apiClient.get<Candidate>(`/candidates/${id}`);
    setCandidateDetailState({ status: "ready", id, item, fetchedAt: refreshStamp() });
    setCandidatesState((current) =>
      current.status !== "ready"
        ? current
        : { ...current, items: current.items.map((entry) => (entry.id === id ? item : entry)) },
    );
  }

  async function handleSourceStatus(status: "active" | "disabled") {
    if (sourceDetailState.status !== "ready") {
      return;
    }
    setActionState({
      status: "running",
      label: "Updating source status",
      detail: `Switching ${sourceDetailState.item.source_name} to ${status}.`,
    });
    try {
      await apiClient.patch<{ status: string }, SourceDetail>(
        `/sources/${sourceDetailState.item.id}/status`,
        { status },
      );
      await refreshSource(sourceDetailState.item.id);
      setActionState({ status: "ok", label: "Source updated", detail: `Status set to ${status}.` });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Source update failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handleForceCrawl() {
    if (sourceDetailState.status !== "ready") {
      return;
    }
    setActionState({
      status: "running",
      label: "Running crawl",
      detail: `Triggering bounded crawl for ${sourceDetailState.item.source_name}.`,
    });
    try {
      await apiClient.post<{ dry_run: boolean; enable_llm_extraction: boolean }, { requested_source_id: number }>(
        `/sources/${sourceDetailState.item.id}/crawl`,
        { dry_run: false, enable_llm_extraction: false },
      );
      await refreshSource(sourceDetailState.item.id);
      setActionState({ status: "ok", label: "Crawl finished", detail: "Source crawl completed." });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Crawl failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handleSavePlanning() {
    if (sourceDetailState.status !== "ready") {
      return;
    }
    setActionState({
      status: "running",
      label: "Saving planning override",
      detail: `Updating planning hints for ${sourceDetailState.item.source_name}.`,
    });
    try {
      await apiClient.put<
        {
          crawl_priority: string | null;
          source_classification: string | null;
          target_page_type: string | null;
          target_scope: string | null;
          parser_strategy: string | null;
          pagination_expectation: string | null;
          notes: string[] | null;
          todos: string[] | null;
        },
        SourceDetail
      >(`/sources/${sourceDetailState.item.id}/planning`, {
        crawl_priority: planningDraft.crawl_priority.trim() || null,
        source_classification: planningDraft.source_classification.trim() || null,
        target_page_type: planningDraft.target_page_type.trim() || null,
        target_scope: planningDraft.target_scope.trim() || null,
        parser_strategy: planningDraft.parser_strategy.trim() || null,
        pagination_expectation: planningDraft.pagination_expectation.trim() || null,
        notes: parseTextItems(planningDraft.notes),
        todos: parseTextItems(planningDraft.todos),
      });
      await refreshSource(sourceDetailState.item.id);
      setActionState({ status: "ok", label: "Planning updated", detail: "Planning override saved." });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Planning update failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handlePromoteCandidate() {
    if (candidateDetailState.status !== "ready") {
      return;
    }
    setActionState({
      status: "running",
      label: "Promoting candidate",
      detail: `Creating a source from candidate #${candidateDetailState.item.id}.`,
    });
    try {
      await apiClient.post<Record<string, never>, { result: string; candidate: Candidate }>(
        `/candidates/${candidateDetailState.item.id}/promote`,
        {},
      );
      await refreshCandidate(candidateDetailState.item.id);
      setActionState({ status: "ok", label: "Candidate promoted", detail: "Promotion completed." });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Promotion failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handleBulkPromote() {
    setActionState({
      status: "running",
      label: "Bulk promotion",
      detail: "Promoting the current backend-supported candidate cohort.",
    });
    try {
      const result = await apiClient.post<
        {
          promotable_only: boolean;
          min_confidence: number | null;
          min_llm_score: number | null;
          source_type_candidate: string | null;
          limit: number | null;
          dry_run: boolean;
        },
        BulkPromoteResult
      >("/candidates/bulk-promote", {
        promotable_only: candidatePromotable !== "no",
        min_confidence: candidateMinConfidence.trim() ? Number(candidateMinConfidence) : null,
        min_llm_score: candidateMinLlmScore.trim() ? Number(candidateMinLlmScore) : null,
        source_type_candidate: candidateType.trim() || null,
        limit: 25,
        dry_run: false,
      });
      setActionState({
        status: "ok",
        label: "Bulk promotion completed",
        detail: `${result.candidates_promoted} promoted, ${result.candidates_skipped_existing} existing, ${result.candidates_rejected} rejected.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Bulk promotion failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  return (
    <section className="sources-page">
      <article className="dashboard-panel sources-hero">
        <div className="dashboard-panel__header">
          <div>
            <p className="eyebrow">Sources</p>
            <h3>Crawler inventory and promotion queue</h3>
          </div>
          <span className="status-badge status-badge--muted">
            {sourcesState.status === "ready" ? `${visibleSources.length} visible / ${sourcesState.total}` : "loading"}
          </span>
        </div>
        <div className="stats-grid">
          <div className="stat-card">
            <strong>{sourceStats ? sourceStats.active : "-"}</strong>
            <div className="stat-card__meta">
              <span>Crawl-eligible sources</span>
              <span className="delta">{sourceStats ? `${sourceStats.overrides} overrides` : "pending"}</span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{sourceStats ? sourceStats.relevant : "-"}</strong>
            <div className="stat-card__meta">
              <span>Relevant openings extracted</span>
              <span className="delta">{sourcesState.status === "ready" ? "registry live" : "pending"}</span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{candidateStats ? candidateStats.promotable : "-"}</strong>
            <div className="stat-card__meta">
              <span>Promotable candidates</span>
              <span className="delta">{candidateStats ? `${candidateStats.qualified} LLM-qualified` : "pending"}</span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{candidateStats ? candidateStats.promoted : "-"}</strong>
            <div className="stat-card__meta">
              <span>Already promoted</span>
              <span className="delta">{shell.socketState}</span>
            </div>
          </div>
        </div>

        <div className="sources-toolbar">
          <label className="field sources-field sources-field--search">
            <span>Search</span>
            <input
              type="search"
              value={sourceSearch}
              onChange={(event) => setSourceSearch(event.target.value)}
              placeholder="name, url, parser, notes"
            />
          </label>
          <label className="field sources-field">
            <span>Source type</span>
            <input
              type="text"
              value={sourceType}
              onChange={(event) => setSourceType(event.target.value)}
              placeholder="job_board, ats, company"
            />
          </label>
          <label className="field sources-field">
            <span>Status</span>
            <input
              type="text"
              value={sourceStatus}
              onChange={(event) => setSourceStatus(event.target.value)}
              placeholder="active, disabled, pending"
            />
          </label>
          <label className="field sources-field">
            <span>Access</span>
            <input
              type="text"
              value={sourceAccessMode}
              onChange={(event) => setSourceAccessMode(event.target.value)}
              placeholder="rss, html, api"
            />
          </label>
          <label className="field sources-field">
            <span>Sort</span>
            <select value={sourceSort} onChange={(event) => setSourceSort(event.target.value)}>
              <option value="yield_score">Yield</option>
              <option value="success_rate">Success</option>
              <option value="source_name">Name</option>
              <option value="source_type">Type</option>
              <option value="status">Status</option>
            </select>
          </label>
          <label className="field sources-field">
            <span>Order</span>
            <select value={sourceOrder} onChange={(event) => setSourceOrder(event.target.value)}>
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </label>
        </div>
      </article>

      <div className="sources-grid">
        <article className="dashboard-panel sources-table-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Registry</p>
              <h3>Source queue</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {sourcesState.status === "ready" ? formatTimestamp(sourcesState.fetchedAt) : "loading"}
            </span>
          </div>
          {sourcesState.status === "loading" ? (
            <p className="dashboard-note">Loading source registry from `/api/v1/sources`.</p>
          ) : sourcesState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">API error</span>
              <p>{sourcesState.message}</p>
            </div>
          ) : visibleSources.length === 0 ? (
            <p className="dashboard-note">No source matched the current filters.</p>
          ) : (
            <div className="sources-table">
              {visibleSources.map((source) => (
                <button
                  type="button"
                  key={source.id}
                  className={source.id === selectedSourceId ? "sources-row sources-row--selected" : "sources-row"}
                  onClick={() => setSelectedSourceId(source.id)}
                >
                  <div className="sources-row__main">
                    <div className="sources-row__title">
                      <strong>{source.source_name}</strong>
                      <span>{source.source_type}</span>
                    </div>
                    <p>{truncate(source.root_url ?? source.query_template ?? source.notes)}</p>
                    <div className="sources-row__chips">
                      <span className="status-badge status-badge--muted">
                        {source.access_mode ?? "access n/a"}
                      </span>
                      {source.has_planning_override ? (
                        <span className="status-badge status-badge--live">override</span>
                      ) : null}
                    </div>
                  </div>
                  <div className="sources-row__meta">
                    <span
                      className={`status-badge status-badge--${source.status === "disabled" ? "warn" : "live"}`}
                    >
                      {source.status}
                    </span>
                    <div className="sources-row__scores">
                      <span>Yield {formatScore(source.yield_score)}</span>
                      <span>Success {formatPercent(source.success_rate)}</span>
                    </div>
                    <small>
                      {source.openings_relevant_count}/{source.openings_extracted_count} relevant
                    </small>
                  </div>
                </button>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel sources-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Detail</p>
              <h3>Source operations panel</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {sourceDetailState.status === "ready" ? `#${sourceDetailState.item.id}` : "select a source"}
            </span>
          </div>
          {sourceDetailState.status === "idle" ? (
            <p className="dashboard-note">
              Select a source to inspect yield, planning override, and bounded crawl actions.
            </p>
          ) : sourceDetailState.status === "loading" ? (
            <p className="dashboard-note">Loading source detail and planning override.</p>
          ) : sourceDetailState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">Detail error</span>
              <p>{sourceDetailState.message}</p>
            </div>
          ) : (
            <>
              <div className="sources-summary">
                <div className="sources-summary__identity">
                  <strong>{sourceDetailState.item.source_name}</strong>
                  <span>{sourceDetailState.item.root_url ?? "root url n/a"}</span>
                </div>
                <div className="sources-summary__chips">
                  <span className="status-badge status-badge--muted">
                    checked {formatTimestamp(sourceDetailState.item.last_checked_at)}
                  </span>
                  <span
                    className={`status-badge status-badge--${sourceDetailState.item.status === "disabled" ? "warn" : "live"}`}
                  >
                    {sourceDetailState.item.status}
                  </span>
                </div>
              </div>

              <div className="sources-metric-grid">
                <div className="metric-chip">
                  <span>Yield score</span>
                  <strong>{formatScore(sourceDetailState.item.yield_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Success rate</span>
                  <strong>{formatPercent(sourceDetailState.item.success_rate)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Relevant openings</span>
                  <strong>{sourceDetailState.item.openings_relevant_count}</strong>
                </div>
                <div className="metric-chip">
                  <span>Promoted candidates</span>
                  <strong>{sourceDetailState.item.promoted_candidates_count}</strong>
                </div>
              </div>

              <div className="sources-section-grid">
                <section className="sources-section">
                  <div className="sources-section__header">
                    <h4>Profile</h4>
                    <small>{sourceDetailState.item.source_type}</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Access mode</span>
                      <strong>{sourceDetailState.item.access_mode ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Parser</span>
                      <strong>{sourceDetailState.item.parser_name ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Next check</span>
                      <strong>{formatTimestamp(sourceDetailState.item.next_check_at)}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Yield updated</span>
                      <strong>{formatTimestamp(sourceDetailState.item.last_yield_computed_at)}</strong>
                    </div>
                  </div>
                  <p className="dashboard-note">
                    {sourceDetailState.item.query_template ??
                      sourceDetailState.item.notes ??
                      "No query template or notes stored."}
                  </p>
                </section>

                <section className="sources-section">
                  <div className="sources-section__header">
                    <h4>Bounded actions</h4>
                    <small>Existing source mutation APIs only</small>
                  </div>
                  <div className="control-actions">
                    <button type="button" className="primary-action" onClick={() => { void handleForceCrawl(); }} disabled={actionState.status === "running"}>
                      Force crawl
                    </button>
                    <button type="button" className="secondary-action" onClick={() => { void handleSourceStatus("active"); }} disabled={actionState.status === "running"}>
                      Set active
                    </button>
                    <button type="button" className="secondary-action" onClick={() => { void handleSourceStatus("disabled"); }} disabled={actionState.status === "running"}>
                      Disable
                    </button>
                    <button type="button" className="secondary-action" onClick={() => { void refreshSource(sourceDetailState.item.id); }} disabled={actionState.status === "running"}>
                      Refresh detail
                    </button>
                  </div>
                </section>
              </div>

              <section className="sources-section">
                <div className="sources-section__header">
                  <h4>Planning override</h4>
                  <small>Uses `PUT /api/v1/sources/{'{id}'}/planning`</small>
                </div>
                <div className="sources-toolbar sources-toolbar--planning">
                  <label className="field sources-field">
                    <span>Crawl priority</span>
                    <input
                      type="text"
                      value={planningDraft.crawl_priority}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, crawl_priority: event.target.value }))
                      }
                      placeholder="high, medium, low"
                    />
                  </label>
                  <label className="field sources-field">
                    <span>Classification</span>
                    <input
                      type="text"
                      value={planningDraft.source_classification}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, source_classification: event.target.value }))
                      }
                      placeholder="ats, company-site, aggregator"
                    />
                  </label>
                  <label className="field sources-field">
                    <span>Page type</span>
                    <input
                      type="text"
                      value={planningDraft.target_page_type}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, target_page_type: event.target.value }))
                      }
                      placeholder="jobs-list, job-detail"
                    />
                  </label>
                  <label className="field sources-field">
                    <span>Scope</span>
                    <input
                      type="text"
                      value={planningDraft.target_scope}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, target_scope: event.target.value }))
                      }
                      placeholder="toulouse, remote, global"
                    />
                  </label>
                  <label className="field sources-field">
                    <span>Parser strategy</span>
                    <input
                      type="text"
                      value={planningDraft.parser_strategy}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, parser_strategy: event.target.value }))
                      }
                      placeholder="crawl4ai-html, feed-first"
                    />
                  </label>
                  <label className="field sources-field">
                    <span>Pagination</span>
                    <input
                      type="text"
                      value={planningDraft.pagination_expectation}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, pagination_expectation: event.target.value }))
                      }
                      placeholder="single-page, paginated"
                    />
                  </label>
                </div>
                <div className="sources-section-grid">
                  <label className="field companies-notes-field">
                    <span>Notes</span>
                    <textarea
                      value={planningDraft.notes}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, notes: event.target.value }))
                      }
                      rows={4}
                      placeholder="one note per line"
                    />
                  </label>
                  <label className="field companies-notes-field">
                    <span>Todos</span>
                    <textarea
                      value={planningDraft.todos}
                      onChange={(event) =>
                        setPlanningDraft((current) => ({ ...current, todos: event.target.value }))
                      }
                      rows={4}
                      placeholder="one todo per line"
                    />
                  </label>
                </div>
                <div className="control-actions">
                  <button type="button" className="primary-action" onClick={() => { void handleSavePlanning(); }} disabled={actionState.status === "running"}>
                    Save override
                  </button>
                </div>
              </section>

              <section className="sources-section">
                <div className="sources-section__header">
                  <h4>Live feed</h4>
                  <small>{shell.socketState}</small>
                </div>
                {sourceLiveMessages.length > 0 ? (
                  <div className="feed-list">
                    {sourceLiveMessages.map((message) => (
                      <article className="feed-item" key={`${message.timestamp}-${message.type}`}>
                        <div className="feed-item__time">
                          {new Date(message.timestamp).toLocaleTimeString("fr-FR")}
                        </div>
                        <div className="feed-item__body">
                          <strong>{message.type}</strong>
                          <p>{JSON.stringify(message.data)}</p>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="dashboard-note">Waiting for source or discovery events for this row.</p>
                )}
              </section>
            </>
          )}
        </article>
      </div>

      <article className="dashboard-panel sources-hero">
        <div className="dashboard-panel__header">
          <div>
            <p className="eyebrow">Candidates</p>
            <h3>Promotion intake</h3>
          </div>
          <span className="status-badge status-badge--muted">
            {candidatesState.status === "ready" ? formatTimestamp(candidatesState.fetchedAt) : "loading"}
          </span>
        </div>
        <div className="sources-toolbar sources-toolbar--candidates">
          <label className="field sources-field">
            <span>Candidate type</span>
            <input type="text" value={candidateType} onChange={(event) => setCandidateType(event.target.value)} placeholder="job_board, company, ats" />
          </label>
          <label className="field sources-field">
            <span>Promotable</span>
            <select value={candidatePromotable} onChange={(event) => setCandidatePromotable(event.target.value)}>
              <option value="yes">Yes only</option>
              <option value="no">No only</option>
              <option value="all">All</option>
            </select>
          </label>
          <label className="field sources-field">
            <span>Promoted</span>
            <select value={candidatePromoted} onChange={(event) => setCandidatePromoted(event.target.value)}>
              <option value="no">Not yet</option>
              <option value="yes">Already promoted</option>
              <option value="all">All</option>
            </select>
          </label>
          <label className="field sources-field">
            <span>Domain</span>
            <input type="text" value={candidateDomain} onChange={(event) => setCandidateDomain(event.target.value)} placeholder="jobs.example.com" />
          </label>
          <label className="field sources-field">
            <span>Min confidence</span>
            <input type="number" min="0" max="1" step="0.05" value={candidateMinConfidence} onChange={(event) => setCandidateMinConfidence(event.target.value)} placeholder="0.60" />
          </label>
          <label className="field sources-field">
            <span>Min LLM score</span>
            <input type="number" min="0" max="1" step="0.05" value={candidateMinLlmScore} onChange={(event) => setCandidateMinLlmScore(event.target.value)} placeholder="0.70" />
          </label>
          <label className="field sources-field">
            <span>Sort</span>
            <select value={candidateSort} onChange={(event) => setCandidateSort(event.target.value)}>
              <option value="llm_score">LLM score</option>
              <option value="confidence_score">Confidence</option>
              <option value="updated_at">Updated at</option>
              <option value="created_at">Created at</option>
              <option value="domain">Domain</option>
            </select>
          </label>
          <label className="field sources-field">
            <span>Order</span>
            <select value={candidateOrder} onChange={(event) => setCandidateOrder(event.target.value)}>
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </label>
        </div>
      </article>

      <div className="sources-grid">
        <article className="dashboard-panel sources-table-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Queue</p>
              <h3>Candidate shortlist</h3>
            </div>
            <button type="button" className="primary-action" onClick={() => { void handleBulkPromote(); }} disabled={actionState.status === "running"}>
              Bulk promote filtered
            </button>
          </div>
          {candidatesState.status === "loading" ? (
            <p className="dashboard-note">Loading candidate rows from `/api/v1/candidates`.</p>
          ) : candidatesState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">API error</span>
              <p>{candidatesState.message}</p>
            </div>
          ) : candidatesState.items.length === 0 ? (
            <p className="dashboard-note">No candidate matched the current filters.</p>
          ) : (
            <div className="sources-table">
              {candidatesState.items.map((candidate) => (
                <button
                  type="button"
                  key={candidate.id}
                  className={candidate.id === selectedCandidateId ? "sources-row sources-row--selected" : "sources-row"}
                  onClick={() => setSelectedCandidateId(candidate.id)}
                >
                  <div className="sources-row__main">
                    <div className="sources-row__title">
                      <strong>{candidate.domain ?? candidate.source_name ?? "candidate"}</strong>
                      <span>{candidate.source_type_candidate ?? "type n/a"}</span>
                    </div>
                    <p>{truncate(candidate.title_hint ?? candidate.description_hint ?? candidate.discovered_url)}</p>
                    <div className="sources-row__chips">
                      <span className={`status-badge status-badge--${candidate.is_promotable ? "live" : "warn"}`}>
                        {candidate.is_promotable ? "promotable" : "blocked"}
                      </span>
                      {candidate.promoted_source_id !== null ? (
                        <span className="status-badge status-badge--muted">promoted</span>
                      ) : null}
                    </div>
                  </div>
                  <div className="sources-row__meta">
                    <div className="sources-row__scores">
                      <span>LLM {formatScore(candidate.llm_score)}</span>
                      <span>Conf {formatScore(candidate.confidence_score)}</span>
                    </div>
                    <small>{formatTimestamp(candidate.updated_at)}</small>
                  </div>
                </button>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel sources-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Candidate</p>
              <h3>Promotion detail</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {candidateDetailState.status === "ready" ? `#${candidateDetailState.item.id}` : "select a candidate"}
            </span>
          </div>
          {candidateDetailState.status === "idle" ? (
            <p className="dashboard-note">Select a candidate to inspect the discovery rationale and promote it.</p>
          ) : candidateDetailState.status === "loading" ? (
            <p className="dashboard-note">Loading candidate detail.</p>
          ) : candidateDetailState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">Detail error</span>
              <p>{candidateDetailState.message}</p>
            </div>
          ) : (
            <>
              <div className="sources-summary">
                <div className="sources-summary__identity">
                  <strong>{candidateDetailState.item.domain ?? candidateDetailState.item.source_name ?? "candidate"}</strong>
                  <span>{candidateDetailState.item.discovered_url}</span>
                </div>
                <div className="sources-summary__chips">
                  <span className={`status-badge status-badge--${candidateDetailState.item.is_promotable ? "live" : "warn"}`}>
                    {candidateDetailState.item.is_promotable ? "promotable" : "rejected"}
                  </span>
                  <span className="status-badge status-badge--muted">
                    updated {formatTimestamp(candidateDetailState.item.updated_at)}
                  </span>
                </div>
              </div>
              <div className="sources-metric-grid">
                <div className="metric-chip">
                  <span>Confidence</span>
                  <strong>{formatScore(candidateDetailState.item.confidence_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>LLM score</span>
                  <strong>{formatScore(candidateDetailState.item.llm_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Remote hint</span>
                  <strong>{candidateDetailState.item.remote_friendly_hint ? "yes" : "no / n.a."}</strong>
                </div>
                <div className="metric-chip">
                  <span>Promoted source</span>
                  <strong>{candidateDetailState.item.promoted_source_name ?? "n/a"}</strong>
                </div>
              </div>
              <div className="sources-section-grid">
                <section className="sources-section">
                  <div className="sources-section__header">
                    <h4>Discovery rationale</h4>
                    <small>{candidateDetailState.item.llm_site_type ?? "site type n/a"}</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Geography</span>
                      <strong>{candidateDetailState.item.llm_geography ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Job domain</span>
                      <strong>{candidateDetailState.item.llm_job_domain ?? "n/a"}</strong>
                    </div>
                  </div>
                  <p className="dashboard-note">
                    {candidateDetailState.item.promotion_reason ??
                      candidateDetailState.item.llm_reasoning ??
                      candidateDetailState.item.description_hint ??
                      "No promotion rationale stored."}
                  </p>
                  {candidateDetailState.item.rejection_reason ? (
                    <p className="dashboard-note dashboard-note--warn">
                      Rejection reason: {candidateDetailState.item.rejection_reason}
                    </p>
                  ) : null}
                </section>
                <section className="sources-section">
                  <div className="sources-section__header">
                    <h4>Bounded actions</h4>
                    <small>Promotion APIs only</small>
                  </div>
                  <div className="control-actions">
                    <button type="button" className="primary-action" onClick={() => { void handlePromoteCandidate(); }} disabled={actionState.status === "running" || candidateDetailState.item.promoted_source_id !== null}>
                      Promote candidate
                    </button>
                    <button type="button" className="secondary-action" onClick={() => { void refreshCandidate(candidateDetailState.item.id); }} disabled={actionState.status === "running"}>
                      Refresh candidate
                    </button>
                    <a className="secondary-action" href={candidateDetailState.item.discovered_url} target="_blank" rel="noreferrer">
                      Open discovered URL
                    </a>
                  </div>
                  <p className="dashboard-note">
                    Bulk promotion only uses backend-supported filters: promotable, source type,
                    min confidence, and min LLM score. Domain and promoted-state filters stay UI-side.
                  </p>
                </section>
              </div>
              <section className="sources-section">
                <div className="sources-section__header">
                  <h4>Live feed</h4>
                  <small>{shell.socketState}</small>
                </div>
                {candidateLiveMessages.length > 0 ? (
                  <div className="feed-list">
                    {candidateLiveMessages.map((message) => (
                      <article className="feed-item" key={`${message.timestamp}-${message.type}`}>
                        <div className="feed-item__time">
                          {new Date(message.timestamp).toLocaleTimeString("fr-FR")}
                        </div>
                        <div className="feed-item__body">
                          <strong>{message.type}</strong>
                          <p>{JSON.stringify(message.data)}</p>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="dashboard-note">Waiting for candidate promotion or discovery events.</p>
                )}
              </section>
            </>
          )}
        </article>
      </div>

      {actionState.status !== "idle" ? (
        <div
          className={
            actionState.status === "error"
              ? "action-banner action-banner--error"
              : actionState.status === "ok"
                ? "action-banner action-banner--ok"
                : "action-banner"
          }
        >
          <strong>{actionState.label}</strong>
          <span>{actionState.detail}</span>
        </div>
      ) : null}
    </section>
  );
}
