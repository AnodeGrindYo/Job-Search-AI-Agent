import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { PreferencesForm } from "./PreferencesForm";
import { GithubPanel } from "./GithubPanel";
import { SkillInsightsPanel } from "./SkillInsightsPanel";

const TABS = [
  { id: "preferences", label: "Preferences de recherche" },
  { id: "insights", label: "Analyse du profil" },
];
const TAB_IDS = [...TABS.map((item) => item.id), "github"];

export function ProfilePage() {
  const [searchParams] = useSearchParams();
  const requestedTab = searchParams.get("tab");
  const [tab, setTab] = useState(
    requestedTab && TAB_IDS.includes(requestedTab) ? requestedTab : "preferences",
  );

  useEffect(() => {
    if (requestedTab && TAB_IDS.includes(requestedTab)) {
      setTab(requestedTab);
    }
  }, [requestedTab]);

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
        <Tabs
          items={
            tab === "github"
              ? [...TABS, { id: "github", label: "GitHub" }]
              : TABS
          }
          active={tab}
          onChange={setTab}
        />
        {tab === "preferences" && <PreferencesForm />}
        {tab === "github" && <GithubPanel />}
        {tab === "insights" && <SkillInsightsPanel />}
      </div>
    </>
  );
}
