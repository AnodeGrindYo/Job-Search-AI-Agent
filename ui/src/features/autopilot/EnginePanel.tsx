import { useState } from "react";
import { workflowApi } from "../../api/endpoints/workflow";
import { WORKFLOW_STEPS, type WorkflowControlPayload, type WorkflowStepName } from "../../api/types";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, SelectField, TextField } from "../../components/ui/Field";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { asString, formatDateTime, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

const STEP_LABELS: Record<WorkflowStepName, string> = {
  seed_discovery: "Amorcer les sources",
  source_expansion: "Étendre les sources",
  candidate_promotion: "Promouvoir les sources candidates",
  crawl_openings: "Collecter les offres",
  qualification: "Trier les offres",
  cv_generation: "Générer les CV",
  company_evidence_harvest: "Collecter les preuves entreprise",
  company_intelligence: "Analyser les entreprises",
  candidate_generation: "Préparer les candidatures",
  auto_apply: "Candidater automatiquement",
  followup_dispatch: "Envoyer les relances",
  response_detection: "Détecter les réponses",
  master_tracker_refresh: "Rafraîchir le suivi global",
  sheets_sync: "Synchroniser Google Sheets",
};

interface BudgetFormState {
  once: boolean;
  dryRun: boolean;
  maxCycles: string;
  sleepSeconds: string;
  maxSourcesCrawl: string;
  maxCvGenerations: string;
  maxLetters: string;
  pageLimit: string;
}

function toPayload(form: BudgetFormState): WorkflowControlPayload {
  return {
    once: form.once,
    dry_run: form.dryRun,
    max_cycles: form.maxCycles ? Number(form.maxCycles) : null,
    sleep_seconds: form.sleepSeconds ? Number(form.sleepSeconds) : 300,
    max_sources_crawl: form.maxSourcesCrawl ? Number(form.maxSourcesCrawl) : null,
    max_cv_generations: form.maxCvGenerations ? Number(form.maxCvGenerations) : null,
    max_motivation_letters: form.maxLetters ? Number(form.maxLetters) : null,
    page_limit: form.pageLimit ? Number(form.pageLimit) : null,
  };
}

/** Engine controls: status, start/stop/pause/resume with budgets, single steps. */
export function EnginePanel() {
  const { notify } = useToast();
  const statusQuery = useQuery(() => workflowApi.status(), []);

  useRealtimeEffect(
    (event) => event.channel === "workflow",
    () => statusQuery.refresh(),
  );

  const [form, setForm] = useState<BudgetFormState>({
    once: true,
    dryRun: true,
    maxCycles: "",
    sleepSeconds: "300",
    maxSourcesCrawl: "10",
    maxCvGenerations: "10",
    maxLetters: "10",
    pageLimit: "5",
  });
  const [stepName, setStepName] = useState<WorkflowStepName>("crawl_openings");

  const notifyAnd = (message: string) => () => {
    notify(message, "success");
    statusQuery.refresh();
  };

  const start = useAction(() => workflowApi.start(toPayload(form)), {
    onSuccess: notifyAnd("Moteur démarré ✓"),
  });
  const stop = useAction(() => workflowApi.stop(), {
    onSuccess: notifyAnd("Arrêt demandé — le cycle en cours se termine proprement."),
  });
  const pause = useAction(() => workflowApi.pause(), {
    onSuccess: notifyAnd("Pause demandée ✓"),
  });
  const resume = useAction(() => workflowApi.resume(toPayload(form)), {
    onSuccess: notifyAnd("Reprise demandée ✓"),
  });
  const runStep = useAction(
    () => workflowApi.step({ ...toPayload(form), step_name: stepName }),
    { onSuccess: notifyAnd(`Étape « ${STEP_LABELS[stepName]} » exécutée ✓`) },
  );

  const set = <K extends keyof BudgetFormState>(key: K, value: BudgetFormState[K]) =>
    setForm((current) => ({ ...current, [key]: value }));

  const actionError =
    start.error ?? stop.error ?? pause.error ?? resume.error ?? runStep.error;

  return (
    <div className="stack">
      <Card title="État du moteur">
        <AsyncView
          loading={statusQuery.loading}
          error={statusQuery.error}
          data={statusQuery.data}
          onRetry={statusQuery.refetch}
        >
          {(payload) => {
            const status = unwrap(payload);
            return (
              <div className="stack-sm">
                <div className="row-wrap">
                  <StatusBadge
                    status={
                      status.stop_requested
                        ? "stopping"
                        : status.running
                          ? "running"
                          : "idle"
                    }
                  />
                  {asString(status.current_step, "") && (
                    <span className="small muted">
                      Étape en cours : {asString(status.current_step)}
                    </span>
                  )}
                </div>
                <KeyValueList
                  items={[
                    { label: "PID", value: asString(status.pid) },
                    { label: "Démarré le", value: formatDateTime(status.started_at) },
                    { label: "Cycle", value: asString(status.current_cycle) },
                    {
                      label: "Arrêt demandé",
                      value: status.stop_requested ? "Oui" : "Non",
                    },
                  ]}
                />
              </div>
            );
          }}
        </AsyncView>
      </Card>

      <Card title="Budgets & limites">
        <div className="stack">
          <p className="small muted">
            Chaque session respecte ces plafonds : le moteur ne dépassera jamais
            ce que vous autorisez.
          </p>
          <div className="form-grid">
            <TextField
              label="Cycles maximum"
              type="number"
              value={form.maxCycles}
              placeholder="Illimité"
              onChange={(event) => set("maxCycles", event.target.value)}
            />
            <TextField
              label="Pause entre cycles (secondes)"
              type="number"
              value={form.sleepSeconds}
              onChange={(event) => set("sleepSeconds", event.target.value)}
            />
            <TextField
              label="Sources crawlées max"
              type="number"
              value={form.maxSourcesCrawl}
              onChange={(event) => set("maxSourcesCrawl", event.target.value)}
            />
            <TextField
              label="CV générés max"
              type="number"
              value={form.maxCvGenerations}
              onChange={(event) => set("maxCvGenerations", event.target.value)}
            />
            <TextField
              label="Lettres générées max"
              type="number"
              value={form.maxLetters}
              onChange={(event) => set("maxLetters", event.target.value)}
            />
            <TextField
              label="Pages par source max"
              type="number"
              value={form.pageLimit}
              onChange={(event) => set("pageLimit", event.target.value)}
            />
          </div>
          <div className="row-wrap">
            <CheckboxField
              label="Une seule session (recommandé)"
              checked={form.once}
              onChange={(checked) => set("once", checked)}
            />
            <CheckboxField
              label="Simulation (dry-run)"
              checked={form.dryRun}
              onChange={(checked) => set("dryRun", checked)}
            />
          </div>
          {actionError && (
            <p className="small text-danger" role="alert">
              {actionError.message}
            </p>
          )}
          <div className="row-wrap">
            <Button busy={start.pending} onClick={() => void start.run()}>
              ▶️ Démarrer
            </Button>
            <Button variant="outline" busy={pause.pending} onClick={() => void pause.run()}>
              ⏸️ Pause
            </Button>
            <Button variant="outline" busy={resume.pending} onClick={() => void resume.run()}>
              ⏯️ Reprendre
            </Button>
            <Button variant="danger" busy={stop.pending} onClick={() => void stop.run()}>
              ⏹️ Arrêter
            </Button>
          </div>
        </div>
      </Card>

      <Card title="Exécuter une seule étape (mode expert)">
        <div className="stack">
          <div className="form-grid">
            <SelectField
              label="Étape"
              value={stepName}
              onChange={(event) => setStepName(event.target.value as WorkflowStepName)}
            >
              {WORKFLOW_STEPS.map((step) => (
                <option key={step} value={step}>
                  {STEP_LABELS[step]}
                </option>
              ))}
            </SelectField>
          </div>
          <div>
            <Button
              variant="outline"
              busy={runStep.pending}
              onClick={() => void runStep.run()}
            >
              ⚙️ Exécuter cette étape
            </Button>
          </div>
          {runStep.result != null && (
            <details>
              <summary className="small">Résultat de l'étape</summary>
              <pre className="mono prewrap small" style={{ maxHeight: 240, overflow: "auto" }}>
                {JSON.stringify(runStep.result, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </Card>
    </div>
  );
}
