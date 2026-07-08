import { useState } from "react";
import { workflowApi } from "../../api/endpoints/workflow";
import { Button } from "../../components/ui/Button";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { StructuredKeyValueList } from "../../components/ui/KeyValueList";
import { Modal } from "../../components/ui/Modal";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface LetterBatchModalProps {
  onClose: () => void;
}

/** Batch generation of motivation letters (FastJob LLM) + PDF conversion. */
export function LetterBatchModal({ onClose }: LetterBatchModalProps) {
  const { notify } = useToast();
  const [limit, setLimit] = useState("10");
  const [prepareOnly, setPrepareOnly] = useState(true);

  const generate = useAction(
    () =>
      workflowApi.generateLetters({
        dry_run: prepareOnly,
        limit: limit ? Number(limit) : null,
        confirm_llm_usage: !prepareOnly,
      }),
    {
      onSuccess: () =>
        notify(
          prepareOnly
            ? "Verification terminee: aucune lettre n'a ete creee."
            : "Generation des lettres lancee.",
          "success",
        ),
    },
  );

  const convert = useAction(() => workflowApi.convertLettersPdf(), {
    onSuccess: () => notify("Conversion des lettres en PDF effectuee.", "success"),
  });
  const generationResult = generate.result ? unwrap(generate.result) : null;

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
          <strong>Generer lettres & emails</strong>
          <p className="small muted">
            Produit une lettre de motivation et un email personnalises pour
            chaque candidature en attente, a partir de votre profil et de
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
              label="Preparation uniquement: aucune lettre creee"
              checked={prepareOnly}
              onChange={setPrepareOnly}
            />
          </div>
          {!prepareOnly && (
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
              {prepareOnly ? "Verifier les lettres a produire" : "Generer les lettres"}
            </Button>
          </div>
          {generationResult && <StructuredKeyValueList data={generationResult} />}
        </section>

        <section className="stack-sm">
          <strong>Convertir les lettres en PDF</strong>
          <p className="small muted">
            Transforme les lettres generees en PDF prets a joindre.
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
