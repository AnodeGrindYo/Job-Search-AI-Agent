import { Link } from "react-router-dom";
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
  const query = useQuery(() => gameApi.state(), [], {
    cacheKey: "game.state",
  });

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
        const hasUsableProfile =
          Boolean(player.has_mission_profile) || Boolean(player.has_skills) || completeness >= 0.5;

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
                    {Boolean(player.has_mission_profile)
                      ? "Votre mission est assez claire pour lancer la prospection et preparer des candidatures."
                      : hasUsableProfile && completeness >= 0.8
                      ? "FastJob peut preparer des candidatures massives et personnalisees."
                      : "Importez un CV ou donnez vos criteres pour que l'agent parte d'un vrai profil."}
                  </p>
                </div>
              </Card>
              {hasUsableProfile ? (
                <CommandButtons onDone={query.refresh} />
              ) : (
                <Card title="Confier une mission a FastJob">
                  <div className="stack-sm">
                    <p className="muted">
                      FastJob a besoin de votre CV, de vos criteres ou de vos
                      limites avant de chercher et trier en volume. Sans cela,
                      les compteurs globaux restent caches pour ne pas simuler
                      une recherche personnalisee.
                    </p>
                    <div className="row-wrap">
                      <Link className="btn" to="/cv?tab=import">
                        Importer mon CV
                      </Link>
                      <Link className="btn btn--outline" to="/profile">
                        Completer mes preferences
                      </Link>
                    </div>
                  </div>
                </Card>
              )}
            </div>

            <div className="grid-cards">
              <StatCard
                label="Opportunites candidates"
                value={
                  hasUsableProfile
                    ? formatNumber(asNumber(opportunities.quest_board_count) ?? 0)
                    : "0"
                }
                hint={
                  hasUsableProfile
                    ? `${formatNumber(asNumber(opportunities.total_openings) ?? 0)} offres au total`
                    : "En attente du profil"
                }
              />
              <StatCard
                label="Candidatures preparees"
                value={
                  hasUsableProfile
                    ? formatNumber(asNumber(applications.forge_drafts) ?? 0)
                    : "0"
                }
              />
              <StatCard
                label="Envois reels effectues"
                value={
                  hasUsableProfile
                    ? formatNumber(asNumber(applications.campaigns_sent) ?? 0)
                    : "0"
                }
              />
              <StatCard
                label="Couverture active"
                value={
                  hasUsableProfile
                    ? formatNumber(asNumber(sources.radar_sources_active) ?? 0)
                    : "0"
                }
                hint={
                  hasUsableProfile
                    ? `${formatNumber(asNumber(sources.scanner_pending_candidates) ?? 0)} pistes a examiner`
                    : "En attente du profil"
                }
              />
              <StatCard
                label="Relances dues"
                value={
                  hasUsableProfile
                    ? formatNumber(asNumber(notifications.due_followups) ?? 0)
                    : "0"
                }
              />
            </div>

            <div className="grid-2">
              <ConsentCard />
              <SessionCard />
            </div>
          </div>
        );
      }}
    </AsyncView>
  );
}
