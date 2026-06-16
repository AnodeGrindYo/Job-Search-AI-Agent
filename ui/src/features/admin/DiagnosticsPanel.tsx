import { adminConsoleApi } from "../../api/endpoints/adminConsole";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asString, formatDateTime, pickList } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Bug reports + redacted diagnostics + diagnostics export. */
export function DiagnosticsPanel() {
  const { notify } = useToast();
  const bugsQuery = useQuery(() => adminConsoleApi.bugReports({ limit: 50 }), []);
  const diagQuery = useQuery(() => adminConsoleApi.diagnostics({ limit: 200 }), []);
  const healthQuery = useQuery(() => adminConsoleApi.health(), []);

  const exportDiag = useAction(() => adminConsoleApi.exportDiagnostics(), {
    onSuccess: () => notify("Diagnostics exportes ", "success"),
  });

  const bugs = pickList<Record<string, unknown>>(bugsQuery.data, "bug_reports", "reports");
  const diagnostics = pickList<Record<string, unknown>>(diagQuery.data, "diagnostics", "events");
  const diagnosticsLogPath = asString(
    (healthQuery.data as Record<string, unknown> | undefined)?.diagnostics_log_path,
  );

  return (
    <div className="stack">
      <Card
        title="Bug reports"
        actions={
          <Button
            variant="outline"
            size="sm"
            busy={exportDiag.pending}
            onClick={() => void exportDiag.run()}
          >
            Exporter les diagnostics
          </Button>
        }
      >
        <AsyncView
          loading={bugsQuery.loading}
          error={bugsQuery.error}
          data={bugsQuery.data}
          onRetry={bugsQuery.refetch}
          isEmpty={() => bugs.length === 0}
          emptyTitle="Aucun bug report"
        >
          {() => (
            <DataTable
              rows={bugs}
              rowKey={(row) => asString(row.id, "?")}
              columns={[
                { key: "id", header: "N°", render: (row) => asString(row.id) },
                {
                  key: "status",
                  header: "Statut",
                  render: (row) => <StatusBadge status={row.status} />,
                },
                {
                  key: "summary",
                  header: "Resume",
                  render: (row) => asString(row.summary ?? row.title ?? row.message),
                },
                {
                  key: "date",
                  header: "Date",
                  render: (row) => formatDateTime(row.created_at),
                },
              ]}
            />
          )}
        </AsyncView>
        {exportDiag.result != null && (
          <details style={{ marginTop: 12 }}>
            <summary className="small">Resultat de l'export</summary>
            <pre className="mono prewrap small" style={{ maxHeight: 200, overflow: "auto" }}>
              {JSON.stringify(exportDiag.result, null, 2)}
            </pre>
          </details>
        )}
      </Card>

      <Card title="Journal serveur">
        <AsyncView
          loading={healthQuery.loading}
          error={healthQuery.error}
          data={healthQuery.data}
          onRetry={healthQuery.refetch}
        >
          {() => (
            <div className="stack-sm">
              <p className="small muted">
                Toutes les requetes API et erreurs sont journalisees avec un
                identifiant de correlation. Le miroir JSONL local permet de
                suivre un run complet hors navigateur.
              </p>
              <div className="row-wrap">
                <StatusBadge status={diagnosticsLogPath ? "ok" : "warning"} />
                <span className="mono small">
                  {diagnosticsLogPath || "Chemin du journal indisponible"}
                </span>
              </div>
            </div>
          )}
        </AsyncView>
      </Card>

      <Card title="Evenements de diagnostic">
        <AsyncView
          loading={diagQuery.loading}
          error={diagQuery.error}
          data={diagQuery.data}
          onRetry={diagQuery.refetch}
          isEmpty={() => diagnostics.length === 0}
          emptyTitle="Aucun evenement"
        >
          {() => (
            <DataTable
              rows={diagnostics}
              rowKey={(row) => asString(row.id ?? row.timestamp, String(Math.random()))}
              columns={[
                {
                  key: "level",
                  header: "Niveau",
                  render: (row) => <StatusBadge status={row.level} />,
                },
                {
                  key: "type",
                  header: "Type",
                  render: (row) => asString(row.event_type ?? row.type),
                },
                {
                  key: "route",
                  header: "Route",
                  render: (row) => <span className="mono small">{asString(row.route)}</span>,
                },
                {
                  key: "status",
                  header: "Statut",
                  render: (row) => asString(row.status),
                },
                {
                  key: "correlation",
                  header: "Correlation",
                  render: (row) => (
                    <span className="mono small">{asString(row.correlation_id)}</span>
                  ),
                },
                {
                  key: "detail",
                  header: "Detail",
                  render: (row) => (
                    <details>
                      <summary className="small">
                        {asString(row.error_summary ?? row.event_type ?? row.type)}
                      </summary>
                      <pre
                        className="mono prewrap small"
                        style={{ maxHeight: 180, overflow: "auto", marginTop: 8 }}
                      >
                        {JSON.stringify(row.detail ?? row, null, 2)}
                      </pre>
                    </details>
                  ),
                },
                {
                  key: "date",
                  header: "Date",
                  render: (row) => formatDateTime(row.created_at ?? row.timestamp),
                },
              ]}
            />
          )}
        </AsyncView>
      </Card>
    </div>
  );
}
