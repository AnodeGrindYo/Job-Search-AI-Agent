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
  const diagQuery = useQuery(() => adminConsoleApi.diagnostics({ limit: 50 }), []);

  const exportDiag = useAction(() => adminConsoleApi.exportDiagnostics(), {
    onSuccess: () => notify("Diagnostics exportés ✓", "success"),
  });

  const bugs = pickList<Record<string, unknown>>(bugsQuery.data, "bug_reports", "reports");
  const diagnostics = pickList<Record<string, unknown>>(diagQuery.data, "diagnostics", "events");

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
            ⬇️ Exporter les diagnostics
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
                  header: "Résumé",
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
            <summary className="small">Résultat de l'export</summary>
            <pre className="mono prewrap small" style={{ maxHeight: 200, overflow: "auto" }}>
              {JSON.stringify(exportDiag.result, null, 2)}
            </pre>
          </details>
        )}
      </Card>

      <Card title="Événements de diagnostic (expurgés)">
        <AsyncView
          loading={diagQuery.loading}
          error={diagQuery.error}
          data={diagQuery.data}
          onRetry={diagQuery.refetch}
          isEmpty={() => diagnostics.length === 0}
          emptyTitle="Aucun événement"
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
                  key: "message",
                  header: "Message",
                  render: (row) => (
                    <span className="small">{asString(row.message ?? row.detail)}</span>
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
