import { useEffect, useState } from "react";
import { profileApi } from "../../api/endpoints/profile";
import type { ProfilePayload } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { SelectField, TextField } from "../../components/ui/Field";
import { TagInput } from "../../components/ui/TagInput";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface FormState {
  first_name: string;
  last_name: string;
  remote_level: string;
  min_salary: string;
  max_salary: string;
  salary_currency: string;
  onsite_zones: string[];
  skills_required: string[];
  skills_nice_to_have: string[];
  blacklisted_companies: string[];
  blacklisted_sectors: string[];
  blacklisted_keywords: string[];
  portfolio_url: string;
  linkedin_url: string;
}

interface PreferencesFormProps {
  onSaved?: () => void;
}

function toFormState(profile: Record<string, unknown>): FormState {
  return {
    first_name: asString(profile.first_name, ""),
    last_name: asString(profile.last_name, ""),
    remote_level: asString(profile.remote_level, ""),
    min_salary: asNumber(profile.min_salary)?.toString() ?? "",
    max_salary: asNumber(profile.max_salary)?.toString() ?? "",
    salary_currency: asString(profile.salary_currency, "EUR"),
    onsite_zones: asArray<string>(profile.onsite_zones),
    skills_required: asArray<string>(profile.skills_required),
    skills_nice_to_have: asArray<string>(profile.skills_nice_to_have),
    blacklisted_companies: asArray<string>(profile.blacklisted_companies),
    blacklisted_sectors: asArray<string>(profile.blacklisted_sectors),
    blacklisted_keywords: asArray<string>(profile.blacklisted_keywords),
    portfolio_url: asString(profile.portfolio_url, ""),
    linkedin_url: asString(profile.linkedin_url, ""),
  };
}

function toPayload(form: FormState): ProfilePayload {
  return {
    first_name: form.first_name || null,
    last_name: form.last_name || null,
    remote_level: form.remote_level || null,
    min_salary: form.min_salary ? Number(form.min_salary) : null,
    max_salary: form.max_salary ? Number(form.max_salary) : null,
    salary_currency: form.salary_currency || null,
    onsite_zones: form.onsite_zones,
    skills_required: form.skills_required,
    skills_nice_to_have: form.skills_nice_to_have,
    blacklisted_companies: form.blacklisted_companies,
    blacklisted_sectors: form.blacklisted_sectors,
    blacklisted_keywords: form.blacklisted_keywords,
    portfolio_url: form.portfolio_url || null,
    linkedin_url: form.linkedin_url || null,
  };
}

export function PreferencesForm({ onSaved }: PreferencesFormProps) {
  const { notify } = useToast();
  const query = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const [form, setForm] = useState<FormState>(() => toFormState({}));
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    if (query.data && !dirty) {
      setForm(toFormState(query.data));
    }
  }, [dirty, query.data]);

  const save = useAction((payload: ProfilePayload) => profileApi.update(payload), {
    onSuccess: () => {
      invalidateQueryCache("profile.");
      invalidateQueryCache("assistant.");
      invalidateQueryCache("openings.");
      void query.refetch();
      notify("Preferences enregistrees ", "success");
      onSaved?.();
    },
  });

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) =>
    setForm((current) => {
      setDirty(true);
      return { ...current, [key]: value };
    });

  return (
    <Card
      title="Ciblage de votre recherche"
      actions={
        <Button busy={save.pending} onClick={() => void save.run(toPayload(form))}>
          Enregistrer
        </Button>
      }
    >
      <div className="stack">
        {query.error && (
          <p className="small text-danger" role="alert">
            {query.error.message}
          </p>
        )}
        <div className="form-grid">
              <TextField
                label="Prenom"
                value={form.first_name}
                onChange={(event) => set("first_name", event.target.value)}
              />
              <TextField
                label="Nom"
                value={form.last_name}
                onChange={(event) => set("last_name", event.target.value)}
              />
              <SelectField
                label="Teletravail"
                value={form.remote_level}
                onChange={(event) => set("remote_level", event.target.value)}
              >
                <option value="">Indifferent</option>
                <option value="onsite">Sur site uniquement</option>
                <option value="hybrid">Hybride</option>
                <option value="full_remote">Full remote</option>
              </SelectField>
              <TagInput
                label="Zones acceptees sur site"
                values={form.onsite_zones}
                onChange={(values) => set("onsite_zones", values)}
                placeholder="Ex. : Toulouse"
              />
              <TextField
                label="Salaire minimum (brut annuel)"
                type="number"
                value={form.min_salary}
                onChange={(event) => set("min_salary", event.target.value)}
              />
              <TextField
                label="Salaire souhaite (brut annuel)"
                type="number"
                value={form.max_salary}
                onChange={(event) => set("max_salary", event.target.value)}
              />
              <TextField
                label="Devise"
                value={form.salary_currency}
                onChange={(event) => set("salary_currency", event.target.value)}
              />
              <TextField
                label="Portfolio / site personnel"
                type="url"
                value={form.portfolio_url}
                onChange={(event) => set("portfolio_url", event.target.value)}
              />
              <TextField
                label="LinkedIn"
                type="url"
                value={form.linkedin_url}
                onChange={(event) => set("linkedin_url", event.target.value)}
              />
              <TagInput
                full
                label="Competences cles (obligatoires dans les offres)"
                values={form.skills_required}
                onChange={(values) => set("skills_required", values)}
              />
              <TagInput
                full
                label="Competences appreciees"
                values={form.skills_nice_to_have}
                onChange={(values) => set("skills_nice_to_have", values)}
              />
              <TagInput
                label="Entreprises a eviter"
                values={form.blacklisted_companies}
                onChange={(values) => set("blacklisted_companies", values)}
              />
              <TagInput
                label="Secteurs a eviter"
                values={form.blacklisted_sectors}
                onChange={(values) => set("blacklisted_sectors", values)}
              />
              <TagInput
                full
                label="Mots-cles disqualifiants"
                hint="Une offre contenant l'un de ces mots sera ecartee automatiquement."
                values={form.blacklisted_keywords}
                onChange={(values) => set("blacklisted_keywords", values)}
              />
        </div>
        {save.error && (
          <p className="small text-danger" role="alert">
            {save.error.message}
          </p>
        )}
      </div>
    </Card>
  );
}
