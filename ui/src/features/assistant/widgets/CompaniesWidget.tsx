import { companiesApi } from "../../../api/endpoints/companies";
import { AsyncView } from "../../../components/ui/AsyncView";
import { Badge } from "../../../components/ui/Badge";
import { DataTable } from "../../../components/ui/DataTable";
import { useQuery } from "../../../hooks/useQuery";
import { asNumber, asString, pickList } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

/** Top priority companies, surfaced in the conversation. */
export function CompaniesWidget() {
  const query = useQuery(
    () => companiesApi.list({ sort: "priority_score", order: "desc", limit: 5 }),
    [],
  );
  const companies = pickList<Record<string, unknown>>(query.data, "companies");

  return (
    <WidgetShell title="Entreprises prioritaires" icon="companies" to="/companies">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => companies.length === 0}
        emptyTitle="Aucune entreprise suivie"
      >
        {() => (
          <DataTable
            rows={companies}
            rowKey={(row) => asString(row.id, "?")}
            columns={[
              {
                key: "name",
                header: "Entreprise",
                render: (row) => <strong>{asString(row.name)}</strong>,
              },
              {
                key: "offers",
                header: "Offres",
                render: (row) => asString(row.openings_count, "0"),
              },
              {
                key: "fit",
                header: "Adéquation",
                render: (row) => {
                  const fit = asNumber(row.fit_score);
                  return fit !== null ? <Badge tone="ok">{fit}/10</Badge> : "—";
                },
              },
            ]}
          />
        )}
      </AsyncView>
    </WidgetShell>
  );
}
