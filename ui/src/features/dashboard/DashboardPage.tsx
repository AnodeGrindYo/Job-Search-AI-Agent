import { Link } from "react-router-dom";
import { dashboardApi } from "../../api/endpoints/dashboard";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { useQuery } from "../../hooks/useQuery";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { OnboardingBanner } from "./OnboardingBanner";
import { CountersGrid } from "./CountersGrid";
import { LastCycleCard } from "./LastCycleCard";
import { MachineStatusCard } from "./MachineStatusCard";
import { Card } from "../../components/ui/Card";
import { ActivityFeed } from "../autopilot/ActivityFeed";

/** Home: product overview counters, machine state and last automation cycle. */
export function DashboardPage() {
  const { me } = useAuth();
  const query = useQuery(() => dashboardApi.get(), []);

  useRealtimeEffect(
    (event) => event.channel === "workflow" || event.channel === "applications",
    () => query.refresh(),
  );

  return (
    <>
      <PageHeader
        title={`Bonjour${me?.display_name ? ` ${me.display_name}` : ""} 👋`}
        subtitle="Voici où en est votre recherche d'emploi automatisée."
        actions={
          <Link to="/autopilot" className="btn">
            🚀 Ouvrir l'auto-pilote
          </Link>
        }
      />
      <OnboardingBanner />
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {(payload) => {
          const data = unwrap(payload);
          return (
            <div className="stack">
              <CountersGrid counts={data.counts} deltas={data.deltas_since_last_cycle} />
              <div className="grid-2">
                <MachineStatusCard machine={data.machine_status} worker={data.worker_status} />
                <LastCycleCard lastCycle={data.last_cycle} />
              </div>
              <Card title="Activité de l'agent en direct">
                <ActivityFeed max={25} />
              </Card>
            </div>
          );
        }}
      </AsyncView>
    </>
  );
}
