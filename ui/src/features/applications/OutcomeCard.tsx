import { useState } from "react";
import { learningApi } from "../../api/endpoints/learning";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { SelectField, TextAreaField, TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

export const OUTCOMES = [
  { id: "reply", label: "Réponse reçue" },
  { id: "interview", label: "Entretien obtenu" },
  { id: "offer", label: "Offre reçue" },
  { id: "refusal", label: "Refus" },
  { id: "silence", label: "Sans réponse" },
  { id: "withdrawn", label: "Candidature retirée" },
] as const;

interface OutcomeCardProps {
  applicationId: number;
}

/** Record the real-world outcome so FastJob learns what works. */
export function OutcomeCard({ applicationId }: OutcomeCardProps) {
  const { notify } = useToast();
  const [outcome, setOutcome] = useState("reply");
  const [score, setScore] = useState("");
  const [notes, setNotes] = useState("");

  const create = useAction(
    () =>
      learningApi.create({
        application_id: applicationId,
        outcome,
        score: score ? Number(score) : null,
        notes: notes || null,
        source: "manual",
      }),
    {
      onSuccess: () => {
        notify("Retour enregistré — merci, FastJob apprend de chaque résultat.", "success");
        setNotes("");
        setScore("");
      },
    },
  );

  return (
    <Card title="Enregistrer le résultat">
      <div className="stack">
        <p className="small muted">
          Chaque retour améliore le ciblage et les futurs documents.
        </p>
        <SelectField
          label="Résultat"
          value={outcome}
          onChange={(event) => setOutcome(event.target.value)}
        >
          {OUTCOMES.map((item) => (
            <option key={item.id} value={item.id}>
              {item.label}
            </option>
          ))}
        </SelectField>
        <TextField
          label="Score (optionnel, 0–10)"
          type="number"
          value={score}
          onChange={(event) => setScore(event.target.value)}
        />
        <TextAreaField
          label="Notes"
          rows={3}
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
        />
        {create.error && <p className="small text-danger">{create.error.message}</p>}
        <div>
          <Button busy={create.pending} onClick={() => void create.run()}>
            📈 Enregistrer le retour
          </Button>
        </div>
      </div>
    </Card>
  );
}
