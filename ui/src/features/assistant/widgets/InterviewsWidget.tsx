import { interviewApi } from "../../../api/endpoints/interview";
import { AsyncView } from "../../../components/ui/AsyncView";
import { DataTable } from "../../../components/ui/DataTable";
import { useQuery } from "../../../hooks/useQuery";
import { asString, formatDateTime, pickList } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

/** Upcoming interviews, surfaced in the conversation. */
export function InterviewsWidget() {
  const query = useQuery(() => interviewApi.upcoming({ limit: 5 }), [], {
    cacheKey: "assistant.interviews.upcoming.5",
  });
  const sessions = pickList<Record<string, unknown>>(query.data, "sessions");

  return (
    <WidgetShell title="Entretiens a venir" icon="interviews" to="/interviews">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => sessions.length === 0}
        emptyTitle="Aucun entretien planifie"
        emptyHint="Planifiez-en un des qu'un recruteur vous propose un creneau."
      >
        {() => (
          <DataTable
            rows={sessions}
            rowKey={(row) => asString(row.id, "?")}
            columns={[
              { key: "when", header: "Date", render: (row) => formatDateTime(row.scheduled_at) },
              {
                key: "company",
                header: "Entreprise",
                render: (row) => asString(row.company_name, "-"),
              },
              { key: "type", header: "Type", render: (row) => asString(row.interview_type) },
            ]}
          />
        )}
      </AsyncView>
    </WidgetShell>
  );
}
