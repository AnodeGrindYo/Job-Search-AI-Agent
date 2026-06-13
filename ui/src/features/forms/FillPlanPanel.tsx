import { useState } from "react";
import { formsApi } from "../../api/endpoints/forms";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField, TextField } from "../../components/ui/Field";
import { DataTable } from "../../components/ui/DataTable";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";

/** Build a fill plan: what FastJob would put in each form field. */
export function FillPlanPanel() {
  const [templateId, setTemplateId] = useState("");
  const [html, setHtml] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [cvDocumentId, setCvDocumentId] = useState("");

  const plan = useAction(() =>
    formsApi.fillPlan({
      template_id: templateId ? Number(templateId) : null,
      html: html || null,
      source_url: sourceUrl || null,
      cv_document_id: cvDocumentId ? Number(cvDocumentId) : null,
    }),
  );

  const result = plan.result ? unwrap(plan.result) : null;
  const entries = result
    ? asArray<Record<string, unknown>>(result.plan ?? result.fields ?? result.entries)
    : [];

  return (
    <div className="grid-2">
      <Card title="Préparer le remplissage">
        <div className="stack">
          <p className="small muted">
            Associe vos informations (profil, CV) aux champs d'un formulaire.
            Rien n'est soumis automatiquement : vous gardez la main.
          </p>
          <TextField
            label="N° de formulaire appris (optionnel)"
            type="number"
            value={templateId}
            onChange={(event) => setTemplateId(event.target.value)}
            hint="Visible dans l'onglet « Formulaires appris »."
          />
          <TextField
            label="Ou URL de la page"
            type="url"
            value={sourceUrl}
            onChange={(event) => setSourceUrl(event.target.value)}
          />
          <TextAreaField
            label="Ou HTML du formulaire"
            rows={6}
            value={html}
            onChange={(event) => setHtml(event.target.value)}
          />
          <TextField
            label="N° de CV généré à joindre (optionnel)"
            type="number"
            value={cvDocumentId}
            onChange={(event) => setCvDocumentId(event.target.value)}
          />
          {plan.error && <p className="small text-danger">{plan.error.message}</p>}
          <div>
            <Button
              busy={plan.pending}
              disabled={!templateId && !html.trim() && !sourceUrl.trim()}
              onClick={() => void plan.run()}
            >
              🗺️ Construire le plan
            </Button>
          </div>
        </div>
      </Card>

      <Card title="Plan de remplissage">
        {!result ? (
          <p className="muted small">
            Chaque champ du formulaire avec la valeur que FastJob propose d'y
            mettre.
          </p>
        ) : entries.length === 0 ? (
          <pre className="mono prewrap small" style={{ maxHeight: 320, overflow: "auto" }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        ) : (
          <DataTable
            rows={entries}
            rowKey={(row) => asString(row.field ?? row.name, String(Math.random()))}
            columns={[
              {
                key: "field",
                header: "Champ",
                render: (row) => asString(row.label ?? row.field ?? row.name),
              },
              {
                key: "value",
                header: "Valeur proposée",
                render: (row) => (
                  <span className="prewrap">{asString(row.value ?? row.proposed_value)}</span>
                ),
              },
              {
                key: "confidence",
                header: "Confiance",
                render: (row) => asString(row.confidence, "—"),
              },
            ]}
          />
        )}
      </Card>
    </div>
  );
}
