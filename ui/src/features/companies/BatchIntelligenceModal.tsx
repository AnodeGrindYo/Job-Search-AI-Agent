import { useState } from "react";
import { companiesApi } from "../../api/endpoints/companies";
import { Button } from "../../components/ui/Button";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

interface BatchIntelligenceModalProps {
  onClose: () => void;
}

/**
 * Batch company analysis: harvest public evidence (network) and/or build
 * intelligence (optional FastJob LLM). Both default to safe dry/skip modes.
 */
export function BatchIntelligenceModal({ onClose }: BatchIntelligenceModalProps) {
  const { notify } = useToast();
  const [limit, setLimit] = useState("10");
  const [onlyMissing, setOnlyMissing] = useState(true);
  const [harvestReal, setHarvestReal] = useState(false);
  const [useLlm, setUseLlm] = useState(false);

  const harvest = useAction(
    () =>
      companiesApi.batchHarvestIntelligence({
        only_missing: onlyMissing,
        limit: limit ? Number(limit) : null,
        dry_run: !harvestReal,
        confirm: harvestReal,
      }),
    {
      onSuccess: () =>
        notify(
          harvestReal
            ? "Collecte de preuves lancée "
            : "Simulation de collecte effectuée (aucun accès réseau).",
          "success",
        ),
    },
  );

  const build = useAction(
    () =>
      companiesApi.batchBuildIntelligence({
        only_missing: onlyMissing,
        limit: limit ? Number(limit) : null,
        skip_llm: !useLlm,
        confirm: useLlm,
      }),
    {
      onSuccess: () =>
        notify(
          useLlm
            ? "Analyses entreprise générées avec le moteur IA FastJob "
            : "Analyses construites (sans IA) ",
          "success",
        ),
    },
  );

  return (
    <Modal
      title="Analyses entreprise en lot"
      onClose={onClose}
      footer={
        <Button variant="outline" onClick={onClose}>
          Fermer
        </Button>
      }
    >
      <div className="stack">
        <div className="form-grid">
          <TextField
            label="Nombre maximum d'entreprises"
            type="number"
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          />
          <CheckboxField
            label="Uniquement celles sans analyse"
            checked={onlyMissing}
            onChange={setOnlyMissing}
          />
        </div>

        <section className="stack-sm">
          <strong>1. Collecter des preuves publiques</strong>
          <p className="small muted">
            Visite les pages publiques des entreprises (site, carrières) pour
            réunir des éléments factuels.
          </p>
          <CheckboxField
            label="Collecte réelle (sinon simulation)"
            checked={harvestReal}
            onChange={setHarvestReal}
          />
          {harvestReal && (
            <RiskBanner kinds={["network"]}>
              Des requêtes HTTP seront émises vers les sites des entreprises.
            </RiskBanner>
          )}
          {harvest.error && (
            <p className="small text-danger">{harvest.error.message}</p>
          )}
          <Button
            variant="outline"
            busy={harvest.pending}
            onClick={() => void harvest.run()}
          >
            {harvestReal ? "Lancer la collecte réelle" : "Simuler la collecte"}
          </Button>
        </section>

        <section className="stack-sm">
          <strong>2. Construire les analyses</strong>
          <p className="small muted">
            Synthétise les preuves en angles de positionnement pour vos
            candidatures.
          </p>
          <CheckboxField
            label="Utiliser le moteur IA FastJob pour rédiger l'analyse"
            checked={useLlm}
            onChange={setUseLlm}
          />
          {useLlm && (
            <RiskBanner kinds={["llm"]} tone="info">
              Le moteur IA configure par FastJob sera sollicite pour chaque entreprise.
            </RiskBanner>
          )}
          {build.error && <p className="small text-danger">{build.error.message}</p>}
          <Button busy={build.pending} onClick={() => void build.run()}>
            Construire les analyses
          </Button>
        </section>
      </div>
    </Modal>
  );
}
