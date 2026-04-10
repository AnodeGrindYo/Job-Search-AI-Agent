import {
  startTransition,
  useDeferredValue,
  useEffect,
  useMemo,
  useState,
  type Dispatch,
  type SetStateAction,
} from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type UserProfilePayload = {
  id: number;
  onsite_zones: string[];
  remote_level: string;
  min_salary: number | null;
  max_salary: number | null;
  salary_currency: string | null;
  skills_required: string[];
  skills_nice_to_have: string[];
  blacklisted_companies: string[];
  blacklisted_sectors: string[];
  blacklisted_keywords: string[];
  portfolio_url: string | null;
};

type QualificationOpening = {
  id: number;
  raw_title: string | null;
  normalized_title: string | null;
  company_name: string | null;
  company_canonical_name: string | null;
  source_name: string | null;
  status: string;
  normalized_location: string | null;
  remote_type: string | null;
  contract_type: string | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  relevance_score: number | null;
  relevance_reasons: string | null;
  rejection_reasons: string | null;
  description_text: string | null;
  opening_url: string | null;
  updated_at: string | null;
};

type QualificationListPayload = {
  data: QualificationOpening[];
  total: number;
  limit: number;
  offset: number;
};

type QualificationStatsPayload = {
  profile_configured: boolean;
  counts: {
    queue: number;
    matched: number;
    rejected: number;
    processed_total: number;
    total_seen: number;
  };
  rates: {
    qualification_rate: number;
    rejection_rate: number;
    processed_rate: number;
    match_rate_among_processed: number;
  };
};

type QualificationRunPayload = {
  status: string;
  dry_run: boolean;
  reason?: string | null;
  [key: string]: unknown;
};

type PageState =
  | { status: "loading" }
  | { status: "ready"; profile: UserProfilePayload; stats: QualificationStatsPayload; fetchedAt: string }
  | { status: "error"; message: string };

type ListState =
  | { status: "loading" }
  | { status: "ready"; payload: QualificationListPayload; fetchedAt: string }
  | { status: "error"; message: string };

type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

type ListKind = "queue" | "matched" | "rejected";

const REFRESH_MS = 30000;

function refreshStamp() {
  return new Date().toISOString();
}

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

function formatNullableNumber(value: number | null): string {
  return value === null ? "" : String(value);
}

function formatPercent(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatScore(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value);
}

function parseNullableNumber(value: string): number | null {
  const trimmed = value.trim();
  if (!trimmed) {
    return null;
  }
  const parsed = Number.parseFloat(trimmed);
  return Number.isFinite(parsed) ? parsed : null;
}

function parseTextItems(value: string): string[] {
  return value
    .split(/\r?\n|;/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function toMultiline(items: string[]): string {
  return items.join("\n");
}

function describeOpening(item: QualificationOpening): string {
  return item.normalized_title ?? item.raw_title ?? "Untitled opening";
}

function describeQualificationNote(item: QualificationOpening): string {
  return item.relevance_reasons ?? item.rejection_reasons ?? item.description_text ?? "No stored rationale.";
}

async function loadProfileAndStats(): Promise<{
  profile: UserProfilePayload;
  stats: QualificationStatsPayload;
}> {
  const [profile, stats] = await Promise.all([
    apiClient.get<UserProfilePayload>("/profile"),
    apiClient.get<QualificationStatsPayload>("/qualification/stats"),
  ]);
  return { profile, stats };
}

async function loadQualificationList(kind: ListKind): Promise<QualificationListPayload> {
  return apiClient.get<QualificationListPayload>(`/qualification/${kind}?limit=8&offset=0`);
}

export function ProfilePage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [queueState, setQueueState] = useState<ListState>({ status: "loading" });
  const [matchedState, setMatchedState] = useState<ListState>({ status: "loading" });
  const [rejectedState, setRejectedState] = useState<ListState>({ status: "loading" });
  const [selectedKind, setSelectedKind] = useState<ListKind>("queue");
  const [selectedOpeningId, setSelectedOpeningId] = useState<number | null>(null);
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });
  const [draft, setDraft] = useState({
    onsite_zones: "",
    remote_level: "any",
    min_salary: "",
    max_salary: "",
    salary_currency: "EUR",
    skills_required: "",
    skills_nice_to_have: "",
    blacklisted_companies: "",
    blacklisted_sectors: "",
    blacklisted_keywords: "",
    portfolio_url: "",
  });

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      try {
        const payload = await loadProfileAndStats();
        if (!active) {
          return;
        }
        startTransition(() => {
          setPageState({
            status: "ready",
            profile: payload.profile,
            stats: payload.stats,
            fetchedAt: refreshStamp(),
          });
        });
        setDraft({
          onsite_zones: toMultiline(payload.profile.onsite_zones),
          remote_level: payload.profile.remote_level,
          min_salary: formatNullableNumber(payload.profile.min_salary),
          max_salary: formatNullableNumber(payload.profile.max_salary),
          salary_currency: payload.profile.salary_currency ?? "EUR",
          skills_required: toMultiline(payload.profile.skills_required),
          skills_nice_to_have: toMultiline(payload.profile.skills_nice_to_have),
          blacklisted_companies: toMultiline(payload.profile.blacklisted_companies),
          blacklisted_sectors: toMultiline(payload.profile.blacklisted_sectors),
          blacklisted_keywords: toMultiline(payload.profile.blacklisted_keywords),
          portfolio_url: payload.profile.portfolio_url ?? "",
        });
      } catch (error) {
        if (active) {
          setPageState({
            status: "error",
            message: error instanceof Error ? error.message : "Profile request failed",
          });
        }
      }
    };

    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, REFRESH_MS);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    let active = true;
    const load = async (
      kind: ListKind,
      setter: Dispatch<SetStateAction<ListState>>,
    ) => {
      try {
        const payload = await loadQualificationList(kind);
        if (!active) {
          return;
        }
        setter({ status: "ready", payload, fetchedAt: refreshStamp() });
      } catch (error) {
        if (active) {
          setter({
            status: "error",
            message: error instanceof Error ? error.message : `${kind} request failed`,
          });
        }
      }
    };

    void load("queue", setQueueState);
    void load("matched", setMatchedState);
    void load("rejected", setRejectedState);
    return () => {
      active = false;
    };
  }, []);

  const activeListState = selectedKind === "queue" ? queueState : selectedKind === "matched" ? matchedState : rejectedState;

  const selectedOpening = useMemo(() => {
    if (activeListState.status !== "ready") {
      return null;
    }
    const current =
      selectedOpeningId === null
        ? null
        : activeListState.payload.data.find((item) => item.id === selectedOpeningId) ?? null;
    return current ?? activeListState.payload.data[0] ?? null;
  }, [activeListState, selectedOpeningId]);

  useEffect(() => {
    if (selectedOpening) {
      setSelectedOpeningId(selectedOpening.id);
    } else {
      setSelectedOpeningId(null);
    }
  }, [selectedKind, selectedOpening]);

  const qualificationFeed = useMemo(
    () =>
      deferredMessages
        .filter((message) => message.type.includes("qualification"))
        .slice(0, 6),
    [deferredMessages],
  );

  async function refreshAllLists() {
    const [queue, matched, rejected] = await Promise.all([
      loadQualificationList("queue"),
      loadQualificationList("matched"),
      loadQualificationList("rejected"),
    ]);
    setQueueState({ status: "ready", payload: queue, fetchedAt: refreshStamp() });
    setMatchedState({ status: "ready", payload: matched, fetchedAt: refreshStamp() });
    setRejectedState({ status: "ready", payload: rejected, fetchedAt: refreshStamp() });
  }

  async function handleSaveProfile() {
    setActionState({
      status: "running",
      label: "Saving profile",
      detail: "Persisting the qualification contract in SQLite.",
    });
    try {
      const payload = await apiClient.put<
        {
          onsite_zones: string[];
          remote_level: string;
          min_salary: number | null;
          max_salary: number | null;
          salary_currency: string | null;
          skills_required: string[];
          skills_nice_to_have: string[];
          blacklisted_companies: string[];
          blacklisted_sectors: string[];
          blacklisted_keywords: string[];
          portfolio_url: string | null;
        },
        UserProfilePayload
      >("/profile", {
        onsite_zones: parseTextItems(draft.onsite_zones),
        remote_level: draft.remote_level,
        min_salary: parseNullableNumber(draft.min_salary),
        max_salary: parseNullableNumber(draft.max_salary),
        salary_currency: draft.salary_currency.trim() || null,
        skills_required: parseTextItems(draft.skills_required),
        skills_nice_to_have: parseTextItems(draft.skills_nice_to_have),
        blacklisted_companies: parseTextItems(draft.blacklisted_companies),
        blacklisted_sectors: parseTextItems(draft.blacklisted_sectors),
        blacklisted_keywords: parseTextItems(draft.blacklisted_keywords),
        portfolio_url: draft.portfolio_url.trim() || null,
      });
      const stats = await apiClient.get<QualificationStatsPayload>("/qualification/stats");
      setPageState({ status: "ready", profile: payload, stats, fetchedAt: refreshStamp() });
      setActionState({
        status: "ok",
        label: "Profile saved",
        detail: "Qualification preferences were updated successfully.",
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Save failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handleRunQualification(dryRun: boolean) {
    setActionState({
      status: "running",
      label: dryRun ? "Qualification dry run" : "Qualification run",
      detail: dryRun ? "Checking the queue without mutating statuses." : "Applying the current profile to queued openings.",
    });
    try {
      const payload = await apiClient.post<{ dry_run: boolean }, QualificationRunPayload>(
        "/qualification/run",
        { dry_run: dryRun },
      );
      const profileAndStats = await loadProfileAndStats();
      await refreshAllLists();
      setPageState({
        status: "ready",
        profile: profileAndStats.profile,
        stats: profileAndStats.stats,
        fetchedAt: refreshStamp(),
      });
      setActionState({
        status: payload.status === "ok" ? "ok" : "error",
        label: dryRun ? "Dry run complete" : "Qualification finished",
        detail: JSON.stringify(payload),
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Qualification failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  if (pageState.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Profile</p>
          <h1>Loading prospecting profile</h1>
          <p className="page-panel__description">
            The page is requesting the persisted profile and qualification contract.
          </p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Profile</p>
          <h1>Profile unavailable</h1>
          <p className="page-panel__description">
            The control room could not load the profile and qualification API contract.
          </p>
        </div>
        <div className="dashboard-error">
          <span className="status-badge status-badge--warn">API error</span>
          <p>{pageState.message}</p>
        </div>
      </section>
    );
  }

  const { stats, fetchedAt } = pageState;

  return (
    <section className="profile-page">
      <div className="profile-grid">
        <article className="dashboard-panel profile-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Prospecting contract</p>
              <h3>Profile constraints and qualification output</h3>
            </div>
            <span
              className={`status-badge status-badge--${stats.profile_configured ? "live" : "warn"}`}
            >
              {stats.profile_configured ? "profile configured" : "defaults only"}
            </span>
          </div>

          <div className="profile-stats-grid">
            <div className="metric-chip">
              <span>Queue</span>
              <strong>{stats.counts.queue}</strong>
            </div>
            <div className="metric-chip">
              <span>Matched</span>
              <strong>{stats.counts.matched}</strong>
            </div>
            <div className="metric-chip">
              <span>Rejected</span>
              <strong>{stats.counts.rejected}</strong>
            </div>
            <div className="metric-chip">
              <span>Total seen</span>
              <strong>{stats.counts.total_seen}</strong>
            </div>
          </div>

          <div className="profile-stats-grid">
            <div className="metric-chip">
              <span>Qualification rate</span>
              <strong>{formatPercent(stats.rates.qualification_rate)}</strong>
            </div>
            <div className="metric-chip">
              <span>Processed rate</span>
              <strong>{formatPercent(stats.rates.processed_rate)}</strong>
            </div>
            <div className="metric-chip">
              <span>Rejected rate</span>
              <strong>{formatPercent(stats.rates.rejection_rate)}</strong>
            </div>
            <div className="metric-chip">
              <span>Match rate / processed</span>
              <strong>{formatPercent(stats.rates.match_rate_among_processed)}</strong>
            </div>
          </div>

          <div className="control-actions">
            <button
              type="button"
              className="primary-action"
              onClick={() => {
                void handleSaveProfile();
              }}
              disabled={actionState.status === "running"}
            >
              Save profile
            </button>
            <button
              type="button"
              className="secondary-action"
              onClick={() => {
                void handleRunQualification(true);
              }}
              disabled={actionState.status === "running"}
            >
              Dry-run qualification
            </button>
            <button
              type="button"
              className="secondary-action"
              onClick={() => {
                void handleRunQualification(false);
              }}
              disabled={actionState.status === "running"}
            >
              Run qualification
            </button>
          </div>

          <div
            className={
              actionState.status === "error"
                ? "action-banner action-banner--error"
                : actionState.status === "ok"
                  ? "action-banner action-banner--ok"
                  : "action-banner"
            }
          >
            <strong>{actionState.status === "idle" ? "No pending profile action" : actionState.label}</strong>
            <span>
              {actionState.status === "idle"
                ? "This page only edits the persisted profile fields that already exist in SQLite."
                : actionState.detail}
            </span>
          </div>

          <p className="dashboard-footnote">
            Richer geography sub-pages, portfolio narratives, and interview preferences do not exist
            in the backend yet. This page stays aligned with <code>/api/v1/profile</code>.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Profile editor</p>
              <h3>Persisted qualification inputs</h3>
            </div>
            <span className="status-badge status-badge--muted">{formatTimestamp(fetchedAt)}</span>
          </div>

          <div className="profile-form-grid">
            <label className="field">
              <span>Remote level</span>
              <select
                value={draft.remote_level}
                onChange={(event) => setDraft((current) => ({ ...current, remote_level: event.target.value }))}
              >
                <option value="any">Any</option>
                <option value="none">Onsite only</option>
                <option value="partial">Hybrid</option>
                <option value="full">Full remote</option>
                <option value="worldwide">Worldwide remote</option>
              </select>
            </label>
            <label className="field">
              <span>Salary currency</span>
              <input
                type="text"
                value={draft.salary_currency}
                onChange={(event) => setDraft((current) => ({ ...current, salary_currency: event.target.value }))}
                placeholder="EUR"
              />
            </label>
            <label className="field">
              <span>Min salary</span>
              <input
                type="number"
                value={draft.min_salary}
                onChange={(event) => setDraft((current) => ({ ...current, min_salary: event.target.value }))}
                placeholder="45000"
              />
            </label>
            <label className="field">
              <span>Max salary</span>
              <input
                type="number"
                value={draft.max_salary}
                onChange={(event) => setDraft((current) => ({ ...current, max_salary: event.target.value }))}
                placeholder="65000"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Onsite zones</span>
              <textarea
                rows={4}
                value={draft.onsite_zones}
                onChange={(event) => setDraft((current) => ({ ...current, onsite_zones: event.target.value }))}
                placeholder="One zone per line"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Portfolio URL</span>
              <input
                type="url"
                value={draft.portfolio_url}
                onChange={(event) => setDraft((current) => ({ ...current, portfolio_url: event.target.value }))}
                placeholder="https://portfolio.example.com"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Required skills</span>
              <textarea
                rows={5}
                value={draft.skills_required}
                onChange={(event) => setDraft((current) => ({ ...current, skills_required: event.target.value }))}
                placeholder="One required skill per line"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Nice-to-have skills</span>
              <textarea
                rows={5}
                value={draft.skills_nice_to_have}
                onChange={(event) => setDraft((current) => ({ ...current, skills_nice_to_have: event.target.value }))}
                placeholder="One optional skill per line"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Blacklisted companies</span>
              <textarea
                rows={4}
                value={draft.blacklisted_companies}
                onChange={(event) => setDraft((current) => ({ ...current, blacklisted_companies: event.target.value }))}
                placeholder="One company per line"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Blacklisted sectors</span>
              <textarea
                rows={4}
                value={draft.blacklisted_sectors}
                onChange={(event) => setDraft((current) => ({ ...current, blacklisted_sectors: event.target.value }))}
                placeholder="One sector per line"
              />
            </label>
            <label className="field profile-field--wide">
              <span>Blacklisted keywords</span>
              <textarea
                rows={4}
                value={draft.blacklisted_keywords}
                onChange={(event) => setDraft((current) => ({ ...current, blacklisted_keywords: event.target.value }))}
                placeholder="One keyword per line"
              />
            </label>
          </div>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Qualification queues</p>
              <h3>Queue, matched, rejected</h3>
            </div>
            <div className="control-mode-toggle">
              <button
                type="button"
                className={selectedKind === "queue" ? "control-pill control-pill--active" : "control-pill"}
                onClick={() => setSelectedKind("queue")}
              >
                Queue
              </button>
              <button
                type="button"
                className={selectedKind === "matched" ? "control-pill control-pill--active" : "control-pill"}
                onClick={() => setSelectedKind("matched")}
              >
                Matched
              </button>
              <button
                type="button"
                className={selectedKind === "rejected" ? "control-pill control-pill--active" : "control-pill"}
                onClick={() => setSelectedKind("rejected")}
              >
                Rejected
              </button>
            </div>
          </div>

          {activeListState.status === "loading" ? (
            <p className="dashboard-note">Loading qualification rows.</p>
          ) : activeListState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">List error</span>
              <p>{activeListState.message}</p>
            </div>
          ) : activeListState.payload.data.length === 0 ? (
            <p className="dashboard-note">No opening in this qualification bucket yet.</p>
          ) : (
            <div className="profile-list">
              {activeListState.payload.data.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={item.id === selectedOpeningId ? "profile-row profile-row--selected" : "profile-row"}
                  onClick={() => setSelectedOpeningId(item.id)}
                >
                  <div className="profile-row__main">
                    <strong>{describeOpening(item)}</strong>
                    <p>{item.company_name ?? item.company_canonical_name ?? "Unknown company"}</p>
                  </div>
                  <div className="profile-row__meta">
                    <span className={`status-badge status-badge--${item.status === "qualified" ? "live" : item.status === "rejected" ? "warn" : "muted"}`}>
                      {item.status}
                    </span>
                    <small>{formatTimestamp(item.updated_at)}</small>
                  </div>
                </button>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel profile-section--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Selected opening</p>
              <h3>Qualification detail</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {selectedOpening ? `#${selectedOpening.id}` : "select a row"}
            </span>
          </div>

          {selectedOpening ? (
            <>
              <div className="profile-detail-grid">
                <section className="profile-section">
                  <div className="profile-section__header">
                    <h4>{describeOpening(selectedOpening)}</h4>
                    <small>{selectedOpening.company_name ?? "Unknown company"}</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Location</span>
                      <strong>{selectedOpening.normalized_location ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Remote type</span>
                      <strong>{selectedOpening.remote_type ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Contract</span>
                      <strong>{selectedOpening.contract_type ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Relevance score</span>
                      <strong>{formatScore(selectedOpening.relevance_score)}</strong>
                    </div>
                  </div>
                </section>

                <section className="profile-section">
                  <div className="profile-section__header">
                    <h4>Stored rationale</h4>
                    <small>{selectedOpening.source_name ?? "source n/a"}</small>
                  </div>
                  <p className="dashboard-note">{describeQualificationNote(selectedOpening)}</p>
                  {selectedOpening.opening_url ? (
                    <a
                      className="secondary-action"
                      href={selectedOpening.opening_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open job posting
                    </a>
                  ) : null}
                </section>
              </div>
            </>
          ) : (
            <p className="dashboard-note">Select an opening from the queue, matched, or rejected list.</p>
          )}
        </article>

        <article className="dashboard-panel profile-section--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Live qualification feed</p>
              <h3>Realtime events</h3>
            </div>
            <span className="status-badge status-badge--muted">{shell.socketState}</span>
          </div>

          {qualificationFeed.length > 0 ? (
            <div className="feed-list">
              {qualificationFeed.map((message) => (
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
            <p className="dashboard-note">
              Waiting for qualification events from the shared WebSocket stream.
            </p>
          )}
        </article>
      </div>
    </section>
  );
}
