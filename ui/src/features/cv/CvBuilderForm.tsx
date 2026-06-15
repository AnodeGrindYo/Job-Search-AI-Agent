import { useEffect, useState, type ReactNode } from "react";
import { cvApi } from "../../api/endpoints/cv";
import type { CVProfilePayload } from "../../api/types";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { TextAreaField, TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { TagInput } from "../../components/ui/TagInput";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asString } from "../../lib/format";
import { openBlob } from "../../lib/download";
import { useToast } from "../../state/ToastContext";
import { FormationResearchBanner } from "../profile/FormationResearchBanner";
import { GithubDetectionBanner } from "../profile/GithubDetectionBanner";
import { RecordListEditor, type RecordField } from "./RecordListEditor";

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

type SectionId =
  | "header"
  | "roles"
  | "skills"
  | "experiences"
  | "education_entries"
  | "languages"
  | "certifications"
  | "projects";

const sectionTitles: Record<SectionId, string> = {
  header: "En-tête",
  roles: "Postes visés",
  skills: "Compétences clés",
  experiences: "Expériences",
  education_entries: "Formations",
  languages: "Langues",
  certifications: "Certifications",
  projects: "Projets",
};

const recordFields: Record<
  Exclude<
    SectionId,
    "header" | "roles" | "skills"
  >,
  { addLabel: string; fields: RecordField[]; titleKeys: string[]; metaKeys: string[] }
> = {
  experiences: {
    addLabel: "Ajouter une expérience",
    fields: [
      { id: "title", label: "Poste" },
      { id: "company", label: "Entreprise" },
      { id: "period", label: "Période (ex. : 2021 - 2024)" },
      { id: "description", label: "Description", multiline: true },
    ],
    titleKeys: ["title", "role", "position"],
    metaKeys: ["company", "period", "location"],
  },
  education_entries: {
    addLabel: "Ajouter une formation",
    fields: [
      { id: "degree", label: "Diplôme" },
      { id: "school", label: "Etablissement" },
      { id: "year", label: "Année" },
    ],
    titleKeys: ["degree", "title", "name"],
    metaKeys: ["school", "year"],
  },
  languages: {
    addLabel: "Ajouter une langue",
    fields: [
      { id: "language", label: "Langue" },
      { id: "level", label: "Niveau" },
    ],
    titleKeys: ["language", "name"],
    metaKeys: ["level"],
  },
  certifications: {
    addLabel: "Ajouter une certification",
    fields: [
      { id: "name", label: "Nom" },
      { id: "year", label: "Année" },
    ],
    titleKeys: ["name", "title"],
    metaKeys: ["issuer", "year"],
  },
  projects: {
    addLabel: "Ajouter un projet",
    fields: [
      { id: "name", label: "Nom du projet" },
      { id: "url", label: "Lien" },
      { id: "description", label: "Description", multiline: true },
    ],
    titleKeys: ["name", "title"],
    metaKeys: ["url", "period"],
  },
};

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

/** Placeholder strings that extraction leaves behind for "no value". */
const EMPTY_SENTINELS = new Set([
  "",
  "-",
  "--",
  "—",
  "–",
  "n/a",
  "na",
  "null",
  "none",
  "à compléter",
  "a completer",
]);

/** Returns the trimmed value, or "" when it is empty or a placeholder sentinel. */
function meaningful(value: string): string {
  const v = value.trim();
  return EMPTY_SENTINELS.has(v.toLowerCase()) ? "" : v;
}

function textValue(record: Record<string, unknown>, keys: string[]) {
  for (const key of keys) {
    const value = meaningful(asString(record[key]));
    if (value) {
      return value;
    }
  }
  return "";
}

function joinedMeta(record: Record<string, unknown>, keys: string[]) {
  return keys
    .map((key) => meaningful(asString(record[key])))
    .filter(Boolean)
    .join(" · ");
}

function recordDescription(record: Record<string, unknown>) {
  return meaningful(asString(record.description ?? record.summary ?? record.details));
}

/** A record worth showing has at least a title, some meta, or a description. */
function recordHasContent(
  record: Record<string, unknown>,
  titleKeys: string[],
  metaKeys: string[],
) {
  return Boolean(
    textValue(record, titleKeys) ||
      joinedMeta(record, metaKeys) ||
      recordDescription(record),
  );
}

function hasAnyContent(form: CvFormState) {
  return (
    form.headline.trim() ||
    form.summary.trim() ||
    form.target_roles.length > 0 ||
    form.core_skills.length > 0 ||
    form.experiences.length > 0 ||
    form.education_entries.length > 0 ||
    form.languages.length > 0 ||
    form.certifications.length > 0 ||
    form.projects.length > 0
  );
}

interface EditableSectionProps {
  title: string;
  empty?: boolean;
  onEdit: () => void;
  children: ReactNode;
}

function EditableSection({ title, empty, onEdit, children }: EditableSectionProps) {
  return (
    <section className="cv-paper__section">
      <div className="cv-paper__section-head">
        <h3 className="cv-paper__section-title">{title}</h3>
        <Button variant="outline" size="sm" onClick={onEdit}>
          Modifier
        </Button>
      </div>
      {empty ? <p className="cv-paper__empty">Aucune information renseignée.</p> : children}
    </section>
  );
}

interface ChipListProps {
  values: string[];
}

const MAX_CHIPS = 36;

function ChipList({ values }: ChipListProps) {
  const clean = values.map((value) => value.trim()).filter(Boolean);
  const shown = clean.slice(0, MAX_CHIPS);
  const extra = clean.length - shown.length;
  return (
    <div className="cv-paper__chips">
      {shown.map((value, index) => (
        <span key={`${value}-${index}`} className="cv-paper__chip" title={value}>
          {value}
        </span>
      ))}
      {extra > 0 && (
        <span className="cv-paper__chip cv-paper__chip--more">+{extra} autres</span>
      )}
    </div>
  );
}

interface RecordPreviewListProps {
  records: RecordList;
  titleKeys: string[];
  metaKeys: string[];
}

const MAX_RECORDS = 8;

function RecordPreviewList({ records, titleKeys, metaKeys }: RecordPreviewListProps) {
  const withContent = records.filter((record) =>
    recordHasContent(record, titleKeys, metaKeys),
  );
  if (withContent.length === 0) {
    return <p className="cv-paper__empty">Aucune information renseignée.</p>;
  }
  const shown = withContent.slice(0, MAX_RECORDS);
  const extra = withContent.length - shown.length;
  return (
    <div className="cv-paper__list">
      {shown.map((record, index) => {
        const title = textValue(record, titleKeys) || `Élément ${index + 1}`;
        const meta = joinedMeta(record, metaKeys);
        const description = recordDescription(record);

        return (
          <article key={index} className="cv-paper__item">
            <div>
              <h4 className="cv-paper__item-title">{title}</h4>
              {meta && <p className="cv-paper__item-meta">{meta}</p>}
            </div>
            {description && <p className="cv-paper__item-text">{description}</p>}
          </article>
        );
      })}
      {extra > 0 && (
        <p className="cv-paper__more">
          +{extra} autres - modifiez la section pour tout voir.
        </p>
      )}
    </div>
  );
}

interface EditModalProps {
  section: SectionId;
  form: CvFormState;
  onClose: () => void;
  set: <K extends keyof CvFormState>(key: K, value: CvFormState[K]) => void;
}

function EditSectionModal({ section, form, onClose, set }: EditModalProps) {
  const title = `Modifier - ${sectionTitles[section]}`;

  let content: ReactNode = null;
  if (section === "header") {
    content = (
      <div className="form-grid">
        <TextField
          full
          label="Titre du CV"
          placeholder="Ex. : Data scientist - Python / IA"
          value={form.headline}
          onChange={(event) => set("headline", event.target.value)}
        />
        <TextAreaField
          full
          label="Résumé professionnel"
          rows={6}
          value={form.summary}
          onChange={(event) => set("summary", event.target.value)}
        />
      </div>
    );
  } else if (section === "roles") {
    content = (
      <TagInput
        full
        label="Postes visés"
        values={form.target_roles}
        onChange={(values) => set("target_roles", values)}
      />
    );
  } else if (section === "skills") {
    content = (
      <TagInput
        full
        label="Compétences clés"
        values={form.core_skills}
        onChange={(values) => set("core_skills", values)}
      />
    );
  } else {
    const config = recordFields[section];
    content = (
      <RecordListEditor
        title={sectionTitles[section]}
        addLabel={config.addLabel}
        records={form[section]}
        onChange={(records) => set(section, records)}
        fields={config.fields}
      />
    );
  }

  return (
    <Modal
      title={title}
      wide={section !== "roles" && section !== "skills"}
      onClose={onClose}
      footer={
        <Button onClick={onClose}>
          Appliquer
        </Button>
      }
    >
      {content}
    </Modal>
  );
}

/** Reference CV editor: the clean base used to generate targeted variants. */
export function CvBuilderForm() {
  const { notify } = useToast();
  const query = useQuery(() => cvApi.getProfile(), []);
  const [form, setForm] = useState<CvFormState | null>(null);
  const [activeSection, setActiveSection] = useState<SectionId | null>(null);

  useEffect(() => {
    if (query.data && !form) {
      setForm(toFormState(query.data));
    }
  }, [query.data, form]);

  const save = useAction(
    (payload: CVProfilePayload) => cvApi.saveProfile(payload),
    { onSuccess: () => notify("CV de référence enregistré", "success") },
  );

  const downloadPdf = useAction(
    async () => openBlob(await cvApi.referencePdf()),
    { onError: (error) => notify(`PDF indisponible : ${error.message}`, "error") },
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
          <>
            <Card
              title="CV de référence"
              actions={
                <>
                  <Button
                    variant="outline"
                    busy={downloadPdf.pending}
                    onClick={() => void downloadPdf.run()}
                  >
                    Télécharger en PDF
                  </Button>
                  <Button busy={save.pending} onClick={() => void save.run(form)}>
                    Enregistrer
                  </Button>
                </>
              }
            >
              <div className="cv-reference-layout">
                <GithubDetectionBanner profile={query.data} />
                <FormationResearchBanner
                  profile={query.data}
                  onResearched={query.refetch}
                />
                <div className="cv-reference-note">
                  Ce CV sert de base aux variantes générées pour chaque offre.
                </div>

                <article className="cv-paper" aria-label="Aperçu du CV de référence">
                  <header className="cv-paper__header">
                    <div>
                      <p className="cv-paper__eyebrow">CV de référence</p>
                      <h2 className="cv-paper__headline">
                        {form.headline || "Titre du CV à compléter"}
                      </h2>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setActiveSection("header")}
                    >
                      Modifier
                    </Button>
                  </header>

                  {!hasAnyContent(form) && (
                    <p className="cv-paper__empty">
                      Importez un CV ou complétez les sections importantes pour permettre à
                      FastJob de générer des variantes ciblées.
                    </p>
                  )}

                  {form.summary && <p className="cv-paper__summary">{form.summary}</p>}

                  <EditableSection
                    title={sectionTitles.roles}
                    empty={form.target_roles.length === 0}
                    onEdit={() => setActiveSection("roles")}
                  >
                    <ChipList values={form.target_roles} />
                  </EditableSection>

                  <EditableSection
                    title={sectionTitles.skills}
                    empty={form.core_skills.length === 0}
                    onEdit={() => setActiveSection("skills")}
                  >
                    <ChipList values={form.core_skills} />
                  </EditableSection>

                  <EditableSection
                    title={sectionTitles.experiences}
                    empty={form.experiences.length === 0}
                    onEdit={() => setActiveSection("experiences")}
                  >
                    <RecordPreviewList
                      records={form.experiences}
                      titleKeys={recordFields.experiences.titleKeys}
                      metaKeys={recordFields.experiences.metaKeys}
                    />
                  </EditableSection>

                  <EditableSection
                    title={sectionTitles.education_entries}
                    empty={form.education_entries.length === 0}
                    onEdit={() => setActiveSection("education_entries")}
                  >
                    <RecordPreviewList
                      records={form.education_entries}
                      titleKeys={recordFields.education_entries.titleKeys}
                      metaKeys={recordFields.education_entries.metaKeys}
                    />
                  </EditableSection>

                  <EditableSection
                    title={sectionTitles.projects}
                    empty={form.projects.length === 0}
                    onEdit={() => setActiveSection("projects")}
                  >
                    <RecordPreviewList
                      records={form.projects}
                      titleKeys={recordFields.projects.titleKeys}
                      metaKeys={recordFields.projects.metaKeys}
                    />
                  </EditableSection>

                  <div className="cv-paper__columns">
                    <EditableSection
                      title={sectionTitles.languages}
                      empty={form.languages.length === 0}
                      onEdit={() => setActiveSection("languages")}
                    >
                      <RecordPreviewList
                        records={form.languages}
                        titleKeys={recordFields.languages.titleKeys}
                        metaKeys={recordFields.languages.metaKeys}
                      />
                    </EditableSection>

                    <EditableSection
                      title={sectionTitles.certifications}
                      empty={form.certifications.length === 0}
                      onEdit={() => setActiveSection("certifications")}
                    >
                      <RecordPreviewList
                        records={form.certifications}
                        titleKeys={recordFields.certifications.titleKeys}
                        metaKeys={recordFields.certifications.metaKeys}
                      />
                    </EditableSection>
                  </div>
                </article>

                {save.error && (
                  <p className="small text-danger">
                    {save.error.message}
                  </p>
                )}
              </div>
            </Card>

            {activeSection && (
              <EditSectionModal
                section={activeSection}
                form={form}
                set={set}
                onClose={() => setActiveSection(null)}
              />
            )}
          </>
        )
      }
    </AsyncView>
  );
}
