import { gameApi } from "../../api/endpoints/game";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { ProgressBar } from "../../components/ui/ProgressBar";
import { StatCard } from "../../components/ui/StatCard";
import { useQuery } from "../../hooks/useQuery";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { asNumber, asRecord, formatNumber } from "../../lib/format";
import { CommandButtons } from "./CommandButtons";
import { ConsentCard } from "./ConsentCard";
import { SessionCard } from "./SessionCard";

/** Agent mission center: delegate work first, inspect controls second. */
export function CommandCenterPanel() {
  const query = useQuery(() => gameApi.state(), []);

  useRealtimeEffect(
    (event) => event.channel === "game" || event.channel === "workflow",
    () => query.refresh(),
  );

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {(payload) => {
        const state = asRecord(payload);
        const player = asRecord(state.player);
        const building = asRecord(state.building);
        const opportunities = asRecord(state.opportunities);
        const applications = asRecord(state.applications);
        const sources = asRecord(state.sources);
        const notifications = asRecord(state.notifications);
        const completeness = asNumber(player.completeness) ?? 0;
        const candidateOpportunities =
          asNumber(opportunities.quest_board_count) ?? 0;

        return (
          <div className="stack">
            <div className="grid-2">
              <Card
                title="Votre agent de candidatures"
                actions={<StatusBadge status={building.machine_state} />}
              >
                <div className="stack-sm">
                  <div className="row">
                    <span className="small muted">Profil candidat</span>
                    <span className="spacer" />
                    <span className="small">{Math.round(completeness * 100)} %</span>
                  </div>
                  <ProgressBar ratio={completeness} />
                  <p className="small muted">
                    {completeness >= 0.8
                      ? "FastJob peut preparer des candidatures massives et personnalisees."
                      : "Donnez un CV ou quelques criteres pour que l'agent prepare mieux les candidatures."}
                  </p>
                </div>
              </Card>
              <CommandButtons onDone={query.refresh} />
            </div>

            <div className="grid-cards">
              <StatCard
                label="Opportunites candidates"
                value={formatNumber(candidateOpportunities)}
                hint={`${formatNumber(asNumber(opportunities.total_openings) ?? 0)} offres au total`}
              />
              <StatCard
                label="Candidatures preparees"
                value={formatNumber(asNumber(applications.forge_drafts) ?? 0)}
              />
              <StatCard
                label="Envois reels effectues"
                value={formatNumber(asNumber(applications.campaigns_sent) ?? 0)}
              />
              <StatCard
                label="Couverture active"
                value={formatNumber(asNumber(sources.radar_sources_active) ?? 0)}
                hint={`${formatNumber(asNumber(sources.scanner_pending_candidates) ?? 0)} pistes a examiner`}
              />
              <StatCard
                label="Relances dues"
                value={formatNumber(asNumber(notifications.due_followups) ?? 0)}
              />
            </div>

            <div className="grid-2">
              <ConsentCard />
              <SessionCard />
            </div>
            {candidateOpportunities === 0 && (
              <Card title="Prochain essai proposé">
                <p className="small muted">
                  Aucune opportunité candidate n'est prête pour l'instant. Lancez
                  la mission en simulation : FastJob cherchera plus largement,
                  triera les résultats et préparera les prochaines candidatures
                  possibles sans envoyer quoi que ce soit.
                </p>
              </Card>
            )}
          </div>
        );
      }}
    </AsyncView>
  );
}
