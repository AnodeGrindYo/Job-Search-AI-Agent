import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { PreferencesForm } from "./PreferencesForm";
import { CvImportPanel } from "./CvImportPanel";
import { GithubPanel } from "./GithubPanel";
import { SkillInsightsPanel } from "./SkillInsightsPanel";

const TABS = [
  { id: "preferences", label: "Préférences de recherche" },
  { id: "import", label: "Importer un CV" },
  { id: "github", label: "GitHub" },
  { id: "insights", label: "Analyse du profil" },
];

/** Candidate profile hub: search preferences, CV import, GitHub mining, gaps. */
export function ProfilePage() {
  const [tab, setTab] = useState("preferences");

  return (
    <>
      <PageHeader
        title="Profil & préférences"
        subtitle="Plus votre profil est précis, plus vos candidatures sont pertinentes."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "preferences" && <PreferencesForm />}
        {tab === "import" && <CvImportPanel />}
        {tab === "github" && <GithubPanel />}
        {tab === "insights" && <SkillInsightsPanel />}
      </div>
    </>
  );
}
