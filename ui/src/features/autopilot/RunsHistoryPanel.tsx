import { useState } from "react";
import { workflowApi } from "../../api/endpoints/workflow";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { Modal } from "../../components/ui/Modal";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import { useRealtime } from "../../state/RealtimeContext";
import {
  asArray,
  asNumber,
  asRecord,
  asString,
  formatDateTime,
  pickList,
  unwrap,
} from "../../lib/format";
import { ActivityFeed } from "./ActivityFeed";

const PAGE_SIZE = 15;
const HUMAN_STEP_NAMES: Record<string, string> = {
  seed_discovery: "Strategie",
  source_expansion: "Sources explorees",
  candidate_promotion: "Sources retenues",
  crawl_openings: "Offres collectees",
  qualification: "Tri",
  cv_generation: "CV prepares",
  company_evidence_harvest: "Preuves entreprise",
  company_intelligence: "Analyse entreprise",
  candidate_generation: "Messages prepares",
  auto_apply: "Envois controles",
  followup_dispatch: "Relances",
  response_detection: "Reponses",
  sheets_sync: "Projection externe",
};

function readMetric(value: unknown, keys: string[]): number {
  if (!value || typeof value !== "object") {
    return 0;
  }
  let total = 0;
  const record = value as Record<string, unknown>;
  for (const [key, item] of Object.entries(record)) {
    if (keys.includes(key)) {
      total += asNumber(item) ?? 0;
    } else if (item && typeof item === "object") {
      total += readMetric(item, keys);
    }
  }
  return total;
}

function runMetrics(run: Record<string, unknown>) {
  const summary = asRecord(run.summary);
  const steps = asRecord(summary.steps);
  return {
    found: readMetric(steps, ["openings_created", "created", "inserted", "imported", "total_openings"]),
    rejected: readMetric(steps, ["rejected", "letters_failed", "failed", "errors"]),
    deduped: readMetric(steps, ["duplicates", "deduplicated", "skipped_existing", "already_exists"]),
    prepared: readMetric(steps, ["letters_generated", "generated", "documents_created", "prepared"]),
  };
}

function metricLine(metrics: ReturnType<typeof runMetrics>) {
  return `${metrics.found} trouvees - ${metrics.deduped} doublons - ${metrics.rejected} rejetees/erreurs - ${metrics.prepared} preparees`;
}

function humanStepName(stepName: unknown): string {
  const key = asString(stepName, "");
  return HUMAN_STEP_NAMES[key] || key || "Etape";
}

function humanSourceIssue(rawError: unknown): string {
  const text = asString(rawError, "");
  if (!text) {
    return "La source n'a pas renvoye d'information exploitable.";
  }
  if (text.startsWith("fetch_failed:")) {
    return "FastJob n'a pas pu charger la page de cette source.";
  }
  if (text.toLowerCase().includes("timeout")) {
    return "La source a mis trop de temps a repondre.";
  }
  if (text.toLowerCase().includes("forbidden") || text.includes("403")) {
    return "La source a refuse l'acces automatique.";
  }
  if (text.toLowerCase().includes("not found") || text.includes("404")) {
    return "La page attendue n'existe plus ou a change d'adresse.";
  }
  return "FastJob a rencontre une erreur pendant l'analyse de cette source.";
}

function sourceIssues(runDetail: Record<string, unknown>) {
  const summary = asRecord(runDetail.summary);
  const steps = asRecord(summary.steps);
  const crawl = asRecord(steps.crawl_openings);
  const sources = asArray<Record<string, unknown>>(crawl.sources);
  return sources
    .filter((source) => asArray<unknown>(source.errors).length > 0 || asString(source.error, ""))
    .map((source) => ({
      sourceName: asString(source.source_name, "Source"),
      status: asString(source.status, "error"),
      messages: [
        ...asArray<unknown>(source.errors).map(humanSourceIssue),
        ...(asString(source.error, "") ? [humanSourceIssue(source.error)] : []),
      ],
    }));
}

/** Run history with per-run step detail + live event feed. */
export function RunsHistoryPanel() {
  const [offset, setOffset] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const { status: wsStatus } = useRealtime();

  const runsQuery = useQuery(
    () =>
      workflowApi.runs({
        status: statusFilter || undefined,
        limit: PAGE_SIZE,
        offset,
      }),
    [statusFilter, offset],
    { cacheKey: `workflow.runs.${statusFilter || "all"}.${offset}` },
  );
  const runDetailQuery = useQuery(
    () =>
      selectedRunId
        ? workflowApi.run(selectedRunId)
        : Promise.resolve({} as Record<string, unknown>),
    [selectedRunId],
    {
      enabled: selectedRunId !== null,
      cacheKey: `workflow.run.${selectedRunId ?? "none"}`,
    },
  );

  const runs = pickList<Record<string, unknown>>(runsQuery.data, "runs");
  const total = asNumber(asRecord(runsQuery.data).total);
  const runDetail = unwrap(runDetailQuery.data ?? {});
  const steps = asArray<Record<string, unknown>>(runDetail.steps);
  const issues = sourceIssues(runDetail);

  return (
    <div className="stack">
      <Card
        title="Historique des sessions"
        actions={
          <>
            <select
              className="select"
              style={{ width: "auto" }}
              value={statusFilter}
              aria-label="Filtrer par statut"
              onChange={(event) => {
                setOffset(0);
                setStatusFilter(event.target.value);
              }}
            >
              <option value="">Tous les statuts</option>
              <option value="running">En cours</option>
              <option value="succeeded">Reussies</option>
              <option value="failed">Echouees</option>
            </select>
            <span className={`live-pill${wsStatus === "open" ? " live-pill--running" : ""}`}>
              <span className="live-pill__dot" />
              {wsStatus === "open" ? "Temps reel connecte" : "Temps reel deconnecte"}
            </span>
          </>
        }
      >
        <AsyncView
          loading={runsQuery.loading}
          error={runsQuery.error}
          data={runsQuery.data}
          onRetry={runsQuery.refetch}
          isEmpty={() => runs.length === 0}
          emptyTitle="Aucune session pour l'instant"
          emptyHint="Demarrez le moteur pour creer votre premiere session."
        >
          {() => (
            <>
              <DataTable
                rows={runs}
                rowKey={(row) => asString(row.id, "?")}
                onRowClick={(row) => setSelectedRunId(asNumber(row.id))}
                columns={[
                  { key: "id", header: "No", render: (row) => asString(row.id) },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "started",
                    header: "Demarree",
                    render: (row) => formatDateTime(row.started_at),
                  },
                  {
                    key: "finished",
                    header: "Terminee",
                    render: (row) => formatDateTime(row.finished_at),
                  },
                  {
                    key: "mode",
                    header: "Mode",
                    render: (row) =>
                      row.dry_run ? "Preparation uniquement" : "Execution autorisee",
                  },
                  {
                    key: "metrics",
                    header: "Resultat agent",
                    render: (row) => (
                      <span className="small">{metricLine(runMetrics(row))}</span>
                    ),
                  },
                  {
                    key: "error",
                    header: "Erreur",
                    render: (row) => (
                      <span className="small text-danger">
                        {asString(row.error_message ?? row.error, "")}
                      </span>
                    ),
                  },
                ]}
              />
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={runs.length}
                total={total}
                onChange={setOffset}
              />
            </>
          )}
        </AsyncView>
      </Card>

      <Card title="Activite en direct">
        <ActivityFeed />
      </Card>

      {selectedRunId !== null && (
        <Modal title={`Session no ${selectedRunId}`} onClose={() => setSelectedRunId(null)} wide>
          {runDetailQuery.loading ? (
            <p className="muted small">Chargement...</p>
          ) : (
            <div className="stack-sm">
              <div className="row-wrap">
                <StatusBadge status={runDetail.status} />
                <span className="small muted">
                  {formatDateTime(runDetail.started_at)} - {formatDateTime(runDetail.finished_at)}
                </span>
                {runDetail.dry_run === true && (
                  <span className="badge badge--info">Preparation uniquement</span>
                )}
              </div>
              {asString(runDetail.error_message, "") && (
                <p className="small text-danger prewrap">
                  {asString(runDetail.error_message)}
                </p>
              )}
              {issues.length > 0 && (
                <div className="source-issues">
                  <strong>Sources a revoir par FastJob</strong>
                  {issues.map((issue) => (
                    <div key={`${issue.sourceName}-${issue.status}`} className="source-issue">
                      <div className="row-wrap">
                        <span>{issue.sourceName}</span>
                        <StatusBadge status={issue.status} />
                      </div>
                      <ul className="small muted">
                        {issue.messages.map((message, index) => (
                          <li key={`${issue.sourceName}-${index}`}>{message}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
              <DataTable
                rows={steps}
                rowKey={(row) => asString(row.step_name, String(Math.random()))}
                columns={[
                  {
                    key: "step",
                    header: "Etape",
                    render: (row) => humanStepName(row.step_name),
                  },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "summary",
                    header: "Resume",
                    render: (row) => {
                      const error = asString(row.error_message, "");
                      if (error) {
                        return <span className="small text-danger">{error}</span>;
                      }
                      return (
                        <span className="small">
                          {metricLine(runMetrics({ summary: { steps: { current: row.summary } } }))}
                        </span>
                      );
                    },
                  },
                  {
                    key: "duration",
                    header: "Duree (s)",
                    render: (row) => asString(row.duration_seconds, "-"),
                  },
                ]}
              />
            </div>
          )}
        </Modal>
      )}
    </div>
  );
}
