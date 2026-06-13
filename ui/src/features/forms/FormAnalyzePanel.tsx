import { useState } from "react";
import { formsApi } from "../../api/endpoints/forms";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { DataTable } from "../../components/ui/DataTable";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Paste an application page's HTML to map its fields (local analysis only). */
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
    { onSuccess: () => notify("Formulaire analysé ✓", "success") },
  );

  const result = analyze.result ? unwrap(analyze.result) : null;
  const fields = result ? asArray<Record<string, unknown>>(result.fields) : [];

  return (
    <div className="grid-2">
      <Card title="Analyser une page de candidature">
        <div className="stack">
          <p className="small muted">
            Copiez le HTML de la page (clic droit → afficher le code source) :
            l'analyse est 100 % locale, aucune navigation n'est effectuée.
          </p>
          <TextField
            label="URL de la page"
            type="url"
            value={sourceUrl}
            onChange={(event) => setSourceUrl(event.target.value)}
            placeholder="https://jobs.exemple.com/postuler"
          />
          <TextField
            label="Plateforme (si connue)"
            value={platform}
            onChange={(event) => setPlatform(event.target.value)}
            hint="Ex. : greenhouse, lever, workday, unknown"
          />
          <TextAreaField
            label="Code HTML de la page"
            rows={8}
            value={html}
            onChange={(event) => setHtml(event.target.value)}
          />
          <CheckboxField
            label="Mémoriser ce formulaire pour les prochaines candidatures"
            checked={persist}
            onChange={setPersist}
          />
          {analyze.error && (
            <p className="small text-danger">{analyze.error.message}</p>
          )}
          <div>
            <Button
              busy={analyze.pending}
              disabled={!html.trim() || !sourceUrl.trim()}
              onClick={() => void analyze.run()}
            >
              🔍 Analyser le formulaire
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
