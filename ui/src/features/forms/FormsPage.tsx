import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { FormAnalyzePanel } from "./FormAnalyzePanel";
import { FillPlanPanel } from "./FillPlanPanel";
import { KnownFormsPanel } from "./KnownFormsPanel";

const TABS = [
  { id: "analyze", label: "Analyser un formulaire" },
  { id: "plan", label: "Plan de remplissage" },
  { id: "known", label: "Formulaires appris" },
];

/** ATS form tooling: understand application forms and pre-fill them safely. */
export function FormsPage() {
  const [tab, setTab] = useState("analyze");

  return (
    <>
      <PageHeader
        title="Formulaires ATS"
        subtitle="FastJob apprend les formulaires de candidature et prépare leur remplissage - sans jamais soumettre à votre place."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "analyze" && <FormAnalyzePanel />}
        {tab === "plan" && <FillPlanPanel />}
        {tab === "known" && <KnownFormsPanel />}
      </div>
    </>
  );
}
