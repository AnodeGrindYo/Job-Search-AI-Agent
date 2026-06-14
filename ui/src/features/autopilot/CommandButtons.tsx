import { useState } from "react";
import { gameApi, type GameCommand } from "../../api/endpoints/game";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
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

/** Primary mission action; separate commands remain available for inspection. */
export function CommandButtons({ onDone }: CommandButtonsProps) {
  const { notify } = useToast();
  const [dryRun, setDryRun] = useState(true);
  const [pendingCommand, setPendingCommand] = useState<GameCommand | null>(null);

  const mission = useAction(
    async () => {
      await gameApi.command("scan", dryRun);
      await gameApi.command("qualify", dryRun);
      await gameApi.command("build-drafts", dryRun);
    },
    {
      onSuccess: () => {
        notify(
          dryRun
            ? "Mission simulee: FastJob a lance collecte, tri et preparation sans envoi reel."
            : "Mission lancee: suivez la collecte, le tri et la preparation en direct.",
          "success",
        );
        onDone();
      },
    },
  );

  const run = useAction(
    (command: GameCommand) => gameApi.command(command, dryRun),
    {
      onSuccess: () => {
        notify(
          dryRun
            ? "Action simulee: aucun envoi reel."
            : "Action lancee. Suivez l'avancement en direct.",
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
          label="Simulation: rien ne sera envoye"
          checked={dryRun}
          onChange={setDryRun}
        />
        <p className="small muted">
          L'action principale lance la chaine utile: collecter largement, trier,
          puis preparer les candidatures. Les commandes separees restent
          disponibles pour inspecter ou reprendre la main.
        </p>
        <Button busy={mission.pending} onClick={() => void mission.run()}>
          Confier ma recherche a FastJob
        </Button>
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
