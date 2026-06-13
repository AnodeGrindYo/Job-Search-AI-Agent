import { useState } from "react";
import { cvApi } from "../../api/endpoints/cv";
import { Button } from "../../components/ui/Button";
import { SelectField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { asRecord, formatScore } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface GenerateCvModalProps {
  openingId: number;
  onClose: () => void;
}

/** Generates a CV variant targeted at one opening (deterministic, ATS-scored). */
export function GenerateCvModal({ openingId, onClose }: GenerateCvModalProps) {
  const { notify } = useToast();
  const [template, setTemplate] = useState("modern");
  const [language, setLanguage] = useState("fr");

  const generate = useAction(
    () => cvApi.generate({ opening_id: openingId, template, language }),
    {
      onSuccess: (result) => {
        const record = asRecord(asRecord(result).data ?? result);
        notify(
          `CV généré ✓ — score ATS : ${formatScore(record.ats_score ?? "calculé")}`,
          "success",
        );
        onClose();
      },
    },
  );

  return (
    <Modal
      title="Générer un CV adapté à cette offre"
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Annuler
          </Button>
          <Button busy={generate.pending} onClick={() => void generate.run()}>
            Générer le CV
          </Button>
        </>
      }
    >
      <div className="stack">
        <p className="small muted">
          FastJob réordonne vos compétences et expériences selon les mots-clés de
          l'offre, puis calcule un score ATS. Aucune information n'est inventée.
        </p>
        <div className="form-grid">
          <SelectField
            label="Template"
            value={template}
            onChange={(event) => setTemplate(event.target.value)}
          >
            <option value="modern">Moderne</option>
            <option value="classic">Classique</option>
            <option value="compact">Compact</option>
          </SelectField>
          <SelectField
            label="Langue"
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
          >
            <option value="fr">Français</option>
            <option value="en">Anglais</option>
          </SelectField>
        </div>
        {generate.error && (
          <p className="small text-danger" role="alert">
            {generate.error.message}
          </p>
        )}
      </div>
    </Modal>
  );
}
