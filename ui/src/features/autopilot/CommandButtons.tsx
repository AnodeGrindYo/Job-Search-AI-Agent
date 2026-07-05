import { useState } from "react";
import { gameApi, type GameCommand } from "../../api/endpoints/game";
import { workflowApi } from "../../api/endpoints/workflow";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asNumber, asRecord } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

const COMMANDS: { id: GameCommand; label: string; description: string }[] = [
  { id: "scan", label: "Collecter", description: "Chercher de nouvelles offres" },
  { id: "qualify", label: "Trier", description: "Qualifier les offres trouvees" },
  {
    id: "build-drafts",
    label: "Preparer",
    description: "Construire les dossiers de candidature",
  },
  { id: "pause", label: "Pause", description: "Suspendre le moteur" },
  { id: "resume", label: "Reprendre", description: "Relancer le moteur" },
];

interface CommandButtonsProps {
  onDone: () => void;
}

interface MissionOutcome {
  changed: boolean;
  message: string;
}

function missionCounters(statePayload: unknown) {
  const state = asRecord(statePayload);
  const workflow = asRecord(state.workflow);
  const opportunities = asRecord(state.opportunities);
  const applications = asRecord(state.applications);
  return {
    runs: asNumber(workflow.total_runs) ?? 0,
    qualified: asNumber(opportunities.quest_board_count) ?? 0,
    openings: asNumber(opportunities.total_openings) ?? 0,
    drafts: asNumber(applications.forge_drafts) ?? 0,
    queued: asNumber(applications.forge_queued) ?? 0,
    sent: asNumber(applications.campaigns_sent) ?? 0,
    applications: asNumber(applications.total) ?? 0,
  };
}

function workflowStartPayload(dryRun: boolean) {
  return {
    once: true,
    max_cycles: 1,
    dry_run: dryRun,
    max_sources_expand: 20,
    max_candidate_promotions: 50,
    max_sources_crawl: 25,
    max_cv_generations: 25,
    max_motivation_letters: 25,
    max_auto_applications: 0,
    page_limit: 2,
    links_per_page_limit: 50,
    min_confidence: 0.0,
  };
}

function summarizeMission(beforePayload: unknown, afterPayload: unknown): MissionOutcome {
  const before = missionCounters(beforePayload);
  const after = missionCounters(afterPayload);
  const changed =
    after.runs > before.runs ||
    after.qualified > before.qualified ||
    after.openings > before.openings ||
    after.drafts > before.drafts ||
    after.queued > before.queued ||
    after.sent > before.sent ||
    after.applications > before.applications;

  if (changed) {
    return {
      changed,
      message:
        "Mission executee: FastJob a mis a jour les resultats. Consultez les offres, les candidatures preparees et le journal avant tout envoi.",
    };
  }

  return {
    changed,
    message:
      "Mission bloquee: FastJob n'a produit ni nouvelle offre ni candidature preparee. Consultez le journal et les sources actives avant de relancer.",
  };
}

/** Primary mission action; separate commands remain available for inspection. */
export function CommandButtons({ onDone }: CommandButtonsProps) {
  const { notify } = useToast();
  const [prepareOnly, setPrepareOnly] = useState(false);
  const [pendingCommand, setPendingCommand] = useState<GameCommand | null>(null);
  const [missionMessage, setMissionMessage] = useState<string | null>(null);
  const [missionBlocked, setMissionBlocked] = useState(false);

  const mission = useAction(
    async (): Promise<MissionOutcome> => {
      setMissionMessage(null);
      setMissionBlocked(false);
      const before = await gameApi.state();
      await workflowApi.start(workflowStartPayload(prepareOnly));
      const after = await gameApi.state();
      return summarizeMission(before, after);
    },
    {
      onSuccess: (result) => {
        setMissionMessage(result.message);
        setMissionBlocked(!result.changed);
        notify(result.message, result.changed ? "success" : "info");
        onDone();
      },
    },
  );

  const run = useAction(
    (command: GameCommand) => gameApi.command(command, prepareOnly),
    {
      onSuccess: () => {
        notify(
          prepareOnly
            ? "Action executee en preparation locale: aucune action externe."
            : "Action executee. Consultez les resultats et les blocages eventuels.",
          "success",
        );
        setPendingCommand(null);
        onDone();
      },
      onError: () => setPendingCommand(null),
    },
  );

  return (
    <Card title="Confier une mission a FastJob">
      <div className="stack">
        <CheckboxField
          label="Preparation locale: aucune action externe"
          checked={prepareOnly}
          onChange={setPrepareOnly}
        />
        <p className="small muted">
          L'action principale lance un run persistant: strategie, collecte,
          tri, preparation des CV/messages, puis blocage avant tout envoi reel.
          Si un consentement ou une configuration manque, FastJob affiche le
          blocage au lieu de pretendre que la mission a reussi.
        </p>
        <Button busy={mission.pending} onClick={() => void mission.run()}>
          Confier ma recherche a FastJob
        </Button>
        {missionMessage && (
          <p className={`small ${missionBlocked ? "text-danger" : "muted"}`}>
            {missionMessage}
          </p>
        )}
        <details>
          <summary className="small">Actions separees pour controle avance</summary>
          <div className="stack-sm" style={{ marginTop: 12 }}>
            <div className="grid-cards" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))" }}>
              {COMMANDS.map((command) => (
                <Button
                  key={command.id}
                  variant="outline"
                  busy={run.pending && pendingCommand === command.id}
                  title={command.description}
                  onClick={() => {
                    setPendingCommand(command.id);
                    void run.run(command.id);
                  }}
                >
                  {command.label}
                </Button>
              ))}
            </div>
          </div>
        </details>
        {(mission.error || run.error) && (
          <p className="small text-danger">{(mission.error ?? run.error)?.message}</p>
        )}
      </div>
    </Card>
  );
}
