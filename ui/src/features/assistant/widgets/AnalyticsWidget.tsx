import { analyticsApi } from "../../../api/endpoints/analytics";
import { AsyncView } from "../../../components/ui/AsyncView";
import { BarChart } from "../../../components/ui/BarChart";
import { useQuery } from "../../../hooks/useQuery";
import { asNumber, formatNumber, unwrap } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

/** Conversion funnel mini-chart, surfaced in the conversation. */
export function AnalyticsWidget() {
  const query = useQuery(() => analyticsApi.funnel(), []);

  return (
    <WidgetShell title="Performance" icon="analytics" to="/analytics">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {(payload) => {
          const funnel = unwrap(payload);
          return (
            <BarChart
              format={formatNumber}
              items={[
                { label: "Offres collectées", value: asNumber(funnel.openings_total) ?? 0 },
                { label: "Qualifiées", value: asNumber(funnel.qualified_openings) ?? 0 },
                { label: "Candidatures", value: asNumber(funnel.applications_total) ?? 0 },
                { label: "Réponses", value: asNumber(funnel.responses_total) ?? 0 },
                { label: "Entretiens", value: asNumber(funnel.interviews_total) ?? 0 },
              ]}
            />
          );
        }}
      </AsyncView>
    </WidgetShell>
  );
}
