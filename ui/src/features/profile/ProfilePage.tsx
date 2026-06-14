import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { PreferencesForm } from "./PreferencesForm";
import { GithubPanel } from "./GithubPanel";
import { SkillInsightsPanel } from "./SkillInsightsPanel";

const TABS = [
  { id: "preferences", label: "Préférences de recherche" },
  { id: "github", label: "GitHub" },
  { id: "insights", label: "Analyse du profil" },
];

const TAB_IDS = TABS.map((item) => item.id);

/** Candidate profile hub: search preferences, GitHub mining, skill gaps. */
export function ProfilePage() {
  const [searchParams] = useSearchParams();
  const requestedTab = searchParams.get("tab");
  const [tab, setTab] = useState(
    requestedTab && TAB_IDS.includes(requestedTab) ? requestedTab : "preferences",
  );

  return (
    <>
      <PageHeader
        title="Profil & préférences"
        subtitle="Plus votre profil est précis, plus vos candidatures sont pertinentes."
        actions={
          <Link to="/cv" className="btn btn--outline">
            Gérer mon CV
          </Link>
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
