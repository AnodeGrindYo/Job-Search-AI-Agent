import { useState } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { SelectField, TextAreaField, TextField } from "../../components/ui/Field";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { asString, formatDate, formatDateTime } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { APPLICATION_STATUSES } from "./applicationStatus";

interface ApplicationTrackingCardProps {
  application: Record<string, unknown>;
  applicationId: number;
  onSaved: () => void;
}

/** Tracking editor: status, channel, date, notes (PATCH). */
export function ApplicationTrackingCard({
  application,
  applicationId,
  onSaved,
}: ApplicationTrackingCardProps) {
  const { notify } = useToast();
  const [status, setStatus] = useState(asString(application.status, "draft"));
  const [channel, setChannel] = useState(
    asString(application.application_type ?? application.channel, ""),
  );
  const [date, setDate] = useState("");
  const [notes, setNotes] = useState(asString(application.notes, ""));

  const save = useAction(
    () =>
      applicationsApi.patch(applicationId, {
        status,
        channel: channel || null,
        application_date: date || null,
        notes: notes || null,
      }),
    {
      onSuccess: () => {
        notify("Suivi mis à jour ✓", "success");
        onSaved();
      },
    },
  );

  return (
    <Card
      title="Suivi"
      actions={
        <Button busy={save.pending} onClick={() => void save.run()}>
          Enregistrer
        </Button>
      }
    >
      <div className="stack">
        <div className="form-grid">
          <SelectField
            label="Statut"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            {APPLICATION_STATUSES.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </SelectField>
          <SelectField
            label="Canal"
            value={channel}
            onChange={(event) => setChannel(event.target.value)}
          >
            <option value="">Non précisé</option>
            <option value="email">Email</option>
            <option value="form">Formulaire en ligne</option>
            <option value="linkedin">LinkedIn</option>
            <option value="spontaneous">Spontanée</option>
            <option value="referral">Cooptation</option>
          </SelectField>
          <TextField
            label="Date de candidature"
            type="date"
            value={date}
            onChange={(event) => setDate(event.target.value)}
          />
          <TextAreaField
            full
            label="Notes"
            rows={3}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
          />
        </div>
        {save.error && <p className="small text-danger">{save.error.message}</p>}
        <KeyValueList
          items={[
            { label: "Envoyée le", value: formatDate(application.applied_at) },
            {
              label: "Dernière relance",
              value: formatDateTime(application.last_followup_at),
            },
            {
              label: "Prochaine relance",
              value: formatDate(application.next_followup_at),
            },
            {
              label: "Réponse détectée",
              value: formatDateTime(application.response_detected_at),
            },
            { label: "Version de CV", value: asString(application.cv_version) },
            {
              label: "Version de message",
              value: asString(application.message_version),
            },
          ]}
        />
      </div>
    </Card>
  );
}
