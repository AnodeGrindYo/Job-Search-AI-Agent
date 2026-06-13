import { useState } from "react";
import { companiesApi } from "../../api/endpoints/companies";
import type { CompanyUpdatePayload } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { asNumber, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface CompanyEditFormProps {
  company: Record<string, unknown>;
  onSaved: () => void;
}

/** Editable CRM sheet for one company. */
export function CompanyEditForm({ company, onSaved }: CompanyEditFormProps) {
  const { notify } = useToast();
  const [form, setForm] = useState({
    name: asString(company.name, ""),
    domain: asString(company.domain, ""),
    sector: asString(company.sector, ""),
    company_type: asString(company.company_type, ""),
    headquarters_city: asString(company.headquarters_city, ""),
    careers_url: asString(company.careers_url, ""),
    ats_type: asString(company.ats_type, ""),
    spontaneous_application_possible: company.spontaneous_application_possible === true,
    spontaneous_application_url: asString(company.spontaneous_application_url, ""),
    spontaneous_application_email: asString(company.spontaneous_application_email, ""),
    best_positioning_angle: asString(company.best_positioning_angle, ""),
    fit_score: asNumber(company.fit_score)?.toString() ?? "",
    priority_score: asNumber(company.priority_score)?.toString() ?? "",
    notes: asString(company.notes, ""),
  });

  const save = useAction(
    () => {
      const payload: CompanyUpdatePayload = {
        name: form.name || null,
        domain: form.domain || null,
        sector: form.sector || null,
        company_type: form.company_type || null,
        headquarters_city: form.headquarters_city || null,
        careers_url: form.careers_url || null,
        ats_type: form.ats_type || null,
        spontaneous_application_possible: form.spontaneous_application_possible,
        spontaneous_application_url: form.spontaneous_application_url || null,
        spontaneous_application_email: form.spontaneous_application_email || null,
        best_positioning_angle: form.best_positioning_angle || null,
        fit_score: form.fit_score ? Number(form.fit_score) : null,
        priority_score: form.priority_score ? Number(form.priority_score) : null,
        notes: form.notes || null,
      };
      return companiesApi.update(asNumber(company.id)!, payload);
    },
    {
      onSuccess: () => {
        notify("Entreprise mise à jour ✓", "success");
        onSaved();
      },
    },
  );

  const set = (key: keyof typeof form, value: string | boolean) =>
    setForm((current) => ({ ...current, [key]: value }));

  return (
    <Card
      title="Informations entreprise"
      actions={
        <Button busy={save.pending} onClick={() => void save.run()}>
          Enregistrer
        </Button>
      }
    >
      <div className="form-grid">
        <TextField
          label="Nom"
          value={form.name}
          onChange={(event) => set("name", event.target.value)}
        />
        <TextField
          label="Domaine (site web)"
          value={form.domain}
          onChange={(event) => set("domain", event.target.value)}
        />
        <TextField
          label="Secteur"
          value={form.sector}
          onChange={(event) => set("sector", event.target.value)}
        />
        <TextField
          label="Type (ESN, éditeur…)"
          value={form.company_type}
          onChange={(event) => set("company_type", event.target.value)}
        />
        <TextField
          label="Ville (siège)"
          value={form.headquarters_city}
          onChange={(event) => set("headquarters_city", event.target.value)}
        />
        <TextField
          label="Page carrières"
          type="url"
          value={form.careers_url}
          onChange={(event) => set("careers_url", event.target.value)}
        />
        <TextField
          label="ATS utilisé"
          value={form.ats_type}
          onChange={(event) => set("ats_type", event.target.value)}
          hint="Ex. : greenhouse, lever, workday…"
        />
        <TextField
          label="Score d'adéquation (0–10)"
          type="number"
          value={form.fit_score}
          onChange={(event) => set("fit_score", event.target.value)}
        />
        <TextField
          label="Score de priorité (0–10)"
          type="number"
          value={form.priority_score}
          onChange={(event) => set("priority_score", event.target.value)}
        />
        <div className="field--full stack-sm">
          <CheckboxField
            label="Candidature spontanée possible"
            checked={form.spontaneous_application_possible}
            onChange={(checked) => set("spontaneous_application_possible", checked)}
          />
        </div>
        <TextField
          label="URL de candidature spontanée"
          type="url"
          value={form.spontaneous_application_url}
          onChange={(event) => set("spontaneous_application_url", event.target.value)}
        />
        <TextField
          label="Email de candidature spontanée"
          type="email"
          value={form.spontaneous_application_email}
          onChange={(event) => set("spontaneous_application_email", event.target.value)}
        />
        <TextAreaField
          full
          label="Meilleur angle de positionnement"
          rows={2}
          value={form.best_positioning_angle}
          onChange={(event) => set("best_positioning_angle", event.target.value)}
        />
        <TextAreaField
          full
          label="Notes"
          rows={3}
          value={form.notes}
          onChange={(event) => set("notes", event.target.value)}
        />
      </div>
      {save.error && (
        <p className="small text-danger" style={{ marginTop: 12 }} role="alert">
          {save.error.message}
        </p>
      )}
    </Card>
  );
}
