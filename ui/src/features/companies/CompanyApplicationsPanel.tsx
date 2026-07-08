import { useNavigate } from "react-router-dom";
import { companiesApi } from "../../api/endpoints/companies";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { DataTable } from "../../components/ui/DataTable";
import { useQuery } from "../../hooks/useQuery";
import { asString, formatDate, pickList } from "../../lib/format";

/** Applications linked to one company. */
export function CompanyApplicationsPanel({ companyId }: { companyId: number }) {
  const navigate = useNavigate();
  const query = useQuery(() => companiesApi.applications(companyId), [companyId], {
    cacheKey: `companies.applications.${companyId}`,
  });
  const applications = pickList<Record<string, unknown>>(query.data, "applications");

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
      isEmpty={() => applications.length === 0}
      emptyTitle="Aucune candidature pour cette entreprise"
      emptyHint="Créez une candidature spontanée depuis le bouton en haut de page."
    >
      {() => (
        <div className="card" style={{ padding: 8 }}>
          <DataTable
            rows={applications}
            rowKey={(row) => asString(row.id, "?")}
            onRowClick={(row) => navigate(`/applications/${row.id}`)}
            columns={[
              {
                key: "opening",
                header: "Offre",
                render: (row) => asString(row.opening_title ?? row.opening_id, "Spontanée"),
              },
              {
                key: "status",
                header: "Statut",
                render: (row) => <StatusBadge status={row.status} />,
              },
              {
                key: "channel",
                header: "Canal",
                render: (row) => asString(row.channel),
              },
              {
                key: "date",
                header: "Date",
                render: (row) => formatDate(row.application_date ?? row.created_at),
              },
            ]}
          />
        </div>
      )}
    </AsyncView>
  );
}
