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
  const onboardingComplete = me?.onboarding_complete ?? false;
  const greetingName = me?.profile_display_name ?? null;
  const query = useQuery(() => dashboardApi.get(), [], { cacheKey: "dashboard.current" });

  useRealtimeEffect(
    (event) => event.channel === "workflow" || event.channel === "applications",
    () => query.refresh(),
  );

  // Until onboarding is complete, this workspace's counters may not reflect the
  // current user. Show a calm starter state instead of an operations cockpit,
  // so a new user is never confronted with data that is not theirs.
  if (!onboardingComplete) {
    return (
      <>
        <PageHeader
          title="Bienvenue sur FastJob"
          subtitle="Confiez votre recherche d'emploi a l'agent. Rien n'est envoye sans votre accord."
        />
        <OnboardingBanner />
        <Card title="Commencez ici">
          <div className="stack">
            <p className="muted">
              Donnez votre CV a FastJob : l'agent comprend votre profil, cherche
              largement et prepare vos candidatures. Vous gardez le controle a
              chaque etape.
            </p>
            <div className="row-wrap">
              <Link to="/cv" className="btn">
                Importer mon CV
              </Link>
              <Link to="/onboarding" className="btn btn--outline">
                Repondre a quelques questions
              </Link>
            </div>
          </div>
        </Card>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title={greetingName ? `Bonjour ${greetingName}` : "Votre recherche d'emploi"}
        subtitle="Voici ou en est votre recherche d'emploi automatisee."
        actions={
          <Link to="/autopilot" className="btn">
            Ouvrir l'auto-pilote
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
              <Card title="Activite de l'agent en direct">
                <ActivityFeed max={25} />
              </Card>
            </div>
          );
        }}
      </AsyncView>
    </>
  );
}
