import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { UsersPanel } from "./UsersPanel";
import { UsagePanel } from "./UsagePanel";
import { DiagnosticsPanel } from "./DiagnosticsPanel";
import { SystemHealthPanel } from "./SystemHealthPanel";

const TABS = [
  { id: "users", label: "Utilisateurs & accès" },
  { id: "usage", label: "Usage & coûts" },
  { id: "diagnostics", label: "Diagnostics & bugs" },
  { id: "health", label: "Santé & capacité" },
];

/** Operator console for the private beta. */
export function AdminPage() {
  const [tab, setTab] = useState("users");

  return (
    <>
      <PageHeader
        title="Console admin"
        subtitle="Pilotage de la beta : comptes, accès, usage, diagnostics et santé système."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "users" && <UsersPanel />}
        {tab === "usage" && <UsagePanel />}
        {tab === "diagnostics" && <DiagnosticsPanel />}
        {tab === "health" && <SystemHealthPanel />}
      </div>
    </>
  );
}
