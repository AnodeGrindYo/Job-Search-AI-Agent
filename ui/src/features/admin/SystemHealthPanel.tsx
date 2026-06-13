import { adminConsoleApi } from "../../api/endpoints/adminConsole";
import { systemApi } from "../../api/endpoints/system";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { useQuery } from "../../hooks/useQuery";
import { unwrap } from "../../lib/format";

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

/** Health & capacity: admin health, beta funnel, inference topology. */
export function SystemHealthPanel() {
  const healthQuery = useQuery(() => adminConsoleApi.health(), []);
  const funnelQuery = useQuery(() => adminConsoleApi.funnel(), []);
  const topologyQuery = useQuery(() => systemApi.topology(), []);
  const briefQuery = useQuery(() => systemApi.topologyBrief(), []);

  return (
    <div className="grid-2">
      <Card title="Santé de la plateforme">
        <AsyncView
          loading={healthQuery.loading}
          error={healthQuery.error}
          data={healthQuery.data}
          onRetry={healthQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
      <Card title="Capacité d'automatisation (résumé)">
        <AsyncView
          loading={briefQuery.loading}
          error={briefQuery.error}
          data={briefQuery.data}
          onRetry={briefQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
      <Card title="Funnel beta">
        <AsyncView
          loading={funnelQuery.loading}
          error={funnelQuery.error}
          data={funnelQuery.data}
          onRetry={funnelQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
      <Card title="Topologie d'inférence complète">
        <AsyncView
          loading={topologyQuery.loading}
          error={topologyQuery.error}
          data={topologyQuery.data}
          onRetry={topologyQuery.refetch}
        >
          {(payload) => <AggregateView payload={payload} />}
        </AsyncView>
      </Card>
    </div>
  );
}
