import { useState } from "react";
import { Link } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { PreferencesForm } from "./PreferencesForm";
import { GithubPanel } from "./GithubPanel";
import { SkillInsightsPanel } from "./SkillInsightsPanel";

const TABS = [
  { id: "preferences", label: "Preferences de recherche" },
  { id: "github", label: "GitHub" },
  { id: "insights", label: "Analyse du profil" },
];

export function ProfilePage() {
  const [tab, setTab] = useState("preferences");

  return (
    <>
      <PageHeader
        title="Profil & preferences"
        subtitle="Plus votre profil est precis, plus vos candidatures sont pertinentes."
        actions={
          <>
            <Link to="/" className="btn btn--outline">
              Retour a l'assistant
            </Link>
            <Link to="/cv" className="btn btn--outline">
              Gerer mon CV
            </Link>
          </>
        }
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "preferences" && <PreferencesForm />}
        {tab === "github" && <GithubPanel />}
        {tab === "insights" && <SkillInsightsPanel />}
      </div>
    </>
  );
}
