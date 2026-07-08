import { interviewApi } from "../../api/endpoints/interview";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { StructuredKeyValueList } from "../../components/ui/KeyValueList";
import { useQuery } from "../../hooks/useQuery";
import { unwrap } from "../../lib/format";

/** Pre-interview company brief built from local data. */
export function CompanyBriefCard({ sessionId }: { sessionId: number }) {
  const query = useQuery(() => interviewApi.companyBrief(sessionId), [sessionId], {
    cacheKey: `interviews.company-brief.${sessionId}`,
  });

  return (
    <Card title="Brief entreprise">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={(payload) => Object.keys(unwrap(payload)).length === 0}
        emptyTitle="Pas de brief disponible"
        emptyHint="L'analyse entreprise enrichit ce brief."
      >
        {(payload) => <StructuredKeyValueList data={unwrap(payload)} />}
      </AsyncView>
    </Card>
  );
}
