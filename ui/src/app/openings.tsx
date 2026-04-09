import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type OpeningListItem = {
  id: number;
  company_id: number;
  source_id: number | null;
  raw_title: string;
  normalized_title: string | null;
  raw_location: string | null;
  normalized_location: string | null;
  remote_type: string | null;
  contract_type: string | null;
  salary_raw: string | null;
  salary_min: number | null;
  salary_max: number | null;
  posting_url: string | null;
  canonical_url: string | null;
  published_at: string | null;
  last_seen_at: string | null;
  relevance_score: number | null;
  seniority_hint: string | null;
  relevance_reasons: string | null;
  rejection_reasons: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  company_name: string | null;
  company_canonical_name: string | null;
  source_name: string | null;
  opening_url: string | null;
};

type OpeningsListPayload = {
  data: OpeningListItem[];
  total: number;
  limit: number;
  offset: number;
};

type OpeningDetail = OpeningListItem & {
  applications_count: number;
};

type ApplicationListItem = {
  id: number;
  status: string;
  applied_at: string | null;
  notes: string | null;
  result: string | null;
  contact_used: string | null;
  message_version: string | null;
};

type ApplicationsListPayload = {
  data: ApplicationListItem[];
  total: number;
  limit: number;
  offset: number;
};

type PageState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; items: OpeningListItem[]; total: number; fetchedAt: string };

type DetailState =
  | { status: "idle" }
  | { status: "loading"; openingId: number }
  | { status: "error"; openingId: number; message: string }
  | {
      status: "ready";
      openingId: number;
      detail: OpeningDetail;
      applications: ApplicationListItem[];
      fetchedAt: string;
    };

type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

type OpeningSort =
  | "relevance_score"
  | "published_at"
  | "updated_at"
  | "created_at"
  | "title"
  | "company_name"
  | "status";
type SortOrder = "asc" | "desc";
type RemoteFilter = "all" | "full_remote" | "hybrid" | "onsite";
type ContractFilter = "all" | "cdi" | "freelance" | "cdd";
type OpeningStatusFilter = "all" | "discovered" | "qualified" | "rejected" | "archived";

const OPENINGS_REFRESH_MS = 30000;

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
    maximumFractionDigits: value >= 1 ? 2 : 3,
  }).format(value);
}

function formatSalary(opening: {
  salary_raw: string | null;
  salary_min: number | null;
  salary_max: number | null;
}): string {
  if (opening.salary_raw) {
    return opening.salary_raw;
  }
  if (opening.salary_min !== null || opening.salary_max !== null) {
    const formatter = new Intl.NumberFormat("fr-FR", {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    });
    const min = opening.salary_min !== null ? formatter.format(opening.salary_min) : "n/a";
    const max = opening.salary_max !== null ? formatter.format(opening.salary_max) : "n/a";
    return `${min} - ${max}`;
  }
  return "n/a";
}

function truncate(value: string | null, maxLength = 116): string {
  if (!value) {
    return "No structured rationale stored.";
  }
  return value.length > maxLength ? `${value.slice(0, maxLength - 3)}...` : value;
}

function parseReasons(value: string | null): string[] {
  if (!value) {
    return [];
  }
  return value
    .split(/\r?\n|;/)
    .map((part) => part.trim())
    .filter(Boolean);
}

function applicationTone(status: string): "live" | "muted" | "warn" {
  if (["applied", "sent", "interview", "response_received", "accepted", "queued"].includes(status)) {
    return "live";
  }
  if (["failed", "rejected", "error", "withdrawn"].includes(status)) {
    return "warn";
  }
  return "muted";
}

async function loadOpeningsList(params: {
  search: string;
  remoteType: RemoteFilter;
  contractType: ContractFilter;
  openingStatus: OpeningStatusFilter;
  minRelevance: string;
  sort: OpeningSort;
  order: SortOrder;
}): Promise<OpeningsListPayload> {
  const query = new URLSearchParams();
  if (params.search.trim()) {
    query.set("search", params.search.trim());
  }
  if (params.remoteType !== "all") {
    query.set("remote_type", params.remoteType);
  }
  if (params.contractType !== "all") {
    query.set("contract_type", params.contractType);
  }
  if (params.openingStatus !== "all") {
    query.set("status", params.openingStatus);
  }
  if (params.minRelevance.trim()) {
    query.set("min_relevance", params.minRelevance.trim());
  }
  query.set("sort", params.sort);
  query.set("order", params.order);
  query.set("limit", "30");
  query.set("offset", "0");
  return apiClient.get<OpeningsListPayload>(`/openings?${query.toString()}`);
}

async function loadOpeningDetail(openingId: number) {
  const [detail, applications] = await Promise.all([
    apiClient.get<OpeningDetail>(`/openings/${openingId}`),
    apiClient.get<ApplicationsListPayload>(`/applications?opening_id=${openingId}&limit=10&offset=0`),
  ]);
  return { detail, applications: applications.data };
}

export function OpeningsPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [remoteType, setRemoteType] = useState<RemoteFilter>("all");
  const [contractType, setContractType] = useState<ContractFilter>("all");
  const [openingStatus, setOpeningStatus] = useState<OpeningStatusFilter>("all");
  const [minRelevance, setMinRelevance] = useState("");
  const [sort, setSort] = useState<OpeningSort>("relevance_score");
  const [order, setOrder] = useState<SortOrder>("desc");
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedOpeningId, setSelectedOpeningId] = useState<number | null>(null);
  const [detailState, setDetailState] = useState<DetailState>({ status: "idle" });
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const payload = await loadOpeningsList({
          search: deferredSearch,
          remoteType,
          contractType,
          openingStatus,
          minRelevance,
          sort,
          order,
        });
        if (!active) {
          return;
        }
        startTransition(() => {
          setPageState({
            status: "ready",
            items: payload.data,
            total: payload.total,
            fetchedAt: new Date().toISOString(),
          });
        });
        setSelectedOpeningId((current) => {
          if (payload.data.length === 0) {
            return null;
          }
          if (current !== null && payload.data.some((item) => item.id === current)) {
            return current;
          }
          return payload.data[0].id;
        });
      } catch (error) {
        if (!active) {
          return;
        }
        setPageState({
          status: "error",
          message: error instanceof Error ? error.message : "Openings request failed",
        });
      }
    };

    void load();
    const timer = window.setInterval(() => {
      void load();
    }, OPENINGS_REFRESH_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [contractType, deferredSearch, minRelevance, openingStatus, order, remoteType, sort]);

  useEffect(() => {
    if (selectedOpeningId === null) {
      setDetailState({ status: "idle" });
      return;
    }

    let active = true;
    setDetailState({ status: "loading", openingId: selectedOpeningId });

    void loadOpeningDetail(selectedOpeningId)
      .then((payload) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "ready",
          openingId: selectedOpeningId,
          detail: payload.detail,
          applications: payload.applications,
          fetchedAt: new Date().toISOString(),
        });
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "error",
          openingId: selectedOpeningId,
          message: error instanceof Error ? error.message : "Opening detail request failed",
        });
      });

    return () => {
      active = false;
    };
  }, [selectedOpeningId]);

  const selectedOpening = detailState.status === "ready" ? detailState.detail : null;
  const liveMessages = useMemo(() => {
    if (selectedOpening === null) {
      return deferredMessages.slice(0, 6);
    }
    return deferredMessages
      .filter((message) => {
        const data = message.data as Record<string, unknown>;
        return (
          data.opening_id === selectedOpening.id ||
          data.job_opening_id === selectedOpening.id ||
          message.type.includes("opening") ||
          message.type.includes("application")
        );
      })
      .slice(0, 6);
  }, [deferredMessages, selectedOpening]);

  async function refreshSelectedOpening(openingId: number) {
    const payload = await loadOpeningDetail(openingId);
    setDetailState({
      status: "ready",
      openingId,
      detail: payload.detail,
      applications: payload.applications,
      fetchedAt: new Date().toISOString(),
    });
    setPageState((current) => {
      if (current.status !== "ready") {
        return current;
      }
      return {
        ...current,
        items: current.items.map((item) =>
          item.id === payload.detail.id
            ? {
                ...item,
                status: payload.detail.status,
                relevance_score: payload.detail.relevance_score,
                updated_at: payload.detail.updated_at,
              }
            : item,
        ),
      };
    });
  }

  async function handleQuickApply() {
    if (selectedOpening === null) {
      return;
    }
    setActionState({
      status: "running",
      label: "Creating quick-apply hand-off",
      detail: `Using POST /api/v1/applications for opening #${selectedOpening.id}.`,
    });
    try {
      const application = await apiClient.post<
        { opening_id: number; status: string; notes: string },
        { id: number; status: string }
      >("/applications", {
        opening_id: selectedOpening.id,
        status: "queued",
        notes: "Created from Openings quick-apply hand-off",
      });
      await refreshSelectedOpening(selectedOpening.id);
      setActionState({
        status: "ok",
        label: "Application hand-off ready",
        detail: `Application #${application.id} is now ${application.status}.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Quick apply failed",
        detail: error instanceof Error ? error.message : "Application create request failed",
      });
    }
  }

  return (
    <section className="openings-page">
      <article className="dashboard-panel openings-hero">
        <div className="dashboard-panel__header">
          <div>
            <p className="eyebrow">Openings</p>
            <h3>Discovered opening queue</h3>
          </div>
          <span className="status-badge status-badge--muted">
            {pageState.status === "ready" ? `${pageState.total} tracked` : "UI scope"}
          </span>
        </div>

        <div className="openings-toolbar">
          <label className="field openings-field openings-field--search">
            <span>Search</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="title, company, location, tech keyword"
            />
          </label>
          <label className="field openings-field">
            <span>Remote</span>
            <select
              value={remoteType}
              onChange={(event) => setRemoteType(event.target.value as RemoteFilter)}
            >
              <option value="all">All</option>
              <option value="full_remote">Full remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </label>
          <label className="field openings-field">
            <span>Contract</span>
            <select
              value={contractType}
              onChange={(event) => setContractType(event.target.value as ContractFilter)}
            >
              <option value="all">All</option>
              <option value="cdi">CDI</option>
              <option value="freelance">Freelance</option>
              <option value="cdd">CDD</option>
            </select>
          </label>
          <label className="field openings-field">
            <span>Status</span>
            <select
              value={openingStatus}
              onChange={(event) => setOpeningStatus(event.target.value as OpeningStatusFilter)}
            >
              <option value="all">All</option>
              <option value="discovered">Discovered</option>
              <option value="qualified">Qualified</option>
              <option value="rejected">Rejected</option>
              <option value="archived">Archived</option>
            </select>
          </label>
          <label className="field openings-field">
            <span>Min relevance</span>
            <input
              type="number"
              min="0"
              max="1"
              step="0.05"
              value={minRelevance}
              onChange={(event) => setMinRelevance(event.target.value)}
              placeholder="0.50"
            />
          </label>
          <label className="field openings-field">
            <span>Sort</span>
            <select value={sort} onChange={(event) => setSort(event.target.value as OpeningSort)}>
              <option value="relevance_score">Relevance</option>
              <option value="published_at">Freshness</option>
              <option value="updated_at">Updated at</option>
              <option value="created_at">Created at</option>
              <option value="title">Title</option>
              <option value="company_name">Company</option>
              <option value="status">Status</option>
            </select>
          </label>
          <label className="field openings-field">
            <span>Order</span>
            <select value={order} onChange={(event) => setOrder(event.target.value as SortOrder)}>
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </label>
        </div>
      </article>

      <div className="openings-grid">
        <article className="dashboard-panel openings-table-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Table</p>
              <h3>Opening shortlist</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {pageState.status === "ready" ? formatTimestamp(pageState.fetchedAt) : "loading"}
            </span>
          </div>

          {pageState.status === "loading" ? (
            <p className="dashboard-note">Loading opening inventory from `/api/v1/openings`.</p>
          ) : pageState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">API error</span>
              <p>{pageState.message}</p>
            </div>
          ) : pageState.items.length === 0 ? (
            <p className="dashboard-note">No opening matched the current filters.</p>
          ) : (
            <div className="openings-table">
              {pageState.items.map((opening) => {
                const selected = opening.id === selectedOpeningId;
                return (
                  <button
                    type="button"
                    key={opening.id}
                    className={selected ? "openings-row openings-row--selected" : "openings-row"}
                    onClick={() => setSelectedOpeningId(opening.id)}
                  >
                    <div className="openings-row__main">
                      <div className="openings-row__title">
                        <strong>{opening.normalized_title ?? opening.raw_title}</strong>
                        <span>{opening.company_name ?? opening.company_canonical_name ?? "company n/a"}</span>
                      </div>
                      <p>
                        {opening.normalized_location ?? opening.raw_location ?? "location n/a"} -{" "}
                        {truncate(opening.relevance_reasons, 96)}
                      </p>
                      <div className="openings-row__chips">
                        <span className="status-badge status-badge--muted">
                          {opening.remote_type ?? "remote n/a"}
                        </span>
                        <span className="status-badge status-badge--muted">
                          {opening.contract_type ?? "contract n/a"}
                        </span>
                        <span className="status-badge status-badge--muted">{opening.status}</span>
                      </div>
                    </div>
                    <div className="openings-row__meta">
                      <div className="openings-row__scores">
                        <span>Relevance {formatScore(opening.relevance_score)}</span>
                        <span>Published {formatTimestamp(opening.published_at)}</span>
                      </div>
                      <small>{formatSalary(opening)}</small>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </article>

        <article className="dashboard-panel openings-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Detail</p>
              <h3>Opening control panel</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {detailState.status === "ready" ? `#${detailState.detail.id}` : "select an opening"}
            </span>
          </div>

          {detailState.status === "idle" ? (
            <p className="dashboard-note">
              Select an opening to inspect stored metadata and create a quick application hand-off.
            </p>
          ) : detailState.status === "loading" ? (
            <p className="dashboard-note">Loading opening detail and linked applications.</p>
          ) : detailState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">Detail error</span>
              <p>{detailState.message}</p>
            </div>
          ) : (
            <>
              <div className="openings-summary">
                <div className="openings-summary__identity">
                  <strong>{detailState.detail.normalized_title ?? detailState.detail.raw_title}</strong>
                  <span>
                    {detailState.detail.company_name ??
                      detailState.detail.company_canonical_name ??
                      "company n/a"}
                  </span>
                </div>
                <div className="openings-summary__chips">
                  <span className="status-badge status-badge--muted">{detailState.detail.status}</span>
                  <span className="status-badge status-badge--muted">
                    updated {formatTimestamp(detailState.detail.updated_at)}
                  </span>
                </div>
              </div>

              <div className="openings-metric-grid">
                <div className="metric-chip">
                  <span>Relevance score</span>
                  <strong>{formatScore(detailState.detail.relevance_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Applications</span>
                  <strong>{detailState.detail.applications_count}</strong>
                </div>
                <div className="metric-chip">
                  <span>Salary</span>
                  <strong>{formatSalary(detailState.detail)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Freshness</span>
                  <strong>{formatTimestamp(detailState.detail.published_at)}</strong>
                </div>
              </div>

              <div className="openings-section-grid">
                <section className="openings-section">
                  <div className="openings-section__header">
                    <h4>Stored record</h4>
                    <small>{detailState.detail.source_name ?? "source n/a"}</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Location</span>
                      <strong>
                        {detailState.detail.normalized_location ??
                          detailState.detail.raw_location ??
                          "n/a"}
                      </strong>
                    </div>
                    <div className="coverage-row">
                      <span>Remote type</span>
                      <strong>{detailState.detail.remote_type ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Contract type</span>
                      <strong>{detailState.detail.contract_type ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Seniority</span>
                      <strong>{detailState.detail.seniority_hint ?? "n/a"}</strong>
                    </div>
                  </div>
                  <p className="dashboard-note">
                    The current schema does not store a full description body yet. This panel
                    exposes the complete opening record currently persisted by the backend.
                  </p>
                </section>

                <section className="openings-section">
                  <div className="openings-section__header">
                    <h4>Qualification rationale</h4>
                    <small>{detailState.detail.company_name ?? "company n/a"}</small>
                  </div>
                  {parseReasons(detailState.detail.relevance_reasons).length > 0 ? (
                    <ul className="companies-bullet-list">
                      {parseReasons(detailState.detail.relevance_reasons)
                        .slice(0, 6)
                        .map((reason) => (
                          <li key={reason}>{reason}</li>
                        ))}
                    </ul>
                  ) : (
                    <p className="dashboard-note">No positive rationale stored for this opening.</p>
                  )}
                  {detailState.detail.rejection_reasons ? (
                    <p className="dashboard-note dashboard-note--warn">
                      Rejection signals: {truncate(detailState.detail.rejection_reasons, 180)}
                    </p>
                  ) : null}
                </section>
              </div>

              <section className="openings-section">
                <div className="openings-section__header">
                  <h4>Bounded actions</h4>
                  <small>Uses existing openings and applications APIs only</small>
                </div>
                <div className="control-actions">
                  <button
                    type="button"
                    className="primary-action"
                    onClick={() => {
                      void handleQuickApply();
                    }}
                    disabled={actionState.status === "running"}
                  >
                    Quick apply hand-off
                  </button>
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={() => {
                      void refreshSelectedOpening(detailState.detail.id);
                    }}
                    disabled={actionState.status === "running"}
                  >
                    Refresh detail
                  </button>
                  {detailState.detail.opening_url ? (
                    <a
                      className="secondary-action"
                      href={detailState.detail.opening_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open posting
                    </a>
                  ) : null}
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

              <div className="openings-section-grid">
                <section className="openings-section">
                  <div className="openings-section__header">
                    <h4>Links</h4>
                    <small>Stored URLs only</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Canonical URL</span>
                      <strong>{detailState.detail.canonical_url ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Posting URL</span>
                      <strong>{detailState.detail.posting_url ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Last seen</span>
                      <strong>{formatTimestamp(detailState.detail.last_seen_at)}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Created</span>
                      <strong>{formatTimestamp(detailState.detail.created_at)}</strong>
                    </div>
                  </div>
                </section>

                <section className="openings-section">
                  <div className="openings-section__header">
                    <h4>Linked applications</h4>
                    <small>{detailState.applications.length} rows</small>
                  </div>
                  {detailState.applications.length > 0 ? (
                    <div className="companies-linked-list">
                      {detailState.applications.map((application) => (
                        <article className="companies-linked-card" key={application.id}>
                          <div className="companies-linked-card__header">
                            <strong>Application #{application.id}</strong>
                            <span
                              className={`status-badge status-badge--${applicationTone(application.status)}`}
                            >
                              {application.status}
                            </span>
                          </div>
                          <p>
                            {application.notes ??
                              application.message_version ??
                              application.result ??
                              "No notes stored"}
                          </p>
                          <small>
                            {formatTimestamp(application.applied_at)} - channel{" "}
                            {application.contact_used ?? "n/a"}
                          </small>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <p className="dashboard-note">
                      No application hand-off exists yet for this opening.
                    </p>
                  )}
                </section>
              </div>

              <section className="openings-section">
                <div className="openings-section__header">
                  <h4>Live feed</h4>
                  <small>{shell.socketState}</small>
                </div>
                {liveMessages.length > 0 ? (
                  <div className="feed-list">
                    {liveMessages.map((message) => (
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
                    Waiting for discovery, qualification, or application events for this opening.
                  </p>
                )}
              </section>

              <p className="dashboard-footnote">
                Detail refreshed at {formatTimestamp(detailState.fetchedAt)} from{" "}
                <code>/api/v1/openings</code> and <code>/api/v1/applications</code>.
              </p>
            </>
          )}
        </article>
      </div>
    </section>
  );
}
