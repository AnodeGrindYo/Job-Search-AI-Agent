import { useState } from "react";
import { adminExportsApi } from "../../api/endpoints/adminExports";
import type { QueryParams } from "../../api/http";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, SelectField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { downloadBlob } from "../../lib/download";
import { useToast } from "../../state/ToastContext";

interface ExportDef {
  id: string;
  label: string;
  description: string;
  personalData: boolean;
  fetcher: (query: QueryParams) => Promise<Blob>;
}

const EXPORTS: ExportDef[] = [
  {
    id: "applications",
    label: "Candidatures (complet)",
    description: "Toutes les candidatures avec statuts et notes.",
    personalData: true,
    fetcher: (query) => adminExportsApi.exportApplications(query),
  },
  {
    id: "applications-shortlist",
    label: "Candidatures (shortlist)",
    description: "Sélection resserrée prête à partager.",
    personalData: true,
    fetcher: (query) => adminExportsApi.exportApplicationsShortlist(query),
  },
  {
    id: "companies-shortlist",
    label: "Entreprises (shortlist)",
    description: "Les entreprises prioritaires avec scores.",
    personalData: true,
    fetcher: (query) => adminExportsApi.exportCompaniesShortlist(query),
  },
  {
    id: "openings",
    label: "Offres",
    description: "Les offres collectées avec scores.",
    personalData: false,
    fetcher: (query) => adminExportsApi.exportOpenings(query),
  },
  {
    id: "master-tracker",
    label: "Master tracker",
    description: "Vue consolidée offres + entreprises + candidatures.",
    personalData: true,
    fetcher: (query) => adminExportsApi.masterTracker(query),
  },
];

/** File exports (JSON/CSV) with explicit personal-data consent. */
export function DownloadsPanel() {
  const { notify } = useToast();
  const [format, setFormat] = useState("csv");
  const [limit, setLimit] = useState("500");
  const [confirmPersonal, setConfirmPersonal] = useState(false);

  const download = useAction(
    async (definition: ExportDef) => {
      const blob = await definition.fetcher({
        format,
        limit: limit || undefined,
        confirm_personal_data_export: definition.personalData
          ? confirmPersonal
          : undefined,
      });
      downloadBlob(blob, `fastjob-${definition.id}.${format}`);
    },
    {
      onSuccess: () => notify("Export téléchargé ✓", "success"),
      onError: (error) => notify(`Export refusé : ${error.message}`, "error"),
    },
  );

  return (
    <div className="stack">
      <Card title="Options d'export">
        <div className="stack">
          <div className="form-grid">
            <SelectField
              label="Format"
              value={format}
              onChange={(event) => setFormat(event.target.value)}
            >
              <option value="csv">CSV (tableur)</option>
              <option value="json">JSON</option>
            </SelectField>
            <TextField
              label="Nombre maximum de lignes"
              type="number"
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
            />
          </div>
          <RiskBanner kinds={["personal-data"]}>
            Les exports marqués 🔒 contiennent des données personnelles (emails,
            notes, contacts). Cochez la confirmation pour les autoriser.
          </RiskBanner>
          <CheckboxField
            label="Je confirme l'export de données personnelles 🔒"
            checked={confirmPersonal}
            onChange={setConfirmPersonal}
          />
        </div>
      </Card>

      <div className="grid-cards">
        {EXPORTS.map((definition) => (
          <Card key={definition.id} title={definition.label}>
            <div className="stack-sm">
              <p className="small muted">
                {definition.personalData ? "🔒 " : ""}
                {definition.description}
              </p>
              <Button
                variant="outline"
                busy={download.pending}
                onClick={() => void download.run(definition)}
              >
                ⬇️ Télécharger
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
