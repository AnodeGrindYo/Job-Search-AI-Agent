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
  );
  const runDetailQuery = useQuery(
    () =>
      selectedRunId
        ? workflowApi.run(selectedRunId)
        : Promise.resolve({} as Record<string, unknown>),
    [selectedRunId],
  );

  const runs = pickList<Record<string, unknown>>(runsQuery.data, "runs");
  const total = asNumber(asRecord(runsQuery.data).total);
  const runDetail = unwrap(runDetailQuery.data ?? {});
  const steps = asArray<Record<string, unknown>>(runDetail.steps);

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
              <option value="succeeded">Réussis</option>
              <option value="failed">Échoués</option>
            </select>
            <span className={`live-pill${wsStatus === "open" ? " live-pill--running" : ""}`}>
              <span className="live-pill__dot" />
              {wsStatus === "open" ? "Temps réel connecté" : "Temps réel déconnecté"}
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
          emptyHint="Démarrez le moteur pour créer votre première session."
        >
          {() => (
            <>
              <DataTable
                rows={runs}
                rowKey={(row) => asString(row.id, "?")}
                onRowClick={(row) => setSelectedRunId(asNumber(row.id))}
                columns={[
                  { key: "id", header: "N°", render: (row) => asString(row.id) },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "started",
                    header: "Démarrée",
                    render: (row) => formatDateTime(row.started_at),
                  },
                  {
                    key: "finished",
                    header: "Terminée",
                    render: (row) => formatDateTime(row.finished_at),
                  },
                  {
                    key: "dry",
                    header: "Simulation",
                    render: (row) => (row.dry_run ? "Oui" : "Non"),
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

      <Card title="Activité en direct">
        <ActivityFeed />
      </Card>

      {selectedRunId !== null && (
        <Modal
          title={`Session n°${selectedRunId}`}
          onClose={() => setSelectedRunId(null)}
          wide
        >
          {runDetailQuery.loading ? (
            <p className="muted small">Chargement…</p>
          ) : (
            <div className="stack-sm">
              <div className="row-wrap">
                <StatusBadge status={runDetail.status} />
                <span className="small muted">
                  {formatDateTime(runDetail.started_at)} →{" "}
                  {formatDateTime(runDetail.finished_at)}
                </span>
                {runDetail.dry_run === true && <StatusBadge status="dry_run" />}
              </div>
              {asString(runDetail.error_message, "") && (
                <p className="small text-danger prewrap">
                  {asString(runDetail.error_message)}
                </p>
              )}
              <DataTable
                rows={steps}
                rowKey={(row) => asString(row.step_name, String(Math.random()))}
                columns={[
                  {
                    key: "step",
                    header: "Étape",
                    render: (row) => asString(row.step_name),
                  },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "duration",
                    header: "Durée (s)",
                    render: (row) => asString(row.duration_seconds, "—"),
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
