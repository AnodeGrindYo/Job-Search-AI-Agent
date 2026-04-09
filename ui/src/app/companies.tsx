import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { ApiClientError, apiClient } from "./api";
import { useShellContext } from "./App";

type CompanyListItem = {
  id: number;
  name: string;
  canonical_name: string;
  domain: string | null;
  company_type: string | null;
  sector: string | null;
  headquarters_city: string | null;
  has_toulouse_presence: boolean;
  toulouse_relevance_score: number | null;
  spontaneous_application_possible: boolean;
  fit_score: number | null;
  priority_score: number | null;
  notes: string | null;
  inclusion_reason: string | null;
  openings_count: number;
  applications_count: number;
  has_intelligence: boolean;
  updated_at: string;
};

type CompaniesListPayload = {
  data: CompanyListItem[];
  total: number;
  limit: number;
  offset: number;
};

type CompanyDetail = CompanyListItem & {
  careers_url: string | null;
  ats_type: string | null;
  best_positioning_angle: string | null;
  secondary_positioning_angle: string | null;
  last_investigated_at: string | null;
  next_refresh_at: string | null;
  created_at: string;
};

type CompanyIntelligence = {
  summary_short: string | null;
  products_or_services: string | null;
  technical_signals: string | null;
  ai_signals: string | null;
  why_relevant_for_user: string | null;
  investigation_status: string;
  investigation_confidence: number | null;
  llm_positioning_angle: string | null;
};

type CompanyOpening = {
  id: number;
  raw_title: string;
  normalized_title: string | null;
  normalized_location: string | null;
  remote_type: string | null;
  relevance_score: number | null;
  status: string;
};

type CompanyApplication = {
  id: number;
  application_type: string;
  applied_at: string | null;
  status: string;
  next_followup_at: string | null;
  result: string | null;
  notes: string | null;
};

type PageState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; items: CompanyListItem[]; total: number; fetchedAt: string };

type DetailState =
  | { status: "idle" }
  | { status: "loading"; companyId: number }
  | {
      status: "error";
      companyId: number;
      message: string;
    }
  | {
      status: "ready";
      companyId: number;
      detail: CompanyDetail;
      intelligence: CompanyIntelligence | null;
      openings: CompanyOpening[];
      applications: CompanyApplication[];
      fetchedAt: string;
    };

type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

type CompanySort = "score" | "priority_score" | "fit_score" | "name" | "updated_at";
type CompanyOrder = "asc" | "desc";
type IntelligenceFilter = "all" | "yes" | "no";

const COMPANIES_REFRESH_MS = 30000;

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
    maximumFractionDigits: value > 10 ? 0 : 1,
  }).format(value);
}

function truncate(value: string | null, maxLength = 104): string {
  if (!value) {
    return "n/a";
  }
  return value.length > maxLength ? `${value.slice(0, maxLength - 3)}...` : value;
}

function parseLines(value: string | null): string[] {
  if (!value) {
    return [];
  }
  return value
    .split(/\r?\n|;/)
    .map((part) => part.trim())
    .filter(Boolean);
}

function applicationTone(status: string): "live" | "muted" | "warn" {
  if (["applied", "sent", "interview", "response_received", "accepted"].includes(status)) {
    return "live";
  }
  if (["failed", "rejected", "error"].includes(status)) {
    return "warn";
  }
  return "muted";
}

async function loadCompaniesList(params: {
  search: string;
  minScore: string;
  hasIntelligence: IntelligenceFilter;
  sort: CompanySort;
  order: CompanyOrder;
}): Promise<CompaniesListPayload> {
  const query = new URLSearchParams();
  if (params.search.trim()) {
    query.set("search", params.search.trim());
  }
  if (params.minScore.trim()) {
    query.set("min_score", params.minScore.trim());
  }
  if (params.hasIntelligence !== "all") {
    query.set("has_intelligence", params.hasIntelligence === "yes" ? "true" : "false");
  }
  query.set("sort", params.sort);
  query.set("order", params.order);
  query.set("limit", "30");
  query.set("offset", "0");
  return apiClient.get<CompaniesListPayload>(`/companies?${query.toString()}`);
}

async function loadCompanyDetail(companyId: number) {
  const [detail, intelligence, openings, applications] = await Promise.all([
    apiClient.get<CompanyDetail>(`/companies/${companyId}`),
    apiClient
      .get<CompanyIntelligence>(`/companies/${companyId}/intelligence`)
      .catch((error: unknown) => {
        if (
          error instanceof ApiClientError &&
          error.status === 404 &&
          error.code === "COMPANY_INTELLIGENCE_NOT_FOUND"
        ) {
          return null;
        }
        throw error;
      }),
    apiClient.get<CompanyOpening[]>(`/companies/${companyId}/openings`),
    apiClient.get<CompanyApplication[]>(`/companies/${companyId}/applications`),
  ]);

  return { detail, intelligence, openings, applications };
}

export function CompaniesPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [minScore, setMinScore] = useState("");
  const [hasIntelligence, setHasIntelligence] = useState<IntelligenceFilter>("all");
  const [sort, setSort] = useState<CompanySort>("score");
  const [order, setOrder] = useState<CompanyOrder>("desc");
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedCompanyId, setSelectedCompanyId] = useState<number | null>(null);
  const [detailState, setDetailState] = useState<DetailState>({ status: "idle" });
  const [noteDraft, setNoteDraft] = useState("");
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const payload = await loadCompaniesList({
          search: deferredSearch,
          minScore,
          hasIntelligence,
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
        setSelectedCompanyId((current) => {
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
          message: error instanceof Error ? error.message : "Companies request failed",
        });
      }
    };

    void load();
    const timer = window.setInterval(() => {
      void load();
    }, COMPANIES_REFRESH_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [deferredSearch, hasIntelligence, minScore, order, sort]);

  useEffect(() => {
    if (selectedCompanyId === null) {
      setDetailState({ status: "idle" });
      setNoteDraft("");
      return;
    }

    let active = true;
    setDetailState({ status: "loading", companyId: selectedCompanyId });

    void loadCompanyDetail(selectedCompanyId)
      .then((payload) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "ready",
          companyId: selectedCompanyId,
          detail: payload.detail,
          intelligence: payload.intelligence,
          openings: payload.openings,
          applications: payload.applications,
          fetchedAt: new Date().toISOString(),
        });
        setNoteDraft(payload.detail.notes ?? "");
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "error",
          companyId: selectedCompanyId,
          message: error instanceof Error ? error.message : "Company detail request failed",
        });
      });

    return () => {
      active = false;
    };
  }, [selectedCompanyId]);

  const selectedCompany = detailState.status === "ready" ? detailState.detail : null;
  const hasUnsavedNotes = selectedCompany !== null && noteDraft !== (selectedCompany.notes ?? "");

  const liveMessages = useMemo(() => {
    if (selectedCompany === null) {
      return deferredMessages.slice(0, 6);
    }
    return deferredMessages
      .filter((message) => {
        const data = message.data;
        return (
          ("company_id" in data && data.company_id === selectedCompany.id) ||
          ("company_name" in data && data.company_name === selectedCompany.name) ||
          message.type.includes("company") ||
          message.type.includes("intelligence")
        );
      })
      .slice(0, 6);
  }, [deferredMessages, selectedCompany]);

  async function refreshSelectedCompany(companyId: number) {
    const payload = await loadCompanyDetail(companyId);
    setDetailState({
      status: "ready",
      companyId,
      detail: payload.detail,
      intelligence: payload.intelligence,
      openings: payload.openings,
      applications: payload.applications,
      fetchedAt: new Date().toISOString(),
    });
    setNoteDraft(payload.detail.notes ?? "");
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
                notes: payload.detail.notes,
                openings_count: payload.detail.openings_count,
                applications_count: payload.detail.applications_count,
                has_intelligence: payload.detail.has_intelligence,
                updated_at: payload.detail.updated_at,
                priority_score: payload.detail.priority_score,
                fit_score: payload.detail.fit_score,
              }
            : item,
        ),
      };
    });
  }

  async function handleSaveNotes() {
    if (selectedCompany === null) {
      return;
    }
    setActionState({
      status: "running",
      label: "Saving company notes",
      detail: `Updating notes for ${selectedCompany.name}.`,
    });
    try {
      await apiClient.put<{ notes: string }, CompanyDetail>(`/companies/${selectedCompany.id}`, {
        notes: noteDraft,
      });
      await refreshSelectedCompany(selectedCompany.id);
      setActionState({
        status: "ok",
        label: "Notes updated",
        detail: `Company notes saved for ${selectedCompany.name}.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Notes update failed",
        detail: error instanceof Error ? error.message : "Company update failed",
      });
    }
  }

  async function handleRecrawl() {
    if (selectedCompany === null) {
      return;
    }
    setActionState({
      status: "running",
      label: "Re-crawling company",
      detail: `Refreshing evidence and intelligence for ${selectedCompany.name}.`,
    });
    try {
      const response = await apiClient.post<
        {
          max_pages_per_company: number;
          include_opening_urls: boolean;
          include_source_urls: boolean;
          skip_llm: boolean;
          dry_run: boolean;
        },
        {
          harvest: { status?: string };
          intelligence: { status?: string };
        }
      >(`/companies/${selectedCompany.id}/recrawl`, {
        max_pages_per_company: 10,
        include_opening_urls: true,
        include_source_urls: false,
        skip_llm: false,
        dry_run: false,
      });
      await refreshSelectedCompany(selectedCompany.id);
      setActionState({
        status: "ok",
        label: "Recrawl completed",
        detail: `Harvest ${response.harvest.status ?? "ok"} - intelligence ${response.intelligence.status ?? "ok"}.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Recrawl failed",
        detail: error instanceof Error ? error.message : "Company recrawl failed",
      });
    }
  }

  return (
    <section className="companies-page">
      <article className="dashboard-panel companies-hero">
        <div className="dashboard-panel__header">
          <div>
            <p className="eyebrow">Companies</p>
            <h3>Qualified company inventory</h3>
          </div>
          <span className="status-badge status-badge--muted">
            {pageState.status === "ready" ? `${pageState.total} tracked` : "UI scope"}
          </span>
        </div>

        <div className="companies-toolbar">
          <label className="field companies-field companies-field--search">
            <span>Search</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="name, canonical name, domain, sector, city"
            />
          </label>
          <label className="field companies-field">
            <span>Min score</span>
            <input
              type="number"
              value={minScore}
              onChange={(event) => setMinScore(event.target.value)}
              placeholder="0"
              min="0"
            />
          </label>
          <label className="field companies-field">
            <span>Intelligence</span>
            <select
              value={hasIntelligence}
              onChange={(event) => setHasIntelligence(event.target.value as IntelligenceFilter)}
            >
              <option value="all">All</option>
              <option value="yes">With intelligence</option>
              <option value="no">Without intelligence</option>
            </select>
          </label>
          <label className="field companies-field">
            <span>Sort</span>
            <select value={sort} onChange={(event) => setSort(event.target.value as CompanySort)}>
              <option value="score">Combined score</option>
              <option value="priority_score">Priority score</option>
              <option value="fit_score">Fit score</option>
              <option value="name">Name</option>
              <option value="updated_at">Updated at</option>
            </select>
          </label>
          <label className="field companies-field">
            <span>Order</span>
            <select value={order} onChange={(event) => setOrder(event.target.value as CompanyOrder)}>
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </label>
        </div>
      </article>

      <div className="companies-grid">
        <article className="dashboard-panel companies-table-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Table</p>
              <h3>Company queue</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {pageState.status === "ready" ? formatTimestamp(pageState.fetchedAt) : "loading"}
            </span>
          </div>

          {pageState.status === "loading" ? (
            <p className="dashboard-note">Loading company inventory from `/api/v1/companies`.</p>
          ) : pageState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">API error</span>
              <p>{pageState.message}</p>
            </div>
          ) : pageState.items.length === 0 ? (
            <p className="dashboard-note">No company matched the current filters.</p>
          ) : (
            <div className="companies-table">
              {pageState.items.map((company) => {
                const selected = company.id === selectedCompanyId;
                return (
                  <button
                    type="button"
                    key={company.id}
                    className={selected ? "companies-row companies-row--selected" : "companies-row"}
                    onClick={() => setSelectedCompanyId(company.id)}
                  >
                    <div className="companies-row__main">
                      <div className="companies-row__title">
                        <strong>{company.name}</strong>
                        <span>{company.domain ?? company.canonical_name}</span>
                      </div>
                      <p>{truncate(company.inclusion_reason, 110)}</p>
                    </div>
                    <div className="companies-row__meta">
                      <span
                        className={`status-badge status-badge--${company.has_intelligence ? "live" : "muted"}`}
                      >
                        {company.has_intelligence ? "intel" : "pending"}
                      </span>
                      <div className="companies-row__scores">
                        <span>Priority {formatScore(company.priority_score)}</span>
                        <span>Fit {formatScore(company.fit_score)}</span>
                      </div>
                      <small>
                        {company.openings_count} openings - {company.applications_count} applications
                      </small>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </article>

        <article className="dashboard-panel companies-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Detail</p>
              <h3>Company intelligence panel</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {detailState.status === "ready" ? `#${detailState.detail.id}` : "select a company"}
            </span>
          </div>

          {detailState.status === "idle" ? (
            <p className="dashboard-note">
              Select a company to inspect openings, applications, and intelligence.
            </p>
          ) : detailState.status === "loading" ? (
            <p className="dashboard-note">Loading company detail and intelligence.</p>
          ) : detailState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">Detail error</span>
              <p>{detailState.message}</p>
            </div>
          ) : (
            <>
              <div className="companies-summary">
                <div className="companies-summary__identity">
                  <strong>{detailState.detail.name}</strong>
                  <span>{detailState.detail.domain ?? detailState.detail.canonical_name}</span>
                </div>
                <div className="companies-summary__chips">
                  <span
                    className={`status-badge status-badge--${detailState.intelligence ? "live" : "muted"}`}
                  >
                    {detailState.intelligence
                      ? detailState.intelligence.investigation_status
                      : "no intelligence"}
                  </span>
                  <span className="status-badge status-badge--muted">
                    updated {formatTimestamp(detailState.detail.updated_at)}
                  </span>
                </div>
              </div>

              <div className="companies-metric-grid">
                <div className="metric-chip">
                  <span>Priority score</span>
                  <strong>{formatScore(detailState.detail.priority_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Fit score</span>
                  <strong>{formatScore(detailState.detail.fit_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Toulouse relevance</span>
                  <strong>{formatScore(detailState.detail.toulouse_relevance_score)}</strong>
                </div>
                <div className="metric-chip">
                  <span>ATS type</span>
                  <strong>{detailState.detail.ats_type ?? "n/a"}</strong>
                </div>
              </div>

              <div className="companies-section-grid">
                <section className="companies-section">
                  <div className="companies-section__header">
                    <h4>Profile</h4>
                    <small>{detailState.detail.headquarters_city ?? "city n/a"}</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Company type</span>
                      <strong>{detailState.detail.company_type ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Sector</span>
                      <strong>{detailState.detail.sector ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Toulouse presence</span>
                      <strong>{detailState.detail.has_toulouse_presence ? "yes" : "no"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Spontaneous apply</span>
                      <strong>
                        {detailState.detail.spontaneous_application_possible ? "yes" : "no"}
                      </strong>
                    </div>
                  </div>
                  <p className="dashboard-note">
                    {detailState.detail.best_positioning_angle ??
                      detailState.detail.secondary_positioning_angle ??
                      "No positioning angle stored yet."}
                  </p>
                </section>

                <section className="companies-section">
                  <div className="companies-section__header">
                    <h4>Intelligence</h4>
                    <small>
                      {detailState.intelligence
                        ? `confidence ${formatScore(detailState.intelligence.investigation_confidence)}`
                        : "pending"}
                    </small>
                  </div>
                  {detailState.intelligence ? (
                    <div className="companies-intelligence">
                      <p>{detailState.intelligence.summary_short ?? "No short summary stored."}</p>
                      <ul className="companies-bullet-list">
                        {[
                          ...parseLines(detailState.intelligence.products_or_services),
                          ...parseLines(detailState.intelligence.technical_signals),
                          ...parseLines(detailState.intelligence.ai_signals),
                        ]
                          .slice(0, 5)
                          .map((item) => (
                            <li key={item}>{item}</li>
                          ))}
                      </ul>
                      <p className="dashboard-note">
                        {detailState.intelligence.why_relevant_for_user ??
                          detailState.intelligence.llm_positioning_angle ??
                          "No relevance rationale stored yet."}
                      </p>
                    </div>
                  ) : (
                    <p className="dashboard-note">
                      No intelligence record is stored yet for this company. Use recrawl to refresh
                      evidence and rebuild it.
                    </p>
                  )}
                </section>
              </div>

              <section className="companies-section">
                <div className="companies-section__header">
                  <h4>Bounded actions</h4>
                  <small>Uses existing company mutation APIs only</small>
                </div>
                <div className="control-actions">
                  <button
                    type="button"
                    className="primary-action"
                    onClick={() => {
                      void handleRecrawl();
                    }}
                    disabled={actionState.status === "running"}
                  >
                    Re-crawl company
                  </button>
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={() => {
                      void refreshSelectedCompany(detailState.detail.id);
                    }}
                    disabled={actionState.status === "running"}
                  >
                    Refresh panel
                  </button>
                </div>

                <label className="field companies-notes-field">
                  <span>Notes</span>
                  <textarea
                    value={noteDraft}
                    onChange={(event) => setNoteDraft(event.target.value)}
                    rows={5}
                    placeholder="Bounded edit of the company notes field"
                  />
                </label>
                <div className="control-actions">
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={() => setNoteDraft(detailState.detail.notes ?? "")}
                    disabled={!hasUnsavedNotes || actionState.status === "running"}
                  >
                    Reset draft
                  </button>
                  <button
                    type="button"
                    className="primary-action"
                    onClick={() => {
                      void handleSaveNotes();
                    }}
                    disabled={!hasUnsavedNotes || actionState.status === "running"}
                  >
                    Save notes
                  </button>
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

              <div className="companies-section-grid">
                <section className="companies-section">
                  <div className="companies-section__header">
                    <h4>Openings</h4>
                    <small>{detailState.openings.length} linked rows</small>
                  </div>
                  {detailState.openings.length > 0 ? (
                    <div className="companies-linked-list">
                      {detailState.openings.slice(0, 6).map((opening) => (
                        <article className="companies-linked-card" key={opening.id}>
                          <strong>{opening.normalized_title ?? opening.raw_title}</strong>
                          <p>{opening.normalized_location ?? opening.remote_type ?? "location n/a"}</p>
                          <small>
                            score {formatScore(opening.relevance_score)} - {opening.status}
                          </small>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <p className="dashboard-note">No openings linked to this company yet.</p>
                  )}
                </section>

                <section className="companies-section">
                  <div className="companies-section__header">
                    <h4>Applications</h4>
                    <small>{detailState.applications.length} linked rows</small>
                  </div>
                  {detailState.applications.length > 0 ? (
                    <div className="companies-linked-list">
                      {detailState.applications.slice(0, 6).map((application) => (
                        <article className="companies-linked-card" key={application.id}>
                          <div className="companies-linked-card__header">
                            <strong>Application #{application.id}</strong>
                            <span
                              className={`status-badge status-badge--${applicationTone(application.status)}`}
                            >
                              {application.status}
                            </span>
                          </div>
                          <p>{application.notes ?? application.result ?? application.application_type}</p>
                          <small>
                            {formatTimestamp(application.applied_at)} - next follow-up{" "}
                            {formatTimestamp(application.next_followup_at)}
                          </small>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <p className="dashboard-note">No applications linked to this company yet.</p>
                  )}
                </section>
              </div>

              <section className="companies-section">
                <div className="companies-section__header">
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
                    Waiting for discovery or intelligence events for the selected company.
                  </p>
                )}
              </section>

              <p className="dashboard-footnote">
                Detail refreshed at {formatTimestamp(detailState.fetchedAt)} from{" "}
                <code>/api/v1/companies</code>.
              </p>
            </>
          )}
        </article>
      </div>
    </section>
  );
}
