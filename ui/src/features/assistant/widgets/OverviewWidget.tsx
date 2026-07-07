import { dashboardApi } from "../../../api/endpoints/dashboard";
import { AsyncView } from "../../../components/ui/AsyncView";
import { StatCard } from "../../../components/ui/StatCard";
import { useQuery } from "../../../hooks/useQuery";
import { asNumber, asRecord, formatNumber, unwrap } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

/** Compact product overview (dashboard counters) inside the conversation. */
export function OverviewWidget() {
  const query = useQuery(() => dashboardApi.get(), [], { cacheKey: "dashboard.current" });

  return (
    <WidgetShell title="Vue d'ensemble" icon="dashboard" to="/dashboard">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {(payload) => {
          const counts = asRecord(unwrap(payload).counts);
          const items: { label: string; key: string }[] = [
            { label: "Offres", key: "openings" },
            { label: "Compatibles", key: "qualified" },
            { label: "Candidatures", key: "applied" },
            { label: "Reponses", key: "responses" },
            { label: "Entreprises", key: "companies" },
          ];
          return (
            <div className="grid-cards">
              {items.map((item) => (
                <StatCard
                  key={item.key}
                  label={item.label}
                  value={formatNumber(asNumber(counts[item.key]) ?? 0)}
                />
              ))}
            </div>
          );
        }}
      </AsyncView>
    </WidgetShell>
  );
}
