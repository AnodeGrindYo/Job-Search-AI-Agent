import { adminSourcesApi } from "../../api/endpoints/adminSources";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { useQuery } from "../../hooks/useQuery";
import { unwrap } from "../../lib/format";

/** Render any aggregate payload as readable key/value sections. */
function AggregateView({ payload }: { payload: unknown }) {
  const record = unwrap(payload);
  return (
    <dl className="kv">
      {Object.entries(record).map(([key, value]) => (
        <div key={key} style={{ display: "contents" }}>
          <dt>{key.split("_").join(" ")}</dt>
          <dd className="prewrap">
            {typeof value === "object" && value !== null
              ? JSON.stringify(value, null, 1)
              : String(value ?? "—")}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Catalog summary, coverage report and per-source readiness. */
export function CoveragePanel() {
  const summaryQuery = useQuery(() => adminSourcesApi.catalogSummary(), []);
  const coverageQuery = useQuery(() => adminSourcesApi.coverageReport(), []);
  const readinessQuery = useQuery(
    () => adminSourcesApi.readiness({ summary_only: true }),
    [],
  );

  return (
    <div className="grid-2">
      <Card title="Résumé du catalogue">
        <AsyncView
          loading={summaryQuery.loading}
          error={summaryQuery.error}
          data={summaryQuery.data}
          onRetry={summaryQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
      <Card title="Préparation des sources (readiness)">
        <AsyncView
          loading={readinessQuery.loading}
          error={readinessQuery.error}
          data={readinessQuery.data}
          onRetry={readinessQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
      <Card title="Rapport de couverture" className="card">
        <AsyncView
          loading={coverageQuery.loading}
          error={coverageQuery.error}
          data={coverageQuery.data}
          onRetry={coverageQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
    </div>
  );
}
