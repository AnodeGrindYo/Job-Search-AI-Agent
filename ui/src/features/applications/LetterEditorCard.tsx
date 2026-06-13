import { useState } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField, TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface LetterEditorCardProps {
  application: Record<string, unknown>;
  applicationId: number;
  onSaved: () => void;
}

/** Cover letter editor for one application (PUT letter). */
export function LetterEditorCard({
  application,
  applicationId,
  onSaved,
}: LetterEditorCardProps) {
  const { notify } = useToast();
  const [body, setBody] = useState(asString(application.cover_letter_body, ""));
  const [version, setVersion] = useState(asString(application.message_version, ""));

  const save = useAction(
    () =>
      applicationsApi.saveLetter(applicationId, {
        cover_letter_body: body || null,
        message_version: version || null,
      }),
    {
      onSuccess: () => {
        notify("Lettre enregistrée ✓", "success");
        onSaved();
      },
    },
  );

  return (
    <Card
      title="Lettre de motivation"
      actions={
        <Button busy={save.pending} onClick={() => void save.run()}>
          Enregistrer la lettre
        </Button>
      }
    >
      <div className="stack">
        <TextField
          label="Version du message"
          value={version}
          placeholder="Ex. : v2-accroche-data"
          onChange={(event) => setVersion(event.target.value)}
          hint="Permet de mesurer quelles versions obtiennent le plus de réponses."
        />
        <TextAreaField
          label="Texte de la lettre"
          rows={12}
          placeholder="Votre lettre de motivation… (générée automatiquement ou rédigée ici)"
          value={body}
          onChange={(event) => setBody(event.target.value)}
        />
        {save.error && <p className="small text-danger">{save.error.message}</p>}
      </div>
    </Card>
  );
}
