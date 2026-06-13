import { useNavigate } from "react-router-dom";
import { applicationsApi } from "../../../api/endpoints/applications";
import { AsyncView } from "../../../components/ui/AsyncView";
import { StatusBadge } from "../../../components/ui/Badge";
import { DataTable } from "../../../components/ui/DataTable";
import { useQuery } from "../../../hooks/useQuery";
import { asString, formatDate, pickList } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

/** Recent applications, surfaced in the conversation. */
export function ApplicationsWidget() {
  const navigate = useNavigate();
  const query = useQuery(
    () => applicationsApi.list({ sort: "id", order: "desc", limit: 5 }),
    [],
  );
  const applications = pickList<Record<string, unknown>>(query.data, "applications");

  return (
    <WidgetShell title="Mes candidatures récentes" icon="applications" to="/applications">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => applications.length === 0}
        emptyTitle="Aucune candidature pour l'instant"
        emptyHint="Postulez depuis une offre ou laissez l'auto-pilote candidater."
      >
        {() => (
          <DataTable
            rows={applications}
            rowKey={(row) => asString(row.id, "?")}
            onRowClick={(row) => navigate(`/applications/${row.id}`)}
            columns={[
              {
                key: "target",
                header: "Cible",
                render: (row) =>
                  asString(row.opening_title, "") ||
                  `Spontanée — ${asString(row.company_name, "?")}`,
              },
              {
                key: "status",
                header: "Statut",
                render: (row) => <StatusBadge status={row.status} />,
              },
              {
                key: "date",
                header: "Envoyée",
                render: (row) => formatDate(row.applied_at),
              },
            ]}
          />
        )}
      </AsyncView>
    </WidgetShell>
  );
}
