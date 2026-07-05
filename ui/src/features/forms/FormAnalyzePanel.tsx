import { useState } from "react";
import { formsApi } from "../../api/endpoints/forms";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { DataTable } from "../../components/ui/DataTable";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Agent-facing ATS analysis: URL first, supplied HTML only as advanced fallback. */
export function FormAnalyzePanel() {
  const { notify } = useToast();
  const [html, setHtml] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [platform, setPlatform] = useState("unknown");
  const [persist, setPersist] = useState(true);
  const [confirmNetworkAccess, setConfirmNetworkAccess] = useState(false);

  const analyzeUrl = useAction(
    () =>
      formsApi.analyzeUrl({
        source_url: sourceUrl,
        platform,
        persist,
        confirm_network_access: confirmNetworkAccess,
      }),
    { onSuccess: () => notify("Formulaire analyse depuis l'URL", "success") },
  );

  const analyzeHtml = useAction(
    () =>
      formsApi.analyze({
        html,
        source_url: sourceUrl,
        platform,
        persist,
      }),
    { onSuccess: () => notify("Formulaire analyse depuis le HTML fourni", "success") },
  );

  const result = analyzeUrl.result
    ? unwrap(analyzeUrl.result)
    : analyzeHtml.result
      ? unwrap(analyzeHtml.result)
      : null;
  const fields = result ? asArray<Record<string, unknown>>(result.fields) : [];

  return (
    <div className="grid-2">
      <Card title="Analyser une page de candidature">
        <div className="stack">
          <p className="small muted">
            Collez l'URL de la page de candidature. FastJob tente d'analyser le
            formulaire et prepare le remplissage. Aucune candidature n'est
            soumise.
          </p>
          <TextField
            label="URL de la page"
            type="url"
            value={sourceUrl}
            onChange={(event) => setSourceUrl(event.target.value)}
            placeholder="https://jobs.exemple.com/postuler"
          />
          <TextField
            label="Plateforme si connue"
            value={platform}
            onChange={(event) => setPlatform(event.target.value)}
            hint="Ex. : greenhouse, lever, workday, unknown"
          />
          <CheckboxField
            label="Memoriser ce formulaire pour les prochaines candidatures"
            checked={persist}
            onChange={setPersist}
          />
          <CheckboxField
            label="Autoriser FastJob a charger cette page maintenant"
            checked={confirmNetworkAccess}
            onChange={setConfirmNetworkAccess}
          />
          {analyzeUrl.error && (
            <p className="small text-danger">{analyzeUrl.error.message}</p>
          )}
          <div>
            <Button
              busy={analyzeUrl.pending}
              disabled={!sourceUrl.trim() || !confirmNetworkAccess}
              onClick={() => void analyzeUrl.run()}
            >
              Analyser depuis l'URL
            </Button>
          </div>

          <details className="disclosure">
            <summary>Secours avance: fournir le HTML</summary>
            <div className="stack" style={{ marginTop: 12 }}>
              <p className="small muted">
                A utiliser seulement si la page bloque l'acces automatique. Cette
                option reste locale et ne soumet rien.
              </p>
              <TextAreaField
                label="Code HTML de la page"
                rows={8}
                value={html}
                onChange={(event) => setHtml(event.target.value)}
              />
              {analyzeHtml.error && (
                <p className="small text-danger">{analyzeHtml.error.message}</p>
              )}
              <Button
                variant="outline"
                busy={analyzeHtml.pending}
                disabled={!html.trim() || !sourceUrl.trim()}
                onClick={() => void analyzeHtml.run()}
              >
                Analyser le HTML fourni
              </Button>
            </div>
          </details>
        </div>
      </Card>

      <Card title="Champs detectes">
        {!result ? (
          <p className="muted small">
            Le resultat s'affichera ici: champs, types, libelles et donnees que
            FastJob peut preparer.
          </p>
        ) : fields.length === 0 ? (
          <p className="muted small">Aucun champ detecte sur cette page.</p>
        ) : (
          <DataTable
            rows={fields}
            rowKey={(row) => asString(row.name ?? row.id, String(Math.random()))}
            columns={[
              {
                key: "label",
                header: "Libelle",
                render: (row) => asString(row.label ?? row.name),
              },
              {
                key: "type",
                header: "Type",
                render: (row) => asString(row.field_type ?? row.type),
              },
              {
                key: "required",
                header: "Requis",
                render: (row) => (row.required ? "Oui" : "Non"),
              },
            ]}
          />
        )}
      </Card>
    </div>
  );
}
