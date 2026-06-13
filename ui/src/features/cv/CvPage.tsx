import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { CvChatBuilder } from "./CvChatBuilder";
import { CvImportPanel } from "../profile/CvImportPanel";
import { CvBuilderForm } from "./CvBuilderForm";
import { CvDocumentsPanel } from "./CvDocumentsPanel";

const TABS = [
  { id: "chat", label: "💬 Construire avec l'IA" },
  { id: "import", label: "📄 Importer un CV" },
  { id: "manual", label: "✏️ Mon CV de référence" },
  { id: "documents", label: "CV générés" },
];

/** CV hub: build (chat / import / manual) the reference CV, browse variants. */
export function CvPage() {
  const [tab, setTab] = useState("chat");

  return (
    <>
      <PageHeader
        title="CV"
        subtitle="Construisez votre CV en discutant avec l'IA, importez-le, ou éditez-le à la main. FastJob en génère ensuite une version optimisée par offre."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "chat" && (
          <CvChatBuilder
            onProfileBuilt={() => undefined}
            onReviewManually={() => setTab("manual")}
          />
        )}
        {tab === "import" && <CvImportPanel onImported={() => setTab("manual")} />}
        {tab === "manual" && <CvBuilderForm />}
        {tab === "documents" && <CvDocumentsPanel />}
      </div>
    </>
  );
}
