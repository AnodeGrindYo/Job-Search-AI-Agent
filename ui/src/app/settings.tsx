import { useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import {
  type WorkflowStartPreset,
  readWorkflowStartPreset,
  sanitizeWorkflowStartPreset,
  saveWorkflowStartPreset,
} from "./workflow-presets";

type SettingsPayload = {
  app: {
    name: string;
    version: string;
  };
  server: {
    title: string;
    host: string;
    port: number;
    api_prefix: string;
    root_dir: string;
    ui_dist_dir: string;
  };
  runtime: {
    sqlite_path: string;
    data_dir: string;
    docs_dir: string;
    tracking_dir: string;
    crawler: {
      primary_backend: string;
      secondary_backend: string | null;
    };
    llm: {
      primary_model: string;
      secondary_model: string;
    };
    scope: {
      broad_inclusion: boolean;
      include_full_remote: boolean;
      primary_geographies: string[];
    };
  };
  workflow_defaults: {
    persisted: boolean;
    source: string;
    start_payload: WorkflowStartPreset;
  };
  sheets: {
    source_of_truth: string;
    projection_layer: string;
    default_worksheet: string;
    projection_enabled_by_default: boolean;
    credentials: {
      auth_ready: boolean;
      service_account_configured: boolean;
      service_account_path: string | null;
      oauth_client_path: string;
      oauth_client_present: boolean;
    };
  };
  ollama: {
    base_url: string;
    reachable: boolean;
    version: string | null;
    configured_models: {
      primary_model: string;
      secondary_model: string;
    };
    available_model_count: number;
    running_model_count: number;
    available_models: Array<{
      name: string | null;
      model: string | null;
      size: number | null;
      size_vram: number | null;
      expires_at: string | null;
      modified_at: string | null;
      details: Record<string, unknown>;
    }>;
    running_models: Array<{
      name: string | null;
      model: string | null;
      size: number | null;
      size_vram: number | null;
      expires_at: string | null;
      modified_at: string | null;
      details: Record<string, unknown>;
    }>;
    error: string | null;
  };
  docs: Record<string, string>;
};

type PageState =
  | { status: "loading" }
  | { status: "ready"; payload: SettingsPayload }
  | { status: "error"; message: string };

type SaveState =
  | { status: "idle"; detail: string }
  | { status: "ok"; detail: string }
  | { status: "error"; detail: string };

function formatBytes(value: number | null): string {
  if (value === null || value <= 0) {
    return "n/a";
  }
  const units = ["B", "KB", "MB", "GB", "TB"];
  let size = value;
  let unitIndex = 0;
  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex += 1;
  }
  return `${size.toFixed(size >= 10 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

function formatNullableNumber(value: number | null): string {
  return value === null ? "" : String(value);
}

function parseNullableInteger(value: string): number | null {
  if (value.trim() === "") {
    return null;
  }
  const parsed = Number.parseInt(value, 10);
  return Number.isInteger(parsed) ? Math.max(0, parsed) : null;
}

function parseConfidence(value: string): number {
  const parsed = Number.parseFloat(value);
  if (!Number.isFinite(parsed)) {
    return 0;
  }
  return Math.min(1, Math.max(0, parsed));
}

function statusTone(state: "ok" | "warn" | "muted" | "live") {
  return `status-badge status-badge--${state}`;
}

async function copyText(value: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch {
    return false;
  }
}

export function SettingsPage() {
  const [pageState, setPageState] = useState<PageState>({ status: "loading" });
  const [presetDraft, setPresetDraft] = useState<WorkflowStartPreset | null>(null);
  const [saveState, setSaveState] = useState<SaveState>({
    status: "idle",
    detail: "Browser-local workflow presets are not saved server-side yet.",
  });

  useEffect(() => {
    let active = true;

    apiClient
      .get<SettingsPayload>("/settings")
      .then((payload) => {
        if (!active) {
          return;
        }
        const defaults = sanitizeWorkflowStartPreset(payload.workflow_defaults.start_payload);
        setPageState({ status: "ready", payload });
        setPresetDraft(readWorkflowStartPreset(defaults));
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        setPageState({
          status: "error",
          message: error instanceof Error ? error.message : "Settings request failed",
        });
      });

    return () => {
      active = false;
    };
  }, []);

  const defaultPreset = useMemo(() => {
    if (pageState.status !== "ready") {
      return null;
    }
    return sanitizeWorkflowStartPreset(pageState.payload.workflow_defaults.start_payload);
  }, [pageState]);

  if (pageState.status === "loading" || presetDraft === null) {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Settings</p>
          <h1>Loading runtime settings</h1>
          <p className="page-panel__description">
            The settings page is requesting runtime defaults and local integration status.
          </p>
        </div>
      </section>
    );
  }

  if (pageState.status === "error") {
    return (
      <section className="page-panel">
        <div className="page-panel__header">
          <p className="eyebrow">Settings</p>
          <h1>Settings unavailable</h1>
          <p className="page-panel__description">
            The control room could not load the settings contract.
          </p>
        </div>
        <div className="dashboard-error">
          <span className={statusTone("warn")}>API error</span>
          <p>{pageState.message}</p>
        </div>
      </section>
    );
  }

  const { payload } = pageState;

  const updateDraft = <K extends keyof WorkflowStartPreset>(
    key: K,
    value: WorkflowStartPreset[K],
  ) => {
    setPresetDraft((current) => (current ? { ...current, [key]: value } : current));
  };

  const handleSave = () => {
    saveWorkflowStartPreset(presetDraft);
    setSaveState({
      status: "ok",
      detail: "Workflow presets saved in this browser. Future Machine starts will reuse them.",
    });
  };

  const handleReset = () => {
    if (!defaultPreset) {
      return;
    }
    setPresetDraft(defaultPreset);
    saveWorkflowStartPreset(defaultPreset);
    setSaveState({
      status: "ok",
      detail: "Workflow presets reset to the current backend defaults.",
    });
  };

  return (
    <section className="settings-page">
      <div className="settings-grid">
        <article className="dashboard-panel settings-hero">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Runtime control</p>
              <h3>Settings, integrations, and local operator defaults</h3>
            </div>
            <span className={statusTone(payload.ollama.reachable ? "live" : "warn")}>
              {payload.ollama.reachable ? "Ollama reachable" : "Ollama offline"}
            </span>
          </div>

          <div className="settings-kpi-grid">
            <div className="metric-chip">
              <span>Application version</span>
              <strong>{payload.app.version}</strong>
            </div>
            <div className="metric-chip">
              <span>API prefix</span>
              <strong>{payload.server.api_prefix}</strong>
            </div>
            <div className="metric-chip">
              <span>Source of truth</span>
              <strong>{payload.sheets.source_of_truth}</strong>
            </div>
            <div className="metric-chip">
              <span>Sheets auth</span>
              <strong>{payload.sheets.credentials.auth_ready ? "ready" : "missing"}</strong>
            </div>
          </div>

          <div
            className={`action-banner action-banner--${saveState.status === "error" ? "error" : saveState.status === "ok" ? "ok" : "neutral"}`}
          >
            <strong>
              {payload.workflow_defaults.persisted
                ? "Server-side settings storage active"
                : "Workflow presets are browser-local"}
            </strong>
            <span>
              {payload.workflow_defaults.persisted
                ? "The backend persists these settings."
                : saveState.detail}
            </span>
          </div>

          <div className="control-actions">
            <button type="button" className="primary-action" onClick={handleSave}>
              Save local preset
            </button>
            <button type="button" className="secondary-action" onClick={handleReset}>
              Reset to backend defaults
            </button>
            <button
              type="button"
              className="secondary-action"
              onClick={() => {
                void copyText(JSON.stringify(presetDraft, null, 2)).then((ok) =>
                  setSaveState({
                    status: ok ? "ok" : "error",
                    detail: ok ? "Workflow preset JSON copied to clipboard." : "Clipboard copy failed.",
                  }),
                );
              }}
            >
              Copy preset JSON
            </button>
          </div>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Autopilot defaults</p>
              <h3>Browser-local workflow preset</h3>
            </div>
            <span className={statusTone("muted")}>{payload.workflow_defaults.source}</span>
          </div>

          <div className="settings-form-grid">
            <label className="field">
              <span>Sleep between cycles (seconds)</span>
              <input
                type="number"
                min="0"
                value={presetDraft.sleep_seconds}
                onChange={(event) =>
                  updateDraft("sleep_seconds", Math.max(0, Number.parseInt(event.target.value || "0", 10)))
                }
              />
            </label>
            <label className="field">
              <span>Max cycles</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_cycles)}
                onChange={(event) => updateDraft("max_cycles", parseNullableInteger(event.target.value))}
              />
            </label>
            <label className="field">
              <span>Min confidence</span>
              <input
                type="number"
                min="0"
                max="1"
                step="0.05"
                value={presetDraft.min_confidence}
                onChange={(event) => updateDraft("min_confidence", parseConfidence(event.target.value))}
              />
            </label>
            <label className="field">
              <span>Worksheet name</span>
              <input
                type="text"
                value={presetDraft.worksheet_name}
                onChange={(event) => updateDraft("worksheet_name", event.target.value.trim() || "master_tracker")}
              />
            </label>
            <label className="field">
              <span>Max sources expand</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_sources_expand)}
                onChange={(event) =>
                  updateDraft("max_sources_expand", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Max candidate promotions</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_candidate_promotions)}
                onChange={(event) =>
                  updateDraft("max_candidate_promotions", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Max sources crawl</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_sources_crawl)}
                onChange={(event) =>
                  updateDraft("max_sources_crawl", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Page limit</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.page_limit)}
                onChange={(event) => updateDraft("page_limit", parseNullableInteger(event.target.value))}
              />
            </label>
            <label className="field">
              <span>Links per page</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.links_per_page_limit)}
                onChange={(event) =>
                  updateDraft("links_per_page_limit", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Max companies harvest</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_companies_harvest)}
                onChange={(event) =>
                  updateDraft("max_companies_harvest", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Max companies intelligence</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_companies_intelligence)}
                onChange={(event) =>
                  updateDraft("max_companies_intelligence", parseNullableInteger(event.target.value))
                }
              />
            </label>
            <label className="field">
              <span>Max motivation letters</span>
              <input
                type="number"
                min="1"
                value={formatNullableNumber(presetDraft.max_motivation_letters)}
                onChange={(event) =>
                  updateDraft("max_motivation_letters", parseNullableInteger(event.target.value))
                }
              />
            </label>
          </div>

          <div className="settings-toggle-row">
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={presetDraft.continue_on_error}
                onChange={(event) => updateDraft("continue_on_error", event.target.checked)}
              />
              <span>Continue on error</span>
            </label>
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={presetDraft.dry_run}
                onChange={(event) => updateDraft("dry_run", event.target.checked)}
              />
              <span>Dry run by default</span>
            </label>
          </div>

          <p className="dashboard-footnote">
            These values are applied on future <code>POST /api/v1/workflow/start</code> calls from
            the Machine page in this browser. They are not persisted in SQLite yet.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Sheets projection</p>
              <h3>Optional Google Sheets export state</h3>
            </div>
            <span className={statusTone(payload.sheets.credentials.auth_ready ? "live" : "warn")}>
              {payload.sheets.credentials.auth_ready ? "Auth ready" : "Auth missing"}
            </span>
          </div>

          <div className="metric-grid">
            <div className="metric-chip">
              <span>Projection layer</span>
              <strong>{payload.sheets.projection_layer}</strong>
            </div>
            <div className="metric-chip">
              <span>Default worksheet</span>
              <strong>{payload.sheets.default_worksheet}</strong>
            </div>
          </div>

          <label className="field">
            <span>Spreadsheet ID preset</span>
            <input
              type="text"
              value={presetDraft.spreadsheet_id ?? ""}
              placeholder="Optional; enables sheets_sync on workflow start"
              onChange={(event) =>
                updateDraft(
                  "spreadsheet_id",
                  event.target.value.trim() === "" ? null : event.target.value.trim(),
                )
              }
            />
          </label>

          <div className="settings-path-list">
            <div className="settings-path-row">
              <span>Service account</span>
              <strong>{payload.sheets.credentials.service_account_path ?? "not configured"}</strong>
            </div>
            <div className="settings-path-row">
              <span>OAuth client file</span>
              <strong>{payload.sheets.credentials.oauth_client_path}</strong>
            </div>
          </div>

          <p className="dashboard-note">
            SQLite remains the source of truth. Google Sheets stays an optional projection layer.
          </p>
        </article>

        <article className="dashboard-panel">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Local model runtime</p>
              <h3>Ollama status and available models</h3>
            </div>
            <span className={statusTone(payload.ollama.reachable ? "live" : "warn")}>
              {payload.ollama.reachable ? payload.ollama.version ?? "reachable" : "offline"}
            </span>
          </div>

          <div className="metric-grid">
            <div className="metric-chip">
              <span>Configured primary</span>
              <strong>{payload.ollama.configured_models.primary_model}</strong>
            </div>
            <div className="metric-chip">
              <span>Configured secondary</span>
              <strong>{payload.ollama.configured_models.secondary_model}</strong>
            </div>
            <div className="metric-chip">
              <span>Available models</span>
              <strong>{payload.ollama.available_model_count}</strong>
            </div>
            <div className="metric-chip">
              <span>Running models</span>
              <strong>{payload.ollama.running_model_count}</strong>
            </div>
          </div>

          <p className="dashboard-footnote">
            Base URL: <code>{payload.ollama.base_url}</code>
          </p>

          {payload.ollama.error ? (
            <p className="dashboard-note dashboard-note--warn">{payload.ollama.error}</p>
          ) : null}

          <div className="settings-model-grid">
            <div className="settings-model-stack">
              <p className="eyebrow">Running now</p>
              {payload.ollama.running_models.length > 0 ? (
                payload.ollama.running_models.map((model) => (
                  <article className="settings-model-card" key={`running-${model.name ?? model.model}`}>
                    <strong>{model.name ?? model.model ?? "unknown model"}</strong>
                    <span>VRAM: {formatBytes(model.size_vram)}</span>
                    <span>Expires: {model.expires_at ?? "n/a"}</span>
                  </article>
                ))
              ) : (
                <p className="dashboard-note">No model currently loaded in memory.</p>
              )}
            </div>

            <div className="settings-model-stack">
              <p className="eyebrow">Available locally</p>
              {payload.ollama.available_models.length > 0 ? (
                payload.ollama.available_models.slice(0, 6).map((model) => (
                  <article className="settings-model-card" key={`available-${model.name ?? model.model}`}>
                    <strong>{model.name ?? model.model ?? "unknown model"}</strong>
                    <span>Disk size: {formatBytes(model.size)}</span>
                    <span>
                      Params: {typeof model.details.parameter_size === "string"
                        ? model.details.parameter_size
                        : "n/a"}
                    </span>
                  </article>
                ))
              ) : (
                <p className="dashboard-note">No local model inventory returned by Ollama.</p>
              )}
            </div>
          </div>
        </article>

        <article className="dashboard-panel dashboard-panel--wide">
          <div className="dashboard-panel__header">
            <div>
              <p className="eyebrow">Repository runtime</p>
              <h3>Paths, scope assumptions, and documentation references</h3>
            </div>
            <span className={statusTone("muted")}>{payload.server.title}</span>
          </div>

          <div className="settings-runtime-grid">
            <div className="settings-path-list">
              <div className="settings-path-row">
                <span>SQLite</span>
                <strong>{payload.runtime.sqlite_path}</strong>
              </div>
              <div className="settings-path-row">
                <span>Data dir</span>
                <strong>{payload.runtime.data_dir}</strong>
              </div>
              <div className="settings-path-row">
                <span>Docs dir</span>
                <strong>{payload.runtime.docs_dir}</strong>
              </div>
              <div className="settings-path-row">
                <span>Tracking dir</span>
                <strong>{payload.runtime.tracking_dir}</strong>
              </div>
            </div>

            <div className="settings-runtime-notes">
              <p className="dashboard-note">
                Primary crawler: <code>{payload.runtime.crawler.primary_backend}</code>
              </p>
              <p className="dashboard-note">
                Secondary crawler: <code>{payload.runtime.crawler.secondary_backend ?? "none"}</code>
              </p>
              <p className="dashboard-note">
                Broad inclusion: <strong>{payload.runtime.scope.broad_inclusion ? "on" : "off"}</strong>
              </p>
              <p className="dashboard-note">
                Full remote worldwide: <strong>{payload.runtime.scope.include_full_remote ? "on" : "off"}</strong>
              </p>
              <p className="dashboard-note">
                Primary geographies: {payload.runtime.scope.primary_geographies.join(", ")}
              </p>
            </div>
          </div>

          <div className="settings-doc-grid">
            {Object.entries(payload.docs).map(([label, path]) => (
              <article className="settings-doc-card" key={label}>
                <strong>{label}</strong>
                <code>{path}</code>
                <button
                  type="button"
                  className="secondary-action"
                  onClick={() => {
                    void copyText(path).then((ok) =>
                      setSaveState({
                        status: ok ? "ok" : "error",
                        detail: ok ? `Copied ${path}` : `Failed to copy ${path}`,
                      }),
                    );
                  }}
                >
                  Copy path
                </button>
              </article>
            ))}
          </div>
        </article>
      </div>
    </section>
  );
}
