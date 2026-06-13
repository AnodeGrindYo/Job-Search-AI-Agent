import { useState } from "react";
import { interviewApi } from "../../api/endpoints/interview";
import { Button } from "../../components/ui/Button";
import { SelectField, TextAreaField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

interface ScheduleInterviewModalProps {
  onClose: () => void;
  onScheduled: () => void;
  /** Optional context pre-fill. */
  applicationId?: number;
}

/** Create an interview session linked to an application, opening or company. */
export function ScheduleInterviewModal({
  onClose,
  onScheduled,
  applicationId,
}: ScheduleInterviewModalProps) {
  const { notify } = useToast();
  const [contextType, setContextType] = useState(
    applicationId ? "application" : "application",
  );
  const [contextId, setContextId] = useState(
    applicationId ? String(applicationId) : "",
  );
  const [scheduledAt, setScheduledAt] = useState("");
  const [interviewType, setInterviewType] = useState("screening");
  const [notes, setNotes] = useState("");

  const schedule = useAction(
    () =>
      interviewApi.schedule({
        application_id: contextType === "application" ? Number(contextId) : null,
        opening_id: contextType === "opening" ? Number(contextId) : null,
        company_id: contextType === "company" ? Number(contextId) : null,
        scheduled_at: scheduledAt || null,
        interview_type: interviewType,
        notes: notes || null,
      }),
    {
      onSuccess: () => {
        notify("Entretien planifié ✓", "success");
        onScheduled();
      },
    },
  );

  return (
    <Modal
      title="Planifier un entretien"
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Annuler
          </Button>
          <Button
            busy={schedule.pending}
            disabled={!contextId}
            onClick={() => void schedule.run()}
          >
            Planifier
          </Button>
        </>
      }
    >
      <div className="stack">
        <div className="form-grid">
          <SelectField
            label="Rattacher à"
            value={contextType}
            onChange={(event) => setContextType(event.target.value)}
          >
            <option value="application">Une candidature</option>
            <option value="opening">Une offre</option>
            <option value="company">Une entreprise</option>
          </SelectField>
          <TextField
            label="Identifiant (n°)"
            type="number"
            value={contextId}
            onChange={(event) => setContextId(event.target.value)}
            hint="Le numéro figure sur la fiche concernée."
          />
          <TextField
            label="Date et heure"
            type="datetime-local"
            value={scheduledAt}
            onChange={(event) => setScheduledAt(event.target.value)}
          />
          <SelectField
            label="Type d'entretien"
            value={interviewType}
            onChange={(event) => setInterviewType(event.target.value)}
          >
            <option value="screening">Premier contact (screening)</option>
            <option value="technical">Technique</option>
            <option value="hr">RH</option>
            <option value="manager">Manager</option>
            <option value="final">Final</option>
          </SelectField>
          <TextAreaField
            full
            label="Notes"
            rows={3}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
          />
        </div>
        {schedule.error && (
          <p className="small text-danger" role="alert">
            {schedule.error.message}
          </p>
        )}
      </div>
    </Modal>
  );
}
