import { useState } from "react";
import { formsApi } from "../../api/endpoints/forms";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { DataTable } from "../../components/ui/DataTable";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Analyze an application form while keeping manual HTML as an advanced fallback. */
export function FormAnalyzePanel() {
  const { notify } = useToast();
  const [html, setHtml] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [platform, setPlatform] = useState("unknown");
  const [persist, setPersist] = useState(true);

  const analyze = useAction(
    () =>
      formsApi.analyze({
        html,
        source_url: sourceUrl,
        platform,
        persist,
      }),
    { onSuccess: () => notify("Formulaire analysé.", "success") },
  );

  const result = analyze.result ? unwrap(analyze.result) : null;
  const fields = result ? asArray<Record<string, unknown>>(result.fields) : [];

  return (
    <div className="grid-2">
      <Card title="Analyser une page de candidature">
        <div className="stack">
          <p className="small muted">
            Donnez d'abord l'URL de la page. Si FastJob ne peut pas encore la
            lire automatiquement, utilisez le repli manuel ci-dessous.
          </p>
          <TextField
            label="URL de la page"
            type="url"
            value={sourceUrl}
            onChange={(event) => setSourceUrl(event.target.value)}
            placeholder="https://jobs.exemple.com/postuler"
          />
          {!html.trim() && (
            <RiskBanner kinds={[]} tone="info">
              L'analyse automatique depuis URL sera branchée dans une prochaine
              tranche. Pour ce formulaire, ouvrez les détails avancés et collez
              le HTML si vous devez créer un modèle maintenant.
            </RiskBanner>
          )}
          <details className="disclosure">
            <summary>Repli manuel avancé</summary>
            <div className="stack" style={{ marginTop: 12 }}>
              <p className="small muted">
                Utilisez ce mode seulement si l'agent ne peut pas lire la page :
                ouvrez la page de candidature, affichez le code source, puis
                collez-le ici. Rien n'est soumis.
              </p>
              <TextField
                label="Plateforme si connue"
                value={platform}
                onChange={(event) => setPlatform(event.target.value)}
                hint="Ex. : greenhouse, lever, workday, unknown"
              />
              <TextAreaField
                label="HTML du formulaire"
                rows={8}
                value={html}
                onChange={(event) => setHtml(event.target.value)}
              />
              <CheckboxField
                label="Mémoriser ce formulaire pour les prochaines candidatures"
                checked={persist}
                onChange={setPersist}
              />
            </div>
          </details>
          {analyze.error && (
            <p className="small text-danger">{analyze.error.message}</p>
          )}
          <div>
            <Button
              busy={analyze.pending}
              disabled={!html.trim() || !sourceUrl.trim()}
              onClick={() => void analyze.run()}
            >
              Analyser le formulaire
            </Button>
          </div>
        </div>
      </Card>

      <Card title="Champs détectés">
        {!result ? (
          <p className="muted small">
            Le résultat de l'analyse s'affichera ici : champs, types, libellés.
          </p>
        ) : fields.length === 0 ? (
          <p className="muted small">Aucun champ détecté dans ce HTML.</p>
        ) : (
          <DataTable
            rows={fields}
            rowKey={(row) => asString(row.name ?? row.id, String(Math.random()))}
            columns={[
              {
                key: "label",
                header: "Libellé",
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
