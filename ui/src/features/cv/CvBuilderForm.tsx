import { useEffect, useState } from "react";
import { cvApi } from "../../api/endpoints/cv";
import type { CVProfilePayload } from "../../api/types";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField, TextField } from "../../components/ui/Field";
import { TagInput } from "../../components/ui/TagInput";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asArray, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { GithubDetectionBanner } from "../profile/GithubDetectionBanner";
import { RecordListEditor } from "./RecordListEditor";

type RecordList = Record<string, unknown>[];

interface CvFormState {
  headline: string;
  summary: string;
  target_roles: string[];
  core_skills: string[];
  experiences: RecordList;
  education_entries: RecordList;
  languages: RecordList;
  certifications: RecordList;
  projects: RecordList;
}

function toFormState(profile: Record<string, unknown>): CvFormState {
  return {
    headline: asString(profile.headline, ""),
    summary: asString(profile.summary, ""),
    target_roles: asArray<string>(profile.target_roles),
    core_skills: asArray<string>(profile.core_skills),
    experiences: asArray<Record<string, unknown>>(profile.experiences),
    education_entries: asArray<Record<string, unknown>>(profile.education_entries),
    languages: asArray<Record<string, unknown>>(profile.languages),
    certifications: asArray<Record<string, unknown>>(profile.certifications),
    projects: asArray<Record<string, unknown>>(profile.projects),
  };
}

/** Reference CV editor: the clean base used to generate targeted variants. */
export function CvBuilderForm() {
  const { notify } = useToast();
  const query = useQuery(() => cvApi.getProfile(), [], { cacheKey: "cv.profile" });
  const [form, setForm] = useState<CvFormState | null>(null);

  useEffect(() => {
    if (query.data && !form) {
      setForm(toFormState(query.data));
    }
  }, [query.data, form]);

  const save = useAction(
    (payload: CVProfilePayload) => cvApi.saveProfile(payload),
    {
      onSuccess: () => {
        invalidateQueryCache("cv.");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        void query.refetch();
        notify("CV de reference enregistre", "success");
      },
    },
  );

  const set = <K extends keyof CvFormState>(key: K, value: CvFormState[K]) =>
    setForm((current) => (current ? { ...current, [key]: value } : current));

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {() =>
        form && (
          <Card
            title="CV de reference"
            actions={
              <Button busy={save.pending} onClick={() => void save.run(form)}>
                Enregistrer
              </Button>
            }
          >
            <GithubDetectionBanner profile={query.data} />
            <div className="form-grid">
              <TextField
                full
                label="Titre du CV"
                placeholder="Ex. : Responsable support client"
                value={form.headline}
                onChange={(event) => set("headline", event.target.value)}
              />
              <TextAreaField
                full
                label="Resume professionnel"
                rows={4}
                value={form.summary}
                onChange={(event) => set("summary", event.target.value)}
              />
              <TagInput
                label="Postes vises"
                values={form.target_roles}
                onChange={(values) => set("target_roles", values)}
              />
              <TagInput
                label="Competences cles"
                values={form.core_skills}
                onChange={(values) => set("core_skills", values)}
              />
              <RecordListEditor
                title="Experiences"
                addLabel="Ajouter une experience"
                records={form.experiences}
                onChange={(records) => set("experiences", records)}
                fields={[
                  { id: "title", label: "Poste" },
                  { id: "company", label: "Entreprise" },
                  { id: "period", label: "Periode (ex. : 2021 - 2024)" },
                  { id: "description", label: "Description", multiline: true },
                ]}
              />
              <RecordListEditor
                title="Formations"
                addLabel="Ajouter une formation"
                records={form.education_entries}
                onChange={(records) => set("education_entries", records)}
                fields={[
                  { id: "degree", label: "Diplome" },
                  { id: "school", label: "Etablissement" },
                  { id: "year", label: "Annee" },
                ]}
              />
              <RecordListEditor
                title="Langues"
                addLabel="Ajouter une langue"
                records={form.languages}
                onChange={(records) => set("languages", records)}
                fields={[
                  { id: "language", label: "Langue" },
                  { id: "level", label: "Niveau" },
                ]}
              />
              <RecordListEditor
                title="Certifications"
                addLabel="Ajouter une certification"
                records={form.certifications}
                onChange={(records) => set("certifications", records)}
                fields={[
                  { id: "name", label: "Nom" },
                  { id: "year", label: "Annee" },
                ]}
              />
              <RecordListEditor
                title="Projets"
                addLabel="Ajouter un projet"
                records={form.projects}
                onChange={(records) => set("projects", records)}
                fields={[
                  { id: "name", label: "Nom du projet" },
                  { id: "url", label: "Lien" },
                  { id: "description", label: "Description", multiline: true },
                ]}
              />
            </div>
            {save.error && (
              <p className="small text-danger" style={{ marginTop: 12 }}>
                {save.error.message}
              </p>
            )}
          </Card>
        )
      }
    </AsyncView>
  );
}
