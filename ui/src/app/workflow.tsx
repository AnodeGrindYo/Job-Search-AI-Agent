import { useMemo, useState } from "react";

import { ApiClientError, apiClient } from "./api";

type WorkflowStepName =
  | "seed_discovery"
  | "source_expansion"
  | "candidate_promotion"
  | "crawl_openings"
  | "qualification"
  | "cv_generation"
  | "company_evidence_harvest"
  | "company_intelligence"
  | "candidate_generation"
  | "auto_apply"
  | "followup_dispatch"
  | "response_detection"
  | "master_tracker_refresh"
  | "sheets_sync";

type CampaignPayload = {
  once: boolean;
  max_cycles: number | null;
  sleep_seconds: number;
  continue_on_error: boolean;
  dry_run: boolean;
  spreadsheet_id: string | null;
  worksheet_name: string | null;
  max_sources_expand: number | null;
  max_candidate_promotions: number | null;
  max_sources_crawl: number | null;
  max_cv_generations: number | null;
  max_companies_harvest: number | null;
  max_companies_intelligence: number | null;
  max_motivation_letters: number | null;
  page_limit: number | null;
  links_per_page_limit: number | null;
  min_confidence: number;
};

type WorkflowStatus = {
  running: boolean;
  pid: number | null;
  current_cycle: number | null;
  current_step: string | null;
  stop_requested: boolean;
  workflow_run_status: string | null;
};

type ListPayload = {
  data: Array<Record<string, unknown>>;
  total: number;
  limit: number;
  offset: number;
};

type Snapshot = {
  openings: number;
  drafts: number;
  queued: number;
  companies: number;
  exceptions: number;
};

type LogEntry = {
  id: number;
  status: "ok" | "error";
  title: string;
  detail: string;
};

type VolumePreset = "smoke" | "pilot" | "production";

const DEFAULT_CV = `Colle ton CV ici en Markdown ou en texte brut.

Le système l'utilise pour construire ton profil local, générer les variantes de CV,
préparer les lettres et qualifier les offres.`;

const TARGET_STEPS: WorkflowStepName[] = [
  "seed_discovery",
  "source_expansion",
  "candidate_promotion",
  "crawl_openings",
  "qualification",
  "company_evidence_harvest",
  "company_intelligence",
  "cv_generation",
  "candidate_generation",
  "master_tracker_refresh",
];

const VOLUME_PRESETS: Record<VolumePreset, CampaignPayload> = {
  smoke: {
    once: true,
    max_cycles: 1,
    sleep_seconds: 300,
    continue_on_error: true,
    dry_run: true,
    spreadsheet_id: null,
    worksheet_name: "master_tracker",
    max_sources_expand: 5,
    max_candidate_promotions: 15,
    max_sources_crawl: 5,
    max_cv_generations: 10,
    max_companies_harvest: 10,
    max_companies_intelligence: 10,
    max_motivation_letters: 10,
    page_limit: 1,
    links_per_page_limit: 15,
    min_confidence: 0.5,
  },
  pilot: {
    once: true,
    max_cycles: 1,
    sleep_seconds: 300,
    continue_on_error: true,
    dry_run: true,
    spreadsheet_id: null,
    worksheet_name: "master_tracker",
    max_sources_expand: 20,
    max_candidate_promotions: 60,
    max_sources_crawl: 25,
    max_cv_generations: 50,
    max_companies_harvest: 50,
    max_companies_intelligence: 50,
    max_motivation_letters: 50,
    page_limit: 2,
    links_per_page_limit: 25,
    min_confidence: 0.5,
  },
  production: {
    once: true,
    max_cycles: 1,
    sleep_seconds: 300,
    continue_on_error: true,
    dry_run: true,
    spreadsheet_id: null,
    worksheet_name: "master_tracker",
    max_sources_expand: 50,
    max_candidate_promotions: 150,
    max_sources_crawl: 75,
    max_cv_generations: 200,
    max_companies_harvest: 150,
    max_companies_intelligence: 150,
    max_motivation_letters: 200,
    page_limit: 3,
    links_per_page_limit: 35,
    min_confidence: 0.55,
  },
};

function asJson(value: unknown): string {
  return JSON.stringify(value, null, 2);
}

function errorText(error: unknown): string {
  if (error instanceof ApiClientError) {
    return `${error.status}${error.code ? ` ${error.code}` : ""}: ${error.message}`;
  }
  return error instanceof Error ? error.message : "Erreur inconnue";
}

function count(payload: ListPayload): number {
  return Number.isFinite(payload.total) ? payload.total : payload.data.length;
}

function stepLabel(step: string | null): string {
  if (!step) {
    return "en attente";
  }
  return step
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function Metric({ value, label }: { value: number | string; label: string }) {
  return (
    <div className="jobfinder-metric">
      <strong>{value}</strong>
      <span>{label}</span>
    </div>
  );
}

export function WorkflowPage() {
  const [cvText, setCvText] = useState(DEFAULT_CV);
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [targetRole, setTargetRole] = useState("Développeur full-stack / Python / automation");
  const [targetLocation, setTargetLocation] = useState("Toulouse, France, full-remote accepté");
  const [targetNotes, setTargetNotes] = useState("Priorité aux entreprises qui recrutent des développeurs, ESN incluses.");
  const [model, setModel] = useState("qwen3:8b");
  const [volume, setVolume] = useState<VolumePreset>("pilot");
  const [campaign, setCampaign] = useState<CampaignPayload>(VOLUME_PRESETS.pilot);
  const [networkConsent, setNetworkConsent] = useState(false);
  const [llmConsent, setLlmConsent] = useState(false);
  const [sendConsent, setSendConsent] = useState(false);
  const [exportConsent, setExportConsent] = useState(false);
  const [sheetsConsent, setSheetsConsent] = useState(false);
  const [sheetId, setSheetId] = useState("");
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [status, setStatus] = useState<WorkflowStatus | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<unknown>(null);
  const [logs, setLogs] = useState<LogEntry[]>([]);

  const readiness = useMemo(() => {
    const items = [
      { label: "CV fourni", ok: cvText.trim().length > 80 },
      { label: "Cible claire", ok: targetRole.trim().length > 3 && targetLocation.trim().length > 3 },
      { label: "LLM autorisé", ok: llmConsent },
      { label: "Réseau autorisé", ok: networkConsent },
      { label: "Envoi réel verrouillé", ok: !sendConsent },
    ];
    return {
      items,
      readyCount: items.filter((item) => item.ok).length,
    };
  }, [cvText, llmConsent, networkConsent, sendConsent, targetLocation, targetRole]);

  function log(statusValue: LogEntry["status"], title: string, detail: string) {
    setLogs((current) => [{ id: Date.now(), status: statusValue, title, detail }, ...current].slice(0, 8));
  }

  async function run<T>(title: string, action: () => Promise<T>): Promise<T | null> {
    setBusy(title);
    try {
      const result = await action();
      setLastResult(result);
      log("ok", title, asJson(result).slice(0, 480));
      return result;
    } catch (error) {
      const detail = errorText(error);
      setLastResult({ error: detail });
      log("error", title, detail);
      return null;
    } finally {
      setBusy(null);
    }
  }

  function chooseVolume(nextVolume: VolumePreset) {
    setVolume(nextVolume);
    setCampaign((current) => ({
      ...VOLUME_PRESETS[nextVolume],
      dry_run: current.dry_run,
      spreadsheet_id: current.spreadsheet_id,
      worksheet_name: current.worksheet_name,
    }));
  }

  async function refreshSnapshot() {
    const [openings, drafts, queued, companies, exceptions] = await Promise.all([
      apiClient.get<ListPayload>("/openings?min_relevance=0.7&limit=100"),
      apiClient.get<ListPayload>("/applications?status=draft&limit=100"),
      apiClient.get<ListPayload>("/applications?status=queued&limit=100"),
      apiClient.get<ListPayload>("/companies?min_score=0.6&limit=100"),
      apiClient.get<unknown>("/admin/reporting/master-tracker?format=json&limit=100&only_needs_review=true&confirm_personal_data_export=true"),
    ]);
    const exceptionPayload = exceptions as { exported_count?: number; data?: unknown[] };
    const nextSnapshot = {
      openings: count(openings),
      drafts: count(drafts),
      queued: count(queued),
      companies: count(companies),
      exceptions: exceptionPayload.exported_count ?? exceptionPayload.data?.length ?? 0,
    };
    setSnapshot(nextSnapshot);
    return nextSnapshot;
  }

  async function refreshStatus() {
    const nextStatus = await apiClient.get<WorkflowStatus>("/workflow/status");
    setStatus(nextStatus);
    return nextStatus;
  }

  async function importCv() {
    if (cvFile) {
      const form = new FormData();
      form.set("file", cvFile);
      form.set("overwrite", "true");
      form.set("skip_llm", "false");
      form.set("model", model);
      form.set("confirm", "true");
      const response = await fetch("/api/v1/profile/import-cv-file", {
        method: "POST",
        body: form,
      });
      const payload = (await response.json()) as unknown;
      if (!response.ok) {
        const errorPayload = payload as { error?: string; code?: string };
        throw new ApiClientError(
          errorPayload.error ?? `API request failed: ${response.status}`,
          response.status,
          errorPayload.code,
        );
      }
      return payload;
    }
    return apiClient.post<Record<string, unknown>, unknown>("/profile/import-cv", {
      cv_text: `${cvText}\n\n## Recherche visee\n${targetRole}\n${targetLocation}\n${targetNotes}`,
      overwrite: true,
      skip_llm: false,
      model,
      confirm: true,
    });
  }

  async function previewCvFile() {
    if (!cvFile) {
      throw new Error("Sélectionne d'abord un fichier CV.");
    }
    const form = new FormData();
    form.set("file", cvFile);
    form.set("skip_llm", "true");
    const response = await fetch("/api/v1/profile/import-cv-file", {
      method: "POST",
      body: form,
    });
    const payload = (await response.json()) as unknown;
    if (!response.ok) {
      const errorPayload = payload as { error?: string; code?: string };
      throw new ApiClientError(
        errorPayload.error ?? `API request failed: ${response.status}`,
        response.status,
        errorPayload.code,
      );
    }
    const data = payload as { cv_text?: string };
    if (data.cv_text) {
      setCvText(data.cv_text);
    }
    return payload;
  }

  async function prepareSources() {
    const seeded = await apiClient.post<Record<string, never>, unknown>("/admin/sources/seed", {});
    const readiness = await apiClient.get<unknown>("/admin/sources/readiness?summary_only=true");
    return { seeded, readiness };
  }

  async function runDryRunCampaign() {
    await importCv();
    await prepareSources();
    const results: Array<{ step: WorkflowStepName; result: unknown }> = [];
    for (const step of TARGET_STEPS) {
      const result = await apiClient.post<CampaignPayload & { step_name: WorkflowStepName }, unknown>(
        "/workflow/step",
        {
          ...campaign,
          dry_run: true,
          step_name: step,
          spreadsheet_id: sheetId.trim() || null,
        },
      );
      results.push({ step, result });
    }
    await refreshStatus();
    await refreshSnapshot();
    return { mode: "simulation", targetRole, targetLocation, results };
  }

  async function startRealCampaign() {
    return apiClient.post<CampaignPayload, unknown>("/workflow/start", {
      ...campaign,
      dry_run: false,
      spreadsheet_id: sheetId.trim() || null,
    });
  }

  const disabled = busy !== null;

  return (
    <main className="jobfinder-root">
      <section className="jobfinder-hero">
        <div className="jobfinder-hero__copy">
          <span className="jobfinder-kicker">FastJobCrawler</span>
          <h1>Fais-moi trouver un emploi.</h1>
          <p>
            Donne ton CV, choisis la cible, lance une campagne. La machine cherche, qualifie,
            génère les dossiers et ne te remonte que les blocages, les risques et les décisions utiles.
          </p>
        </div>
        <div className="jobfinder-status-card">
          <span>État machine</span>
          <strong>{status?.running ? "Campagne active" : "Prête à lancer"}</strong>
          <small>{status?.current_step ? stepLabel(status.current_step) : "Aucune étape en cours"}</small>
          <button type="button" onClick={() => void run("Rafraîchir l'état", refreshStatus)} disabled={disabled}>
            Actualiser
          </button>
        </div>
      </section>

      <section className="jobfinder-layout">
        <aside className="jobfinder-rail">
          <div>
            <span>Préparation</span>
            <strong>{readiness.readyCount}/5</strong>
          </div>
          {readiness.items.map((item) => (
            <div className={item.ok ? "jobfinder-check jobfinder-check--ok" : "jobfinder-check"} key={item.label}>
              <span />
              {item.label}
            </div>
          ))}
          <div className="jobfinder-rail__note">
            Le mode normal est batch-first: pas de validation candidature par candidature sauf exception.
          </div>
        </aside>

        <div className="jobfinder-main">
          <section className="jobfinder-panel jobfinder-panel--focus">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">1. Point de départ</span>
                <h2>Ton CV initial</h2>
              </div>
              <button type="button" disabled={disabled || !llmConsent || (!cvFile && !cvText.trim())} onClick={() => void run("Importer le CV", importCv)}>
                Importer
              </button>
            </div>
            <div className="jobfinder-file-drop">
              <div>
                <strong>{cvFile ? cvFile.name : "Importe ton CV existant"}</strong>
                <span>PDF, DOCX, TXT ou Markdown. Le fichier reste traité par l'API locale.</span>
              </div>
              <label>
                Choisir un fichier
                <input
                  type="file"
                  accept=".pdf,.doc,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  onChange={(event) => setCvFile(event.target.files?.[0] ?? null)}
                />
              </label>
              <button type="button" disabled={disabled || !cvFile} onClick={() => void run("Lire le fichier CV", previewCvFile)}>
                Lire le fichier
              </button>
            </div>
            <textarea value={cvText} onChange={(event) => setCvText(event.target.value)} />
          </section>

          <section className="jobfinder-panel">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">2. Cible</span>
                <h2>Ce que la machine doit chercher</h2>
              </div>
            </div>
            <div className="jobfinder-form-grid">
              <label>
                Poste recherché
                <input value={targetRole} onChange={(event) => setTargetRole(event.target.value)} />
              </label>
              <label>
                Zone et télétravail
                <input value={targetLocation} onChange={(event) => setTargetLocation(event.target.value)} />
              </label>
              <label className="jobfinder-form-grid__wide">
                Doctrine de recherche
                <textarea value={targetNotes} onChange={(event) => setTargetNotes(event.target.value)} />
              </label>
            </div>
          </section>

          <section className="jobfinder-panel">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">3. Volume</span>
                <h2>Combien la machine doit traiter</h2>
              </div>
            </div>
            <div className="jobfinder-volume-row">
              {(["smoke", "pilot", "production"] as VolumePreset[]).map((item) => (
                <button
                  type="button"
                  className={volume === item ? "jobfinder-choice jobfinder-choice--active" : "jobfinder-choice"}
                  onClick={() => chooseVolume(item)}
                  key={item}
                >
                  <strong>{item}</strong>
                  <span>
                    {item === "smoke" ? "test rapide" : item === "pilot" ? "campagne contrôlée" : "haut volume"}
                  </span>
                </button>
              ))}
            </div>
            <div className="jobfinder-metrics">
              <Metric value={campaign.max_sources_crawl ?? "-"} label="sources crawlées" />
              <Metric value={campaign.max_candidate_promotions ?? "-"} label="sources promues" />
              <Metric value={campaign.max_cv_generations ?? "-"} label="CV générés" />
              <Metric value={campaign.max_motivation_letters ?? "-"} label="lettres préparées" />
            </div>
          </section>

          <section className="jobfinder-panel">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">4. Sécurité</span>
                <h2>Ce qui a le droit d'agir</h2>
              </div>
              <span className={sendConsent ? "jobfinder-danger" : "jobfinder-safe"}>
                {sendConsent ? "envoi réel autorisé" : "aucun envoi réel"}
              </span>
            </div>
            <div className="jobfinder-switch-grid">
              <label><input type="checkbox" checked={llmConsent} onChange={(event) => setLlmConsent(event.target.checked)} /> LLM local</label>
              <label><input type="checkbox" checked={networkConsent} onChange={(event) => setNetworkConsent(event.target.checked)} /> Accès réseau</label>
              <label><input type="checkbox" checked={sendConsent} onChange={(event) => setSendConsent(event.target.checked)} /> Envoi réel</label>
              <label><input type="checkbox" checked={exportConsent} onChange={(event) => setExportConsent(event.target.checked)} /> Export données</label>
              <label><input type="checkbox" checked={sheetsConsent} onChange={(event) => setSheetsConsent(event.target.checked)} /> Sync Sheets</label>
            </div>
            <label className="jobfinder-sheet">
              Modèle local
              <input value={model} onChange={(event) => setModel(event.target.value)} />
            </label>
            <label className="jobfinder-sheet">
              Google Sheet optionnel
              <input value={sheetId} onChange={(event) => setSheetId(event.target.value)} placeholder="spreadsheet id" />
            </label>
          </section>

          <section className="jobfinder-command">
            <button
              type="button"
              disabled={disabled || !llmConsent || !networkConsent}
              onClick={() => void run("Lancer une simulation complète", runDryRunCampaign)}
            >
              Lancer une simulation complète
            </button>
            <button
              type="button"
              disabled={disabled || !llmConsent || !networkConsent || !sendConsent}
              onClick={() => void run("Démarrer la campagne réelle", startRealCampaign)}
            >
              Démarrer la campagne réelle
            </button>
            <button type="button" disabled={disabled} onClick={() => void run("Pause campagne", () => apiClient.post<Record<string, never>, unknown>("/workflow/pause", {}))}>
              Pause
            </button>
            <button type="button" disabled={disabled} onClick={() => void run("Stop campagne", () => apiClient.post<Record<string, never>, unknown>("/workflow/stop", {}))}>
              Stop
            </button>
          </section>

          <section className="jobfinder-panel">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">Supervision</span>
                <h2>Ce que la machine a produit</h2>
              </div>
              <button type="button" disabled={disabled || !exportConsent} onClick={() => void run("Rafraîchir les résultats", refreshSnapshot)}>
                Rafraîchir
              </button>
            </div>
            <div className="jobfinder-metrics">
              <Metric value={snapshot?.openings ?? "-"} label="offres qualifiées" />
              <Metric value={snapshot?.companies ?? "-"} label="entreprises utiles" />
              <Metric value={snapshot?.drafts ?? "-"} label="dossiers prêts" />
              <Metric value={snapshot?.exceptions ?? "-"} label="exceptions à revoir" />
            </div>
          </section>

          <section className="jobfinder-panel">
            <div className="jobfinder-panel__header">
              <div>
                <span className="jobfinder-kicker">Preuves</span>
                <h2>Archives et reporting</h2>
              </div>
            </div>
            <div className="jobfinder-actions">
              <button type="button" disabled={disabled || !exportConsent} onClick={() => void run("Exporter le master tracker", () => apiClient.get<unknown>("/admin/reporting/master-tracker?format=json&limit=500&confirm_personal_data_export=true"))}>
                Voir le tracker
              </button>
              <button type="button" disabled={disabled || !exportConsent} onClick={() => void run("Créer un proof pack", () => apiClient.post<Record<string, unknown>, unknown>("/admin/reporting/proof-pack", { output_dir: "proof_pack/jobfinder-ui", only_actionable: true, limit: 500, include_json: true, include_csv: true, confirm_personal_data_export: true }))}>
                Générer le proof pack
              </button>
              <button type="button" disabled={disabled || !sheetsConsent || !exportConsent || !sheetId.trim()} onClick={() => void run("Synchroniser Sheets", () => apiClient.post<Record<string, unknown>, unknown>("/admin/sheets/master-tracker/sync", { spreadsheet_id: sheetId, worksheet_name: "master_tracker", confirm_sheets_write: true, confirm_sqlite_source_of_truth: true, confirm_personal_data_export: true, limit: 500 }))}>
                Synchroniser Sheets
              </button>
            </div>
          </section>
        </div>

        <aside className="jobfinder-console">
          <h2>{busy ?? "Journal"}</h2>
          <pre>{lastResult ? asJson(lastResult) : "Aucune action lancée."}</pre>
          <div className="jobfinder-log">
            {logs.map((entry) => (
              <div className={`jobfinder-log__item jobfinder-log__item--${entry.status}`} key={entry.id}>
                <strong>{entry.title}</strong>
                <span>{entry.detail}</span>
              </div>
            ))}
          </div>
        </aside>
      </section>
    </main>
  );
}
