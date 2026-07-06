import { useState } from "react";
import { workflowApi } from "../../api/endpoints/workflow";
import { Button } from "../../components/ui/Button";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

interface LetterBatchModalProps {
  onClose: () => void;
}

/** Batch generation of motivation letters (FastJob LLM) + PDF conversion. */
export function LetterBatchModal({ onClose }: LetterBatchModalProps) {
  const { notify } = useToast();
  const [limit, setLimit] = useState("10");
  const [dryRun, setDryRun] = useState(true);

  const generate = useAction(
    () =>
      workflowApi.generateLetters({
        dry_run: dryRun,
        limit: limit ? Number(limit) : null,
        confirm_llm_usage: !dryRun,
      }),
    {
      onSuccess: () =>
        notify(
          dryRun
            ? "Simulation effectuée : aucune lettre générée."
            : "Génération des lettres lancée ",
          "success",
        ),
    },
  );

  const convert = useAction(() => workflowApi.convertLettersPdf(), {
    onSuccess: () => notify("Conversion des lettres en PDF effectuée ", "success"),
  });

  return (
    <Modal
      title="Documents de candidature en lot"
      onClose={onClose}
      footer={
        <Button variant="outline" onClick={onClose}>
          Fermer
        </Button>
      }
    >
      <div className="stack">
        <section className="stack-sm">
          <strong>Générer lettres & emails</strong>
          <p className="small muted">
            Produit une lettre de motivation et un email personnalisés pour
            chaque candidature en attente, à partir de votre profil et de
            l'analyse entreprise.
          </p>
          <div className="form-grid">
            <TextField
              label="Nombre maximum"
              type="number"
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
            />
            <CheckboxField
              label="Simulation (dry-run)"
              checked={dryRun}
              onChange={setDryRun}
            />
          </div>
          {!dryRun && (
            <RiskBanner kinds={["llm"]}>
              La generation utilise le moteur IA configure par FastJob. Relisez chaque
              lettre avant envoi.
            </RiskBanner>
          )}
          {generate.error && (
            <p className="small text-danger">{generate.error.message}</p>
          )}
          <div>
            <Button busy={generate.pending} onClick={() => void generate.run()}>
              {dryRun ? "Simuler la génération" : "Générer les lettres"}
            </Button>
          </div>
          {generate.result != null && (
            <details>
              <summary className="small">Résultat</summary>
              <pre className="mono prewrap small" style={{ maxHeight: 200, overflow: "auto" }}>
                {JSON.stringify(generate.result, null, 2)}
              </pre>
            </details>
          )}
        </section>

        <section className="stack-sm">
          <strong>Convertir les lettres en PDF</strong>
          <p className="small muted">
            Transforme les lettres générées (Markdown) en PDF prêts à joindre.
          </p>
          {convert.error && (
            <p className="small text-danger">{convert.error.message}</p>
          )}
          <div>
            <Button
              variant="outline"
              busy={convert.pending}
              onClick={() => void convert.run()}
            >
              Convertir en PDF
            </Button>
          </div>
        </section>
      </div>
    </Modal>
  );
}
