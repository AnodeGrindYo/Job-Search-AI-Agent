import { useState } from "react";
import { adminExportsApi, type SheetProjection } from "../../api/endpoints/adminExports";
import { workflowApi } from "../../api/endpoints/workflow";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, SelectField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

const PROJECTIONS: { id: SheetProjection; label: string }[] = [
  { id: "applications", label: "Candidatures" },
  { id: "openings", label: "Offres" },
  { id: "companies", label: "Entreprises" },
  { id: "master-tracker", label: "Master tracker" },
];

/** Google Sheets projections: init, sync, full refresh, composite pushes. */
export function SheetsPanel() {
  const { notify } = useToast();
  const [spreadsheetId, setSpreadsheetId] = useState("");
  const [projection, setProjection] = useState<SheetProjection>("applications");
  const [consentWrite, setConsentWrite] = useState(false);
  const [consentTruth, setConsentTruth] = useState(false);
  const [consentPersonal, setConsentPersonal] = useState(false);
  const [compositeKind, setCompositeKind] = useState<"opening" | "company">("opening");
  const [compositeId, setCompositeId] = useState("");

  const consents = {
    confirm_sheets_write: consentWrite,
    confirm_sqlite_source_of_truth: consentTruth,
  };

  const init = useAction(
    () =>
      adminExportsApi.sheetsInit({
        spreadsheet_id: spreadsheetId || null,
        ...consents,
        confirm_personal_data_export: consentPersonal,
      }),
    { onSuccess: () => notify("Feuille initialisée ✓", "success") },
  );

  const sync = useAction(
    () =>
      adminExportsApi.sheetsSync(projection, {
        spreadsheet_id: spreadsheetId,
        ...consents,
        confirm_personal_data_export: consentPersonal,
      }),
    { onSuccess: () => notify("Projection synchronisée ✓", "success") },
  );

  const refresh = useAction(
    () =>
      workflowApi.refreshToSheets({
        spreadsheet_id: spreadsheetId,
        ...consents,
      }),
    { onSuccess: () => notify("Offres + candidatures poussées vers Sheets ✓", "success") },
  );

  const composite = useAction(
    () =>
      compositeKind === "opening"
        ? workflowApi.openingToSheet({
            opening_id: Number(compositeId),
            spreadsheet_id: spreadsheetId,
            ...consents,
          })
        : workflowApi.companyToSheet({
            company_id: Number(compositeId),
            spreadsheet_id: spreadsheetId,
            ...consents,
          }),
    {
      onSuccess: () =>
        notify("Candidature créée et synchronisée vers Sheets ✓", "success"),
    },
  );

  const consentsOk = consentWrite && consentTruth;

  return (
    <div className="stack">
      <Card title="Connexion à votre feuille">
        <div className="stack">
          <TextField
            label="ID du Google Spreadsheet"
            value={spreadsheetId}
            onChange={(event) => setSpreadsheetId(event.target.value)}
            hint="La longue chaîne dans l'URL de votre feuille Google Sheets."
          />
          <RiskBanner kinds={["sheets", "personal-data"]}>
            Google Sheets n'est qu'une projection : la base locale reste la
            source de vérité. Chaque écriture exige votre confirmation.
          </RiskBanner>
          <CheckboxField
            label="J'autorise l'écriture vers Google Sheets"
            checked={consentWrite}
            onChange={setConsentWrite}
          />
          <CheckboxField
            label="Je comprends que la base locale (SQLite) reste la source de vérité"
            checked={consentTruth}
            onChange={setConsentTruth}
          />
          <CheckboxField
            label="J'autorise l'export de données personnelles vers la feuille"
            checked={consentPersonal}
            onChange={setConsentPersonal}
          />
        </div>
      </Card>

      <div className="grid-2">
        <Card title="Initialiser / synchroniser une projection">
          <div className="stack">
            <SelectField
              label="Projection"
              value={projection}
              onChange={(event) => setProjection(event.target.value as SheetProjection)}
            >
              {PROJECTIONS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </SelectField>
            {(init.error || sync.error) && (
              <p className="small text-danger">{(init.error ?? sync.error)?.message}</p>
            )}
            <div className="row-wrap">
              <Button
                variant="outline"
                busy={init.pending}
                disabled={!consentsOk}
                onClick={() => void init.run()}
              >
                Initialiser la feuille
              </Button>
              <Button
                busy={sync.pending}
                disabled={!consentsOk || !spreadsheetId}
                onClick={() => void sync.run()}
              >
                📤 Synchroniser
              </Button>
            </div>
          </div>
        </Card>

        <Card title="Rafraîchir offres + candidatures">
          <div className="stack">
            <p className="small muted">
              Pousse en une fois les onglets Offres et Candidatures.
            </p>
            {refresh.error && (
              <p className="small text-danger">{refresh.error.message}</p>
            )}
            <Button
              busy={refresh.pending}
              disabled={!consentsOk || !spreadsheetId}
              onClick={() => void refresh.run()}
            >
              🔄 Tout rafraîchir
            </Button>
          </div>
        </Card>
      </div>

      <Card title="Créer une candidature et la pousser vers Sheets">
        <div className="stack">
          <p className="small muted">
            Action composée : crée la candidature locale (offre ou entreprise)
            puis écrit la ligne correspondante dans votre feuille.
          </p>
          <div className="form-grid">
            <SelectField
              label="Depuis"
              value={compositeKind}
              onChange={(event) =>
                setCompositeKind(event.target.value as "opening" | "company")
              }
            >
              <option value="opening">Une offre (n°)</option>
              <option value="company">Une entreprise (n°)</option>
            </SelectField>
            <TextField
              label="Identifiant"
              type="number"
              value={compositeId}
              onChange={(event) => setCompositeId(event.target.value)}
            />
          </div>
          {composite.error && (
            <p className="small text-danger">{composite.error.message}</p>
          )}
          <div>
            <Button
              busy={composite.pending}
              disabled={!consentsOk || !spreadsheetId || !compositeId}
              onClick={() => void composite.run()}
            >
              ✉️➕📤 Créer et synchroniser
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
