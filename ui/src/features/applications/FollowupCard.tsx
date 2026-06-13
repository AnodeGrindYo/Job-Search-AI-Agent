import { useState } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { SelectField, TextAreaField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asString, formatDate } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface FollowupCardProps {
  application: Record<string, unknown>;
  applicationId: number;
  onCreated: () => void;
}

/** Follow-up creation: schedules the next relance, message optional. */
export function FollowupCard({
  application,
  applicationId,
  onCreated,
}: FollowupCardProps) {
  const { notify } = useToast();
  const [channel, setChannel] = useState("email");
  const [message, setMessage] = useState("");

  const create = useAction(
    () =>
      applicationsApi.followup(applicationId, {
        channel,
        message_body: message || null,
      }),
    {
      onSuccess: () => {
        notify(
          message
            ? "Relance créée ✓"
            : "Relance créée — le message sera généré automatiquement.",
          "success",
        );
        setMessage("");
        onCreated();
      },
    },
  );

  return (
    <Card title="Relancer">
      <div className="stack">
        <p className="small muted">
          {asString(application.followup_count, "0")} relance(s) déjà
          effectuée(s).
          {asString(application.next_followup_at, "") &&
            ` Prochaine prévue le ${formatDate(application.next_followup_at)}.`}
        </p>
        <SelectField
          label="Canal de relance"
          value={channel}
          onChange={(event) => setChannel(event.target.value)}
        >
          <option value="email">Email</option>
          <option value="linkedin">LinkedIn</option>
          <option value="phone">Téléphone</option>
        </SelectField>
        <TextAreaField
          label="Message (optionnel)"
          rows={4}
          placeholder="Laissez vide pour laisser FastJob générer la relance."
          value={message}
          onChange={(event) => setMessage(event.target.value)}
        />
        {create.error && <p className="small text-danger">{create.error.message}</p>}
        <div>
          <Button busy={create.pending} onClick={() => void create.run()}>
            ⏰ Créer la relance
          </Button>
        </div>
      </div>
    </Card>
  );
}
