import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { CvBuilderForm } from "./CvBuilderForm";
import { CvDocumentsPanel } from "./CvDocumentsPanel";

const TABS = [
  { id: "builder", label: "Mon CV de référence" },
  { id: "documents", label: "CV générés" },
];

/** CV hub: reference CV editing and generated targeted variants. */
export function CvPage() {
  const [tab, setTab] = useState("builder");

  return (
    <>
      <PageHeader
        title="CV"
        subtitle="Votre CV de référence sert de base : FastJob en génère une version optimisée pour chaque offre."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "builder" && <CvBuilderForm />}
        {tab === "documents" && <CvDocumentsPanel />}
      </div>
    </>
  );
}
