import { useParams } from "react-router-dom";
import { interviewApi } from "../../api/endpoints/interview";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { useQuery } from "../../hooks/useQuery";
import { asString, formatDateTime, unwrap } from "../../lib/format";
import { CompanyBriefCard } from "./CompanyBriefCard";
import { SalaryPrepCard } from "./SalaryPrepCard";
import { SimulationCard } from "./SimulationCard";

/** Interview workspace: brief, salary preparation, training simulation. */
export function InterviewDetailPage() {
  const { interviewId } = useParams();
  const id = Number(interviewId);
  const validId = Number.isInteger(id) && id > 0;
  const query = useQuery(() => interviewApi.get(id), [id], {
    enabled: validId,
    cacheKey: `interviews.detail.${id}`,
  });

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {(payload) => {
        const session = unwrap(payload);
        return (
          <>
            <PageHeader
              title={`Entretien — ${asString(session.company_name, "à préparer")}`}
              subtitle={`${asString(session.interview_type, "")} · ${formatDateTime(
                session.scheduled_at,
              )}`}
              actions={<StatusBadge status={session.status} />}
            />
            <div className="stack">
              <div className="grid-2">
                <CompanyBriefCard sessionId={id} />
                <SalaryPrepCard sessionId={id} />
              </div>
              <SimulationCard sessionId={id} />
            </div>
          </>
        );
      }}
    </AsyncView>
  );
}
