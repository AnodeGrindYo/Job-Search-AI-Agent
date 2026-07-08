import { interviewApi } from "../../api/endpoints/interview";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { useQuery } from "../../hooks/useQuery";
import { asString, unwrap } from "../../lib/format";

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
        {(payload) => {
          const brief = unwrap(payload);
          return (
            <dl className="kv">
              {Object.entries(brief)
                .filter(([, value]) => value !== null && value !== "")
                .map(([key, value]) => (
                  <div key={key} style={{ display: "contents" }}>
                    <dt>{key.split("_").join(" ")}</dt>
                    <dd className="prewrap">
                      {typeof value === "object"
                        ? JSON.stringify(value, null, 1)
                        : asString(value)}
                    </dd>
                  </div>
                ))}
            </dl>
          );
        }}
      </AsyncView>
    </Card>
  );
}
