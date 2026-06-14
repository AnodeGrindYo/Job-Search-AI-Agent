import { useState } from "react";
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

/** Autopilot: delegate prospecting while keeping explicit control. */
export function AutopilotPage() {
  const [tab, setTab] = useState("pilot");

  return (
    <>
      <PageHeader
        title="Auto-pilote"
        subtitle="Confiez la prospection a FastJob: l'agent collecte, trie et prepare les candidatures en volume, sans envoi reel sans validation."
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
