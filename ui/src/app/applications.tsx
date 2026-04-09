import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type ApplicationListItem = {
  id: number;
  company_id: number;
  job_opening_id: number | null;
  application_target_id: number | null;
  applied_at: string | null;
  application_type: string;
  cv_version: string | null;
  message_version: string | null;
  contact_used: string | null;
  status: string;
  next_followup_at: string | null;
  result: string | null;
  evidence_path: string | null;
  notes: string | null;
  company_name: string | null;
  company_canonical_name: string | null;
  opening_title: string | null;
  opening_url: string | null;
};

type ApplicationsListPayload = {
  data: ApplicationListItem[];
  total: number;
  limit: number;
  offset: number;
};

type FunnelAnalytics = {
  openings_total: number;
  qualified_openings: number;
  applications_total: number;
  responses_total: number;
  interviews_total: number;
  by_status: Array<{
    status: string;
    count: number;
  }>;
  conversion_rates: {
    qualification_rate: number;
    application_rate: number;
    response_rate: number;
    interview_rate: number;
  };
};

type PageState =
  | { status: "loading" }
  | {
      status: "ready";
      items: ApplicationListItem[];
      total: number;
      funnel: FunnelAnalytics;
      fetchedAt: string;
    }
  | { status: "error"; message: string };

type DetailState =
  | { status: "idle" }
  | { status: "loading"; applicationId: number }
  | { status: "error"; applicationId: number; message: string }
  | {
      status: "ready";
      applicationId: number;
      detail: ApplicationListItem;
      fetchedAt: string;
    };

type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

type SortOrder = "asc" | "desc";
type ApplicationSort = "applied_at" | "status" | "company_name" | "opening_title" | "id";
type ApplicationStatusFilter =
  | "all"
  | "draft"
  | "queued"
  | "sent"
  | "applied"
  | "submitted"
  | "response"
  | "interview"
  | "offer"
  | "accepted"
  | "rejected"
  | "withdrawn";

type ApplicationBoardColumn = "pending" | "sent" | "response" | "interview";

const APPLICATIONS_REFRESH_MS = 30000;
const APPLICATIONS_FETCH_LIMIT = 200;

const STATUS_OPTIONS: ApplicationStatusFilter[] = [
  "all",
  "draft",
  "queued",
  "sent",
  "applied",
  "submitted",
  "response",
  "interview",
  "offer",
  "accepted",
  "rejected",
  "withdrawn",
];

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

function formatRate(value: number): string {
  return new Intl.NumberFormat("fr-FR", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(value);
}

function applicationTone(status: string): "live" | "muted" | "warn" {
  if (["sent", "applied", "submitted", "interview", "offer", "accepted", "response"].includes(status)) {
    return "live";
  }
  if (["rejected", "withdrawn", "failed", "error"].includes(status)) {
    return "warn";
  }
  return "muted";
}

function truncate(value: string | null, maxLength = 112): string {
  if (!value) {
    return "No note stored.";
  }
  return value.length > maxLength ? `${value.slice(0, maxLength - 3)}...` : value;
}

function normalizeSearch(value: string): string {
  return value.trim().toLowerCase();
}

function classifyStatus(status: string): ApplicationBoardColumn {
  if (["draft", "queued"].includes(status)) {
    return "pending";
  }
  if (["sent", "applied", "submitted"].includes(status)) {
    return "sent";
  }
  if (["interview", "accepted"].includes(status)) {
    return "interview";
  }
  return "response";
}

function columnTitle(column: ApplicationBoardColumn): string {
  switch (column) {
    case "pending":
      return "Pending auto";
    case "sent":
      return "Sent";
    case "response":
      return "Response";
    case "interview":
      return "Interview+";
  }
}

function columnDescription(column: ApplicationBoardColumn): string {
  switch (column) {
    case "pending":
      return "Draft and queued hand-offs before or during send.";
    case "sent":
      return "Applications already emitted through a bounded channel.";
    case "response":
      return "Replies, offers, and terminal outcomes.";
    case "interview":
      return "Interview-stage and accepted applications.";
  }
}

async function loadApplicationsPage(params: {
  status: ApplicationStatusFilter;
  companyId: string;
  openingId: string;
  sort: ApplicationSort;
  order: SortOrder;
}): Promise<{ list: ApplicationsListPayload; funnel: FunnelAnalytics }> {
  const query = new URLSearchParams();
  if (params.status !== "all") {
    query.set("status", params.status);
  }
  if (params.companyId.trim()) {
    query.set("company_id", params.companyId.trim());
  }
  if (params.openingId.trim()) {
    query.set("opening_id", params.openingId.trim());
  }
  query.set("sort", params.sort);
  query.set("order", params.order);
  query.set("limit", String(APPLICATIONS_FETCH_LIMIT));
  query.set("offset", "0");

  const [list, funnel] = await Promise.all([
    apiClient.get<ApplicationsListPayload>(`/applications?${query.toString()}`),
    apiClient.get<FunnelAnalytics>("/analytics/funnel"),
  ]);

  return { list, funnel };
}

async function loadApplicationDetail(applicationId: number): Promise<ApplicationListItem> {
  return apiClient.get<ApplicationListItem>(`/applications/${applicationId}`);
}

export function ApplicationsPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [statusFilter, setStatusFilter] = useState<ApplicationStatusFilter>("all");
  const [companyIdFilter, setCompanyIdFilter] = useState("");
  const [openingIdFilter, setOpeningIdFilter] = useState("");
  const [sort, setSort] = useState<ApplicationSort>("applied_at");
  const [order, setOrder] = useState<SortOrder>("desc");
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedApplicationId, setSelectedApplicationId] = useState<number | null>(null);
  const [detailState, setDetailState] = useState<DetailState>({ status: "idle" });
  const [statusDraft, setStatusDraft] = useState<ApplicationStatusFilter>("draft");
  const [channelDraft, setChannelDraft] = useState("");
  const [notesDraft, setNotesDraft] = useState("");
  const [messageVersionDraft, setMessageVersionDraft] = useState("");
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });

  useEffect(() => {
    let active = true;

    const load = async () => {
      try {
        const payload = await loadApplicationsPage({
          status: statusFilter,
          companyId: companyIdFilter,
          openingId: openingIdFilter,
          sort,
          order,
        });
        if (!active) {
          return;
        }
        startTransition(() => {
          setPageState({
            status: "ready",
            items: payload.list.data,
            total: payload.list.total,
            funnel: payload.funnel,
            fetchedAt: new Date().toISOString(),
          });
        });
        setSelectedApplicationId((current) => {
          if (payload.list.data.length === 0) {
            return null;
          }
          if (current !== null && payload.list.data.some((item) => item.id === current)) {
            return current;
          }
          return payload.list.data[0].id;
        });
      } catch (error) {
        if (!active) {
          return;
        }
        setPageState({
          status: "error",
          message: error instanceof Error ? error.message : "Applications request failed",
        });
      }
    };

    void load();
    const timer = window.setInterval(() => {
      void load();
    }, APPLICATIONS_REFRESH_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [companyIdFilter, openingIdFilter, order, sort, statusFilter]);

  useEffect(() => {
    if (selectedApplicationId === null) {
      setDetailState({ status: "idle" });
      setStatusDraft("draft");
      setChannelDraft("");
      setNotesDraft("");
      setMessageVersionDraft("");
      return;
    }

    let active = true;
    setDetailState({ status: "loading", applicationId: selectedApplicationId });

    void loadApplicationDetail(selectedApplicationId)
      .then((detail) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "ready",
          applicationId: selectedApplicationId,
          detail,
          fetchedAt: new Date().toISOString(),
        });
        setStatusDraft(detail.status as ApplicationStatusFilter);
        setChannelDraft(detail.contact_used ?? "");
        setNotesDraft(detail.notes ?? "");
        setMessageVersionDraft(detail.message_version ?? "");
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        setDetailState({
          status: "error",
          applicationId: selectedApplicationId,
          message: error instanceof Error ? error.message : "Application detail request failed",
        });
      });

    return () => {
      active = false;
    };
  }, [selectedApplicationId]);

  const visibleItems = useMemo(() => {
    if (pageState.status !== "ready") {
      return [];
    }
    const term = normalizeSearch(deferredSearch);
    if (!term) {
      return pageState.items;
    }
    return pageState.items.filter((item) => {
      const haystacks = [
        item.company_name,
        item.company_canonical_name,
        item.opening_title,
        item.notes,
        item.message_version,
        item.contact_used,
        item.result,
        item.application_type,
      ];
      return haystacks.some((value) => value?.toLowerCase().includes(term));
    });
  }, [deferredSearch, pageState]);

  const boardColumns = useMemo(() => {
    const grouped = new Map<ApplicationBoardColumn, ApplicationListItem[]>(
      [
        ["pending", []],
        ["sent", []],
        ["response", []],
        ["interview", []],
      ],
    );
    visibleItems.forEach((item) => {
      grouped.get(classifyStatus(item.status))?.push(item);
    });
    return (["pending", "sent", "response", "interview"] as const).map((column) => ({
      key: column,
      title: columnTitle(column),
      description: columnDescription(column),
      items: grouped.get(column) ?? [],
    }));
  }, [visibleItems]);

  const selectedApplication = detailState.status === "ready" ? detailState.detail : null;
  const hasOperationChanges =
    selectedApplication !== null &&
    (statusDraft !== selectedApplication.status ||
      channelDraft !== (selectedApplication.contact_used ?? "") ||
      notesDraft !== (selectedApplication.notes ?? ""));
  const hasLetterChanges =
    selectedApplication !== null &&
    messageVersionDraft.trim() !== (selectedApplication.message_version ?? "");

  const responseRate =
    pageState.status === "ready" ? pageState.funnel.conversion_rates.response_rate : 0;
  const uncoveredQualified =
    pageState.status === "ready"
      ? Math.max(pageState.funnel.qualified_openings - pageState.funnel.applications_total, 0)
      : 0;
  const followupPending =
    pageState.status === "ready"
      ? pageState.items.filter((item) => item.next_followup_at !== null).length
      : 0;

  const liveMessages = useMemo(() => {
    if (selectedApplication === null) {
      return deferredMessages
        .filter((message) => {
          return (
            message.type.includes("application") ||
            message.type.includes("followup") ||
            message.type.includes("interview") ||
            message.type.includes("letter")
          );
        })
        .slice(0, 6);
    }
    return deferredMessages
      .filter((message) => {
        const data = message.data as Record<string, unknown>;
        return (
          data.application_id === selectedApplication.id ||
          message.type.includes("application") ||
          message.type.includes("followup") ||
          message.type.includes("interview")
        );
      })
      .slice(0, 6);
  }, [deferredMessages, selectedApplication]);

  async function refreshSelectedApplication(applicationId: number) {
    const detail = await loadApplicationDetail(applicationId);
    setDetailState({
      status: "ready",
      applicationId,
      detail,
      fetchedAt: new Date().toISOString(),
    });
    setStatusDraft(detail.status as ApplicationStatusFilter);
    setChannelDraft(detail.contact_used ?? "");
    setNotesDraft(detail.notes ?? "");
    setMessageVersionDraft(detail.message_version ?? "");
    setPageState((current) => {
      if (current.status !== "ready") {
        return current;
      }
      return {
        ...current,
        items: current.items.map((item) =>
          item.id === detail.id
            ? {
                ...item,
                ...detail,
              }
            : item,
        ),
      };
    });
  }

  async function handleSaveOperations() {
    if (selectedApplication === null) {
      return;
    }
    setActionState({
      status: "running",
      label: "Updating application",
      detail: `Saving status, channel, and notes for application #${selectedApplication.id}.`,
    });
    try {
      const updated = await apiClient.patch<
        { status: string; channel: string | null; notes: string | null },
        ApplicationListItem
      >(`/applications/${selectedApplication.id}`, {
        status: statusDraft,
        channel: channelDraft.trim() || null,
        notes: notesDraft.trim() || null,
      });
      await refreshSelectedApplication(updated.id);
      setActionState({
        status: "ok",
        label: "Application updated",
        detail: `Application #${updated.id} is now ${updated.status}.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Application update failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  async function handleSaveLetter() {
    if (selectedApplication === null) {
      return;
    }
    setActionState({
      status: "running",
      label: "Updating letter metadata",
      detail: `Saving message_version for application #${selectedApplication.id}.`,
    });
    try {
      const updated = await apiClient.put<
        { message_version: string },
        ApplicationListItem & { letter_storage?: { kind: string; field: string } }
      >(`/applications/${selectedApplication.id}/letter`, {
        message_version: messageVersionDraft.trim(),
      });
      await refreshSelectedApplication(updated.id);
      setActionState({
        status: "ok",
        label: "Letter metadata updated",
        detail: `Stored as ${updated.letter_storage?.field ?? "message_version"}.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Letter metadata update failed",
        detail: error instanceof Error ? error.message : "Unknown error",
      });
    }
  }

  return (
    <section className="applications-page">
      <article className="dashboard-panel applications-hero">
        <div className="dashboard-panel__header">
          <div>
            <p className="eyebrow">Applications</p>
            <h3>Operational application flow</h3>
          </div>
          <span className="status-badge status-badge--muted">
            {pageState.status === "ready"
              ? `${visibleItems.length} visible / ${pageState.total} total`
              : "UI scope"}
          </span>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <strong>
              {pageState.status === "ready" ? pageState.funnel.applications_total : "—"}
            </strong>
            <div className="stat-card__meta">
              <span>Applications started</span>
              <span className="delta">
                {pageState.status === "ready"
                  ? `${pageState.funnel.qualified_openings} qualified openings`
                  : "analytics pending"}
              </span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{pageState.status === "ready" ? formatRate(responseRate) : "—"}</strong>
            <div className="stat-card__meta">
              <span>Response rate</span>
              <span className="delta">
                {pageState.status === "ready"
                  ? `${pageState.funnel.responses_total} responses`
                  : "analytics pending"}
              </span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{pageState.status === "ready" ? pageState.funnel.interviews_total : "—"}</strong>
            <div className="stat-card__meta">
              <span>Interview-stage rows</span>
              <span className="delta">{pageState.status === "ready" ? "live funnel" : "pending"}</span>
            </div>
          </div>
          <div className="stat-card">
            <strong>{pageState.status === "ready" ? uncoveredQualified : "—"}</strong>
            <div className="stat-card__meta">
              <span>Qualified not yet covered</span>
              <span className="delta">
                {pageState.status === "ready"
                  ? `${followupPending} with next follow-up date`
                  : "pending"}
              </span>
            </div>
          </div>
        </div>

        <div className="applications-toolbar">
          <label className="field applications-field applications-field--search">
            <span>Search</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="company, opening, notes, channel, message version"
            />
          </label>
          <label className="field applications-field">
            <span>Status</span>
            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as ApplicationStatusFilter)}
            >
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status === "all" ? "All" : status}
                </option>
              ))}
            </select>
          </label>
          <label className="field applications-field">
            <span>Company ID</span>
            <input
              type="number"
              min="1"
              value={companyIdFilter}
              onChange={(event) => setCompanyIdFilter(event.target.value)}
              placeholder="optional"
            />
          </label>
          <label className="field applications-field">
            <span>Opening ID</span>
            <input
              type="number"
              min="1"
              value={openingIdFilter}
              onChange={(event) => setOpeningIdFilter(event.target.value)}
              placeholder="optional"
            />
          </label>
          <label className="field applications-field">
            <span>Sort</span>
            <select value={sort} onChange={(event) => setSort(event.target.value as ApplicationSort)}>
              <option value="applied_at">Applied at</option>
              <option value="status">Status</option>
              <option value="company_name">Company</option>
              <option value="opening_title">Opening</option>
              <option value="id">ID</option>
            </select>
          </label>
          <label className="field applications-field">
            <span>Order</span>
            <select value={order} onChange={(event) => setOrder(event.target.value as SortOrder)}>
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </label>
        </div>
      </article>

      <div className="applications-grid">
        <article className="dashboard-panel applications-board-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Kanban</p>
              <h3>Bounded operations board</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {pageState.status === "ready" ? formatTimestamp(pageState.fetchedAt) : "loading"}
            </span>
          </div>

          {pageState.status === "loading" ? (
            <p className="dashboard-note">Loading application board from `/api/v1/applications`.</p>
          ) : pageState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">API error</span>
              <p>{pageState.message}</p>
            </div>
          ) : visibleItems.length === 0 ? (
            <p className="dashboard-note">No application matched the current filters.</p>
          ) : (
            <div className="applications-board">
              {boardColumns.map((column) => (
                <section className="application-column" key={column.key}>
                  <div className="application-column__header">
                    <div>
                      <strong>{column.title}</strong>
                      <p>{column.description}</p>
                    </div>
                    <span className="status-badge status-badge--muted">{column.items.length}</span>
                  </div>

                  <div className="application-column__body">
                    {column.items.length > 0 ? (
                      column.items.map((application) => {
                        const selected = application.id === selectedApplicationId;
                        return (
                          <button
                            type="button"
                            key={application.id}
                            className={
                              selected ? "application-card application-card--selected" : "application-card"
                            }
                            onClick={() => setSelectedApplicationId(application.id)}
                          >
                            <div className="application-card__header">
                              <strong>
                                {application.company_name ??
                                  application.company_canonical_name ??
                                  `Company #${application.company_id}`}
                              </strong>
                              <span
                                className={`status-badge status-badge--${applicationTone(application.status)}`}
                              >
                                {application.status}
                              </span>
                            </div>
                            <p className="application-card__title">
                              {application.opening_title ?? application.application_type}
                            </p>
                            <p className="application-card__body">
                              {truncate(application.notes ?? application.result ?? application.message_version)}
                            </p>
                            <div className="application-card__meta">
                              <small>{formatTimestamp(application.applied_at)}</small>
                              <small>{application.contact_used ?? "channel n/a"}</small>
                            </div>
                          </button>
                        );
                      })
                    ) : (
                      <p className="dashboard-note">No card in this column for the current filters.</p>
                    )}
                  </div>
                </section>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel applications-detail-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Detail</p>
              <h3>Application control panel</h3>
            </div>
            <span className="status-badge status-badge--muted">
              {detailState.status === "ready" ? `#${detailState.detail.id}` : "select a card"}
            </span>
          </div>

          {detailState.status === "idle" ? (
            <p className="dashboard-note">
              Select an application to inspect matching context, update bounded operational fields,
              and edit stored letter metadata.
            </p>
          ) : detailState.status === "loading" ? (
            <p className="dashboard-note">Loading selected application detail.</p>
          ) : detailState.status === "error" ? (
            <div className="dashboard-error">
              <span className="status-badge status-badge--warn">Detail error</span>
              <p>{detailState.message}</p>
            </div>
          ) : (
            <>
              <div className="applications-summary">
                <div className="applications-summary__identity">
                  <strong>
                    {detailState.detail.company_name ??
                      detailState.detail.company_canonical_name ??
                      `Company #${detailState.detail.company_id}`}
                  </strong>
                  <span>{detailState.detail.opening_title ?? detailState.detail.application_type}</span>
                </div>
                <div className="applications-summary__chips">
                  <span
                    className={`status-badge status-badge--${applicationTone(detailState.detail.status)}`}
                  >
                    {detailState.detail.status}
                  </span>
                  <span className="status-badge status-badge--muted">
                    updated {formatTimestamp(detailState.detail.applied_at)}
                  </span>
                </div>
              </div>

              <div className="applications-metric-grid">
                <div className="metric-chip">
                  <span>Application type</span>
                  <strong>{detailState.detail.application_type}</strong>
                </div>
                <div className="metric-chip">
                  <span>Channel</span>
                  <strong>{detailState.detail.contact_used ?? "n/a"}</strong>
                </div>
                <div className="metric-chip">
                  <span>Next follow-up</span>
                  <strong>{formatTimestamp(detailState.detail.next_followup_at)}</strong>
                </div>
                <div className="metric-chip">
                  <span>Result</span>
                  <strong>{detailState.detail.result ?? "n/a"}</strong>
                </div>
              </div>

              <div className="applications-section-grid">
                <section className="applications-section">
                  <div className="applications-section__header">
                    <h4>Operational fields</h4>
                    <small>Uses `PATCH /api/v1/applications/{'{id}'}`</small>
                  </div>

                  <label className="field">
                    <span>Status</span>
                    <select
                      value={statusDraft}
                      onChange={(event) =>
                        setStatusDraft(event.target.value as ApplicationStatusFilter)
                      }
                    >
                      {STATUS_OPTIONS.filter((status) => status !== "all").map((status) => (
                        <option key={status} value={status}>
                          {status}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="field">
                    <span>Channel</span>
                    <input
                      type="text"
                      value={channelDraft}
                      onChange={(event) => setChannelDraft(event.target.value)}
                      placeholder="email, linkedin, portal, ats"
                    />
                  </label>

                  <label className="field companies-notes-field">
                    <span>Notes</span>
                    <textarea
                      value={notesDraft}
                      onChange={(event) => setNotesDraft(event.target.value)}
                      rows={5}
                      placeholder="Bounded operational notes"
                    />
                  </label>

                  <div className="control-actions">
                    <button
                      type="button"
                      className="secondary-action"
                      disabled={!hasOperationChanges || actionState.status === "running"}
                      onClick={() => {
                        setStatusDraft(detailState.detail.status as ApplicationStatusFilter);
                        setChannelDraft(detailState.detail.contact_used ?? "");
                        setNotesDraft(detailState.detail.notes ?? "");
                      }}
                    >
                      Reset draft
                    </button>
                    <button
                      type="button"
                      className="primary-action"
                      disabled={!hasOperationChanges || actionState.status === "running"}
                      onClick={() => {
                        void handleSaveOperations();
                      }}
                    >
                      Save operations
                    </button>
                  </div>
                </section>

                <section className="applications-section">
                  <div className="applications-section__header">
                    <h4>Letter editor</h4>
                    <small>Stored as metadata only</small>
                  </div>
                  <p className="dashboard-note">
                    The current backend stores only <code>message_version</code>, not a full letter
                    body. This editor remains honest about that limitation.
                  </p>

                  <label className="field">
                    <span>message_version</span>
                    <input
                      type="text"
                      value={messageVersionDraft}
                      onChange={(event) => setMessageVersionDraft(event.target.value)}
                      placeholder="letter-v3, custom-fr-2026-04-09, ..."
                    />
                  </label>

                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>CV version</span>
                      <strong>{detailState.detail.cv_version ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Stored message version</span>
                      <strong>{detailState.detail.message_version ?? "n/a"}</strong>
                    </div>
                  </div>

                  <div className="control-actions">
                    <button
                      type="button"
                      className="secondary-action"
                      disabled={!hasLetterChanges || actionState.status === "running"}
                      onClick={() => setMessageVersionDraft(detailState.detail.message_version ?? "")}
                    >
                      Reset metadata
                    </button>
                    <button
                      type="button"
                      className="primary-action"
                      disabled={!hasLetterChanges || actionState.status === "running" || !messageVersionDraft.trim()}
                      onClick={() => {
                        void handleSaveLetter();
                      }}
                    >
                      Save letter metadata
                    </button>
                  </div>
                </section>
              </div>

              <div className="applications-section-grid">
                <section className="applications-section">
                  <div className="applications-section__header">
                    <h4>Matching context</h4>
                    <small>Stored links and IDs only</small>
                  </div>
                  <div className="coverage-stack">
                    <div className="coverage-row">
                      <span>Company ID</span>
                      <strong>{detailState.detail.company_id}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Opening ID</span>
                      <strong>{detailState.detail.job_opening_id ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Target ID</span>
                      <strong>{detailState.detail.application_target_id ?? "n/a"}</strong>
                    </div>
                    <div className="coverage-row">
                      <span>Evidence path</span>
                      <strong>{detailState.detail.evidence_path ?? "n/a"}</strong>
                    </div>
                  </div>

                  <div className="control-actions">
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
                    <button
                      type="button"
                      className="secondary-action"
                      disabled={actionState.status === "running"}
                      onClick={() => {
                        void refreshSelectedApplication(detailState.detail.id);
                      }}
                    >
                      Refresh detail
                    </button>
                  </div>
                </section>

                <section className="applications-section">
                  <div className="applications-section__header">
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
                      Waiting for application, interview, or follow-up events for this scope.
                    </p>
                  )}
                </section>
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

              <p className="dashboard-footnote">
                Detail refreshed at {formatTimestamp(detailState.fetchedAt)} from{" "}
                <code>/api/v1/applications</code> and <code>/api/v1/analytics/funnel</code>. No
                dedicated follow-up mutation endpoint exists yet, so next-follow-up is currently
                read-only in this page.
              </p>
            </>
          )}
        </article>
      </div>
    </section>
  );
}
