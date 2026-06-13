import { useState } from "react";
import { adminExportsApi } from "../../api/endpoints/adminExports";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

/** Generate an audit proof pack (JSON/CSV files under the local exports dir). */
export function ProofPackPanel() {
  const { notify } = useToast();
  const [limit, setLimit] = useState("200");
  const [includeJson, setIncludeJson] = useState(true);
  const [includeCsv, setIncludeCsv] = useState(true);
  const [onlyActionable, setOnlyActionable] = useState(false);
  const [confirmPersonal, setConfirmPersonal] = useState(false);

  const generate = useAction(
    () =>
      adminExportsApi.proofPack({
        limit: limit ? Number(limit) : null,
        include_json: includeJson,
        include_csv: includeCsv,
        only_actionable: onlyActionable,
        confirm_personal_data_export: confirmPersonal,
      }),
    { onSuccess: () => notify("Dossier de preuves généré ✓", "success") },
  );

  return (
    <Card title="Générer un dossier de preuves">
      <div className="stack">
        <p className="small muted">
          Produit un pack de fichiers (JSON/CSV) dans le dossier d'exports
          local, pour audit ou support.
        </p>
        <div className="form-grid">
          <TextField
            label="Lignes maximum"
            type="number"
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          />
        </div>
        <div className="row-wrap">
          <CheckboxField label="Inclure JSON" checked={includeJson} onChange={setIncludeJson} />
          <CheckboxField label="Inclure CSV" checked={includeCsv} onChange={setIncludeCsv} />
          <CheckboxField
            label="Uniquement les lignes actionnables"
            checked={onlyActionable}
            onChange={setOnlyActionable}
          />
        </div>
        <RiskBanner kinds={["personal-data"]}>
          Le pack peut contenir des données personnelles. Confirmez pour
          l'autoriser.
        </RiskBanner>
        <CheckboxField
          label="Je confirme l'export de données personnelles"
          checked={confirmPersonal}
          onChange={setConfirmPersonal}
        />
        {generate.error && (
          <p className="small text-danger">{generate.error.message}</p>
        )}
        <div>
          <Button busy={generate.pending} onClick={() => void generate.run()}>
            🗂️ Générer le pack
          </Button>
        </div>
        {generate.result != null && (
          <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
            {JSON.stringify(generate.result, null, 2)}
          </pre>
        )}
      </div>
    </Card>
  );
}
