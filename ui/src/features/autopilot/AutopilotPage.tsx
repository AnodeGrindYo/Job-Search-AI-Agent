import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { CommandCenterPanel } from "./CommandCenterPanel";
import { EnginePanel } from "./EnginePanel";
import { RunsHistoryPanel } from "./RunsHistoryPanel";

const TABS = [
  { id: "pilot", label: "Pilotage" },
  { id: "engine", label: "Moteur & budgets" },
  { id: "history", label: "Historique & direct" },
];

/** Autopilot: one place to launch, supervise and bound the automation. */
export function AutopilotPage() {
  const [tab, setTab] = useState("pilot");

  return (
    <>
      <PageHeader
        title="Auto-pilote"
        subtitle="Lancez des centaines de candidatures optimisées — toujours dans les limites que vous fixez."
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
