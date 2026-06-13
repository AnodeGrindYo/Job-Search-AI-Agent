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
  // Optional server-side filters. Each export ignores the keys it doesn't declare.
  const [status, setStatus] = useState("");
  const [minScore, setMinScore] = useState("");
  const [remoteType, setRemoteType] = useState("");
  const [onlyActionable, setOnlyActionable] = useState(false);
  const [onlyNeedsReview, setOnlyNeedsReview] = useState(false);
  const [includeNotes, setIncludeNotes] = useState(false);

  const download = useAction(
    async (definition: ExportDef) => {
      const blob = await definition.fetcher({
        format,
        limit: limit || undefined,
        status: status || undefined,
        min_score: minScore || undefined,
        min_fit_score: minScore || undefined,
        remote_type: remoteType || undefined,
        only_actionable: onlyActionable || undefined,
        only_needs_review: onlyNeedsReview || undefined,
        include_notes: includeNotes || undefined,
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
          <details>
            <summary className="small" style={{ cursor: "pointer", fontWeight: 600 }}>
              Filtres optionnels (appliqués selon l'export)
            </summary>
            <div className="form-grid" style={{ marginTop: 12 }}>
              <TextField
                label="Statut"
                placeholder="ex. : sent, qualified…"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
              />
              <TextField
                label="Score minimal"
                type="number"
                placeholder="ex. : 7"
                value={minScore}
                onChange={(event) => setMinScore(event.target.value)}
              />
              <SelectField
                label="Télétravail (offres)"
                value={remoteType}
                onChange={(event) => setRemoteType(event.target.value)}
              >
                <option value="">Tous</option>
                <option value="full">Full remote</option>
                <option value="hybrid">Hybride</option>
                <option value="onsite">Sur site</option>
              </SelectField>
            </div>
            <div className="row-wrap" style={{ marginTop: 8 }}>
              <CheckboxField
                label="Seulement actionnables (master-tracker)"
                checked={onlyActionable}
                onChange={setOnlyActionable}
              />
              <CheckboxField
                label="Seulement à revoir (master-tracker)"
                checked={onlyNeedsReview}
                onChange={setOnlyNeedsReview}
              />
              <CheckboxField
                label="Inclure les notes (shortlists)"
                checked={includeNotes}
                onChange={setIncludeNotes}
              />
            </div>
          </details>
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
