import { useState } from "react";
import { Link } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { CommandCenterPanel } from "./CommandCenterPanel";
import { EnginePanel } from "./EnginePanel";
import { RunsHistoryPanel } from "./RunsHistoryPanel";

const TABS = [
  { id: "pilot", label: "Mission agent" },
  { id: "engine", label: "Reglages avances" },
  { id: "history", label: "Historique & direct" },
];

export function AutopilotPage() {
  const [tab, setTab] = useState("pilot");

  return (
    <>
      <PageHeader
        title="Auto-pilote"
        subtitle="Confiez la prospection a FastJob: l'agent collecte, trie et prepare les candidatures en volume, sans envoi reel sans validation."
        actions={
          <Link to="/" className="btn btn--outline">
            Retour a l'assistant
          </Link>
        }
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "pilot" && <CommandCenterPanel />}
        {tab === "engine" && <EnginePanel />}
        {tab === "history" && <RunsHistoryPanel />}
      </div>
    </>
  );
}
