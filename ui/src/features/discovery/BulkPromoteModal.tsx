import { useState } from "react";
import { candidatesApi } from "../../api/endpoints/candidates";
import { Button } from "../../components/ui/Button";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

interface BulkPromoteModalProps {
  onClose: () => void;
  onDone: () => void;
}

/** Promote many candidates at once with confidence thresholds (dry-run first). */
export function BulkPromoteModal({ onClose, onDone }: BulkPromoteModalProps) {
  const { notify } = useToast();
  const [minConfidence, setMinConfidence] = useState("0.7");
  const [minLlmScore, setMinLlmScore] = useState("");
  const [limit, setLimit] = useState("20");
  const [dryRun, setDryRun] = useState(true);

  const bulk = useAction(
    () =>
      candidatesApi.bulkPromote({
        promotable_only: true,
        min_confidence: minConfidence ? Number(minConfidence) : null,
        min_llm_score: minLlmScore ? Number(minLlmScore) : null,
        limit: limit ? Number(limit) : null,
        dry_run: dryRun,
      }),
    {
      onSuccess: (result) => {
        notify(
          dryRun
            ? "Simulation : voir le détail des candidats éligibles ci-dessous."
            : "Promotion en lot effectuée ✓",
          "success",
        );
        if (!dryRun) {
          onDone();
        }
        return result;
      },
    },
  );

  return (
    <Modal
      title="Promotion en lot"
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Fermer
          </Button>
          <Button busy={bulk.pending} onClick={() => void bulk.run()}>
            {dryRun ? "Simuler" : "Promouvoir"}
          </Button>
        </>
      }
    >
      <div className="stack">
        <p className="small muted">
          Promeut d'un coup tous les candidats au-dessus des seuils choisis.
          Commencez par une simulation pour vérifier la sélection.
        </p>
        <div className="form-grid">
          <TextField
            label="Confiance minimale (0–1)"
            type="number"
            step="0.05"
            value={minConfidence}
            onChange={(event) => setMinConfidence(event.target.value)}
          />
          <TextField
            label="Score IA minimal (0–1)"
            type="number"
            step="0.05"
            value={minLlmScore}
            onChange={(event) => setMinLlmScore(event.target.value)}
          />
          <TextField
            label="Maximum promus"
            type="number"
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          />
        </div>
        <CheckboxField label="Simulation (dry-run)" checked={dryRun} onChange={setDryRun} />
        {bulk.error && <p className="small text-danger">{bulk.error.message}</p>}
        {bulk.result != null && (
          <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
            {JSON.stringify(bulk.result, null, 2)}
          </pre>
        )}
      </div>
    </Modal>
  );
}
