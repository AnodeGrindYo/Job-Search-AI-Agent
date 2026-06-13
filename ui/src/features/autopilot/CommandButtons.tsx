import { useState } from "react";
import { gameApi, type GameCommand } from "../../api/endpoints/game";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

const COMMANDS: { id: GameCommand; label: string; description: string }[] = [
  { id: "scan", label: "📡 Scanner", description: "Chercher de nouvelles offres" },
  { id: "qualify", label: "🎯 Trier", description: "Qualifier les offres trouvées" },
  {
    id: "build-drafts",
    label: "🛠️ Préparer",
    description: "Construire les dossiers de candidature",
  },
  { id: "pause", label: "⏸️ Pause", description: "Suspendre le moteur" },
  { id: "resume", label: "▶️ Reprendre", description: "Relancer le moteur" },
];

interface CommandButtonsProps {
  onDone: () => void;
}

/** One-tap commands translated into workflow steps by the backend. */
export function CommandButtons({ onDone }: CommandButtonsProps) {
  const { notify } = useToast();
  const [dryRun, setDryRun] = useState(true);
  const [pendingCommand, setPendingCommand] = useState<GameCommand | null>(null);

  const run = useAction(
    (command: GameCommand) => gameApi.command(command, dryRun),
    {
      onSuccess: () => {
        notify(
          dryRun
            ? "Commande simulée (dry-run) ✓"
            : "Commande lancée — suivez l'avancement en direct.",
          "success",
        );
        setPendingCommand(null);
        onDone();
      },
      onError: () => setPendingCommand(null),
    },
  );

  return (
    <Card title="Commandes rapides">
      <div className="stack">
        <CheckboxField
          label="Mode simulation (dry-run) — recommandé pour tester"
          checked={dryRun}
          onChange={setDryRun}
        />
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
        {run.error && <p className="small text-danger">{run.error.message}</p>}
      </div>
    </Card>
  );
}
