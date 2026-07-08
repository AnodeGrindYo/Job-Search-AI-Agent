import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { interviewApi } from "../../api/endpoints/interview";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asString, formatDateTime, pickList } from "../../lib/format";
import { ScheduleInterviewModal } from "./ScheduleInterviewModal";
import { TechniquesPanel } from "./TechniquesPanel";

/** Interview agenda + preparation library. */
export function InterviewsPage() {
  const navigate = useNavigate();
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const query = useQuery(() => interviewApi.upcoming({ limit: 50 }), [], {
    cacheKey: "interviews.upcoming.50",
  });

  const sessions = pickList<Record<string, unknown>>(query.data, "sessions");

  return (
    <>
      <PageHeader
        title="Entretiens"
        subtitle="Préparez chaque entretien : brief entreprise, simulation, salaire."
        actions={
          <Button onClick={() => setScheduleOpen(true)}>＋ Planifier un entretien</Button>
        }
      />
      <div className="stack">
        <Card title="À venir">
          <AsyncView
            loading={query.loading}
            error={query.error}
            data={query.data}
            onRetry={query.refetch}
            isEmpty={() => sessions.length === 0}
            emptyTitle="Aucun entretien planifié"
            emptyHint="Dès qu'un recruteur vous propose un créneau, planifiez-le ici."
          >
            {() => (
              <DataTable
                rows={sessions}
                rowKey={(row) => asString(row.id, "?")}
                onRowClick={(row) => navigate(`/interviews/${row.id}`)}
                columns={[
                  {
                    key: "when",
                    header: "Date",
                    render: (row) => formatDateTime(row.scheduled_at),
                  },
                  {
                    key: "company",
                    header: "Entreprise",
                    render: (row) => (
                      <strong>{asString(row.company_name, "—")}</strong>
                    ),
                  },
                  {
                    key: "opening",
                    header: "Poste",
                    render: (row) => asString(row.opening_title, "—"),
                  },
                  {
                    key: "type",
                    header: "Type",
                    render: (row) => asString(row.interview_type),
                  },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                ]}
              />
            )}
          </AsyncView>
        </Card>

        <TechniquesPanel />
      </div>

      {scheduleOpen && (
        <ScheduleInterviewModal
          onClose={() => setScheduleOpen(false)}
          onScheduled={() => {
            setScheduleOpen(false);
            invalidateQueryCache("interviews.upcoming");
            invalidateQueryCache("assistant.interviews");
            query.refetch();
          }}
        />
      )}
    </>
  );
}
