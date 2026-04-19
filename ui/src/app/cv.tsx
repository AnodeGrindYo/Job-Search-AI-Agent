import { startTransition, useDeferredValue, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import { useShellContext } from "./App";

type CVProfilePayload = {
  id: number;
  headline: string | null;
  summary: string | null;
  target_roles: string[];
  core_skills: string[];
  experiences: Array<Record<string, unknown>>;
  education_entries: Array<Record<string, unknown>>;
  languages: Array<Record<string, unknown>>;
  certifications: Array<Record<string, unknown>>;
  projects: Array<Record<string, unknown>>;
  guided_answers: Record<string, unknown>;
};

type CVDocument = {
  id: number;
  cv_id: number;
  opening_id: number;
  template: CVTemplate;
  language: CVLanguage;
  ats_score: number;
  ats_keywords: string[];
  ats_missing_keywords: string[];
  content: Record<string, unknown>;
  highlights: string[];
  status: string;
  generated_at: string;
  created_at: string;
  updated_at: string;
};

type CVDocumentsPayload = {
  data: CVDocument[];
  total: number;
  limit: number;
  offset: number;
};

type CVTemplate = "modern" | "classic" | "minimal";
type CVLanguage = "fr" | "en" | "es";

type PageState =
  | { status: "loading" }
  | {
      status: "ready";
      profile: CVProfilePayload;
      documents: CVDocument[];
      total: number;
      fetchedAt: string;
    }
  | { status: "error"; message: string };

type ActionState =
  | { status: "idle" }
  | { status: "running"; label: string; detail: string }
  | { status: "ok"; label: string; detail: string }
  | { status: "error"; label: string; detail: string };

const CV_FETCH_LIMIT = 100;
const CV_REFRESH_MS = 30000;
const TEMPLATE_OPTIONS: CVTemplate[] = ["modern", "classic", "minimal"];
const LANGUAGE_OPTIONS: CVLanguage[] = ["fr", "en", "es"];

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

function formatScore(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 }).format(value);
}

function formatAverageScore(value: number | null): string {
  return value === null ? "n/a" : `${formatScore(value)} / 100`;
}

function contentText(content: Record<string, unknown>, key: string): string | null {
  const value = content[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function documentTitle(document: CVDocument): string {
  return (
    contentText(document.content, "target_role") ??
    contentText(document.content, "headline") ??
    `CV document #${document.id}`
  );
}

function describeProfile(profile: CVProfilePayload): string {
  return profile.summary ?? profile.headline ?? "No persisted CV narrative yet.";
}

function profileConfigured(profile: CVProfilePayload): boolean {
  return Boolean(
    profile.headline ||
      profile.summary ||
      profile.target_roles.length > 0 ||
      profile.core_skills.length > 0 ||
      profile.experiences.length > 0,
  );
}

function pdfUrl(documentId: number): string {
  return `/api/v1/cv/documents/${documentId}/pdf`;
}

function mostCommon(values: string[]): string {
  if (values.length === 0) {
    return "n/a";
  }
  const counts = values.reduce<Record<string, number>>((accumulator, value) => {
    accumulator[value] = (accumulator[value] ?? 0) + 1;
    return accumulator;
  }, {});
  return Object.entries(counts).sort((left, right) => right[1] - left[1])[0]?.[0] ?? "n/a";
}

function documentTone(status: string): "live" | "muted" | "warn" {
  if (["generated", "ready", "ok"].includes(status)) {
    return "live";
  }
  if (["failed", "error"].includes(status)) {
    return "warn";
  }
  return "muted";
}

async function loadCVPage(): Promise<{
  profile: CVProfilePayload;
  documents: CVDocument[];
  total: number;
}> {
  const query = new URLSearchParams({
    limit: String(CV_FETCH_LIMIT),
    offset: "0",
  });
  const [profile, documents] = await Promise.all([
    apiClient.get<CVProfilePayload>("/cv/profile"),
    apiClient.get<CVDocumentsPayload>(`/cv/documents?${query.toString()}`),
  ]);
  return {
    profile,
    documents: documents.data,
    total: documents.total,
  };
}

export function CVBuilderPage() {
  const shell = useShellContext();
  const deferredMessages = useDeferredValue(shell.liveMessages);
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [selectedDocumentId, setSelectedDocumentId] = useState<number | null>(null);
  const [actionState, setActionState] = useState<ActionState>({ status: "idle" });
  const [draft, setDraft] = useState<{
    openingId: string;
    template: CVTemplate;
    language: CVLanguage;
  }>({
    openingId: "",
    template: "modern",
    language: "fr",
  });

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      try {
        const payload = await loadCVPage();
        if (!active) {
          return;
        }
        startTransition(() => {
          setPageState({
            status: "ready",
            profile: payload.profile,
            documents: payload.documents,
            total: payload.total,
            fetchedAt: refreshStamp(),
          });
        });
      } catch (error) {
        if (active) {
          setPageState({
            status: "error",
            message: error instanceof Error ? error.message : "CV API request failed",
          });
        }
      }
    };

    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, CV_REFRESH_MS);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    if (pageState.status !== "ready") {
      return;
    }
    if (pageState.documents.length === 0) {
      setSelectedDocumentId(null);
      return;
    }
    if (!selectedDocumentId || !pageState.documents.some((document) => document.id === selectedDocumentId)) {
      setSelectedDocumentId(pageState.documents[0].id);
    }
  }, [pageState, selectedDocumentId]);

  const selectedDocument = useMemo(() => {
    if (pageState.status !== "ready" || selectedDocumentId === null) {
      return null;
    }
    return pageState.documents.find((document) => document.id === selectedDocumentId) ?? null;
  }, [pageState, selectedDocumentId]);

  const stats = useMemo(() => {
    if (pageState.status !== "ready") {
      return null;
    }
    const documents = pageState.documents;
    const scores = documents.map((document) => document.ats_score).filter(Number.isFinite);
    const averageScore =
      scores.length === 0 ? null : scores.reduce((total, score) => total + score, 0) / scores.length;
    const bestScore = scores.length === 0 ? null : Math.max(...scores);
    const keywordCount = new Set(documents.flatMap((document) => document.ats_keywords)).size;
    const missingKeywordCount = new Set(documents.flatMap((document) => document.ats_missing_keywords)).size;
    return {
      averageScore,
      bestScore,
      keywordCount,
      missingKeywordCount,
      dominantTemplate: mostCommon(documents.map((document) => document.template)),
      languageCount: new Set(documents.map((document) => document.language)).size,
    };
  }, [pageState]);

  const cvFeed = useMemo(
    () => deferredMessages.filter((message) => message.type.includes("cv")).slice(0, 4),
    [deferredMessages],
  );

  async function refreshAfterAction(selectedId?: number) {
    const payload = await loadCVPage();
    setPageState({
      status: "ready",
      profile: payload.profile,
      documents: payload.documents,
      total: payload.total,
      fetchedAt: refreshStamp(),
    });
    if (selectedId) {
      setSelectedDocumentId(selectedId);
    }
  }

  async function handleGenerate() {
    const openingId = Number.parseInt(draft.openingId.trim(), 10);
    if (!Number.isInteger(openingId) || openingId < 1) {
      setActionState({
        status: "error",
        label: "Generation blocked",
        detail: "Enter a persisted opening id greater than zero.",
      });
      return;
    }

    setActionState({
      status: "running",
      label: "Generating CV",
      detail: `Opening #${openingId}, ${draft.template}, ${draft.language}.`,
    });
    try {
      const document = await apiClient.post<
        { opening_id: number; template: CVTemplate; language: CVLanguage },
        CVDocument
      >("/cv/generate", {
        opening_id: openingId,
        template: draft.template,
        language: draft.language,
      });
      await refreshAfterAction(document.id);
      setActionState({
        status: "ok",
        label: "CV generated",
        detail: `Document #${document.id} is available for PDF review.`,
      });
    } catch (error) {
      setActionState({
        status: "error",
        label: "Generation failed",
        detail: error instanceof Error ? error.message : "Unknown CV generation error",
      });
    }
  }

  if (pageState.status === "loading") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">CV Builder</p>
          <h1>Loading CV workspace</h1>
          <p className="page-panel__description">
            The page is requesting the persisted CV profile and generated document gallery.
          </p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">CV Builder</p>
          <h1>CV workspace unavailable</h1>
          <p className="page-panel__description">
            The control room could not load the bounded CV API contract.
          </p>
        </div>
        <div className="dashboard-error">
          <span className="status-badge status-badge--warn">API error</span>
          <p>{pageState.message}</p>
        </div>
      </section>
    );
  }

  const { profile, documents, total, fetchedAt } = pageState;
  const isProfileConfigured = profileConfigured(profile);

  return (
    <section className="cv-builder-page">
      <div className="cv-builder-grid">
        <article className="dashboard-panel cv-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">CV contract</p>
              <h3>Profile, generation, and stored documents</h3>
            </div>
            <span className={`status-badge status-badge--${isProfileConfigured ? "live" : "warn"}`}>
              {isProfileConfigured ? "profile ready" : "profile incomplete"}
            </span>
          </div>

          <div className="cv-stats-grid">
            <div className="metric-chip">
              <span>Generated docs</span>
              <strong>{total}</strong>
            </div>
            <div className="metric-chip">
              <span>Average ATS</span>
              <strong>{formatAverageScore(stats?.averageScore ?? null)}</strong>
            </div>
            <div className="metric-chip">
              <span>Best ATS</span>
              <strong>{formatAverageScore(stats?.bestScore ?? null)}</strong>
            </div>
            <div className="metric-chip">
              <span>Templates</span>
              <strong>{stats?.dominantTemplate ?? "n/a"}</strong>
            </div>
          </div>

          <div className="cv-profile-summary">
            <div>
              <span>Headline</span>
              <strong>{profile.headline ?? "No headline stored"}</strong>
            </div>
            <p>{describeProfile(profile)}</p>
            <div className="cv-pill-row">
              {profile.target_roles.slice(0, 5).map((role) => (
                <span className="status-badge status-badge--muted" key={role}>
                  {role}
                </span>
              ))}
              {profile.core_skills.slice(0, 6).map((skill) => (
                <span className="status-badge status-badge--live" key={skill}>
                  {skill}
                </span>
              ))}
              {profile.target_roles.length === 0 && profile.core_skills.length === 0 ? (
                <span className="status-badge status-badge--warn">no target role or skill</span>
              ) : null}
            </div>
          </div>

          <p className="dashboard-footnote">
            This page only uses <code>/api/v1/cv/profile</code>, <code>/api/v1/cv/generate</code>,
            <code>/api/v1/cv/documents</code>, and the document PDF endpoint.
          </p>
        </article>

        <article className="dashboard-panel cv-generation-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Manual generation</p>
              <h3>Generate from an existing opening id</h3>
            </div>
            <span className="status-badge status-badge--muted">{formatTimestamp(fetchedAt)}</span>
          </div>

          <div className="cv-generation-form">
            <label className="field">
              <span>Opening id</span>
              <input
                type="number"
                min="1"
                inputMode="numeric"
                value={draft.openingId}
                onChange={(event) => setDraft((current) => ({ ...current, openingId: event.target.value }))}
                placeholder="123"
              />
            </label>
            <label className="field">
              <span>Template</span>
              <select
                value={draft.template}
                onChange={(event) =>
                  setDraft((current) => ({ ...current, template: event.target.value as CVTemplate }))
                }
              >
                {TEMPLATE_OPTIONS.map((template) => (
                  <option key={template} value={template}>
                    {template}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Language</span>
              <select
                value={draft.language}
                onChange={(event) =>
                  setDraft((current) => ({ ...current, language: event.target.value as CVLanguage }))
                }
              >
                {LANGUAGE_OPTIONS.map((language) => (
                  <option key={language} value={language}>
                    {language}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="control-actions">
            <button
              type="button"
              className="primary-action"
              disabled={actionState.status === "running"}
              onClick={() => {
                void handleGenerate();
              }}
            >
              Generate CV
            </button>
            <button
              type="button"
              className="secondary-action"
              disabled={actionState.status === "running"}
              onClick={() => {
                void refreshAfterAction(selectedDocumentId ?? undefined);
              }}
            >
              Refresh gallery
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
            <strong>{actionState.status === "idle" ? "No pending CV action" : actionState.label}</strong>
            <span>
              {actionState.status === "idle"
                ? "The backend must already know the opening id and the CV profile."
                : actionState.detail}
            </span>
          </div>

          <div className="cv-metadata-grid">
            <div className="coverage-row">
              <span>Unique ATS keywords</span>
              <strong>{stats?.keywordCount ?? 0}</strong>
            </div>
            <div className="coverage-row">
              <span>Unique missing keywords</span>
              <strong>{stats?.missingKeywordCount ?? 0}</strong>
            </div>
            <div className="coverage-row">
              <span>Languages used</span>
              <strong>{stats?.languageCount ?? 0}</strong>
            </div>
          </div>
        </article>

        <article className="dashboard-panel cv-gallery-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Generated documents</p>
              <h3>Gallery and ATS evidence</h3>
            </div>
            <span className="status-badge status-badge--muted">{documents.length} loaded</span>
          </div>

          {documents.length === 0 ? (
            <div className="cv-empty-state">
              <strong>No generated CV yet</strong>
              <p>Enter an existing opening id above to create the first stored CV document.</p>
            </div>
          ) : (
            <div className="cv-gallery">
              {documents.map((document) => (
                <button
                  type="button"
                  key={document.id}
                  className={document.id === selectedDocumentId ? "cv-card cv-card--selected" : "cv-card"}
                  onClick={() => setSelectedDocumentId(document.id)}
                >
                  <div className="cv-card__header">
                    <div>
                      <strong>{documentTitle(document)}</strong>
                      <span>Opening #{document.opening_id}</span>
                    </div>
                    <span className={`status-badge status-badge--${documentTone(document.status)}`}>
                      {document.status}
                    </span>
                  </div>
                  <div className="cv-card__meta">
                    <span>{document.template}</span>
                    <span>{document.language}</span>
                    <span>{formatAverageScore(document.ats_score)}</span>
                    <span>{formatTimestamp(document.generated_at)}</span>
                  </div>
                  <p>{document.highlights[0] ?? "No highlight stored for this document."}</p>
                </button>
              ))}
            </div>
          )}
        </article>

        <article className="dashboard-panel cv-preview-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">PDF preview</p>
              <h3>{selectedDocument ? documentTitle(selectedDocument) : "Select a document"}</h3>
            </div>
            {selectedDocument ? (
              <div className="cv-preview-actions">
                <a
                  className="secondary-action"
                  href={pdfUrl(selectedDocument.id)}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open PDF
                </a>
                <a
                  className="secondary-action"
                  href={pdfUrl(selectedDocument.id)}
                  download={`cv-document-${selectedDocument.id}.pdf`}
                >
                  Download PDF
                </a>
              </div>
            ) : null}
          </div>

          {selectedDocument ? (
            <>
              <div className="cv-document-detail">
                <div className="coverage-row">
                  <span>Document id</span>
                  <strong>#{selectedDocument.id}</strong>
                </div>
                <div className="coverage-row">
                  <span>Opening id</span>
                  <strong>#{selectedDocument.opening_id}</strong>
                </div>
                <div className="coverage-row">
                  <span>Updated</span>
                  <strong>{formatTimestamp(selectedDocument.updated_at)}</strong>
                </div>
              </div>

              <div className="cv-keyword-section">
                <div>
                  <span>Matched / target keywords</span>
                  <div className="cv-pill-row">
                    {selectedDocument.ats_keywords.slice(0, 12).map((keyword) => (
                      <span className="status-badge status-badge--live" key={keyword}>
                        {keyword}
                      </span>
                    ))}
                    {selectedDocument.ats_keywords.length === 0 ? (
                      <span className="status-badge status-badge--muted">none stored</span>
                    ) : null}
                  </div>
                </div>
                <div>
                  <span>Missing keywords</span>
                  <div className="cv-pill-row">
                    {selectedDocument.ats_missing_keywords.slice(0, 12).map((keyword) => (
                      <span className="status-badge status-badge--warn" key={keyword}>
                        {keyword}
                      </span>
                    ))}
                    {selectedDocument.ats_missing_keywords.length === 0 ? (
                      <span className="status-badge status-badge--muted">none stored</span>
                    ) : null}
                  </div>
                </div>
              </div>

              <iframe
                className="cv-preview-frame"
                title={`PDF preview for CV document ${selectedDocument.id}`}
                src={pdfUrl(selectedDocument.id)}
              />
            </>
          ) : (
            <div className="cv-empty-state">
              <strong>No document selected</strong>
              <p>The inline PDF preview appears after a generated document is selected.</p>
            </div>
          )}
        </article>

        <article className="dashboard-panel cv-feed-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Live CV feed</p>
              <h3>Realtime CV events</h3>
            </div>
            <span className="status-badge status-badge--muted">{shell.socketState}</span>
          </div>
          {cvFeed.length > 0 ? (
            <div className="feed-list">
              {cvFeed.map((message) => (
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
            <p className="dashboard-note">Waiting for CV events from the shared WebSocket stream.</p>
          )}
        </article>
      </div>
    </section>
  );
}
