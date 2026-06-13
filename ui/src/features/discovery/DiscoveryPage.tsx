import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { CandidatesPanel } from "./CandidatesPanel";
import { DiscoveryOpsPanel } from "./DiscoveryOpsPanel";
import { CoveragePanel } from "./CoveragePanel";

const TABS = [
  { id: "candidates", label: "Sources candidates" },
  { id: "operations", label: "Opérations de découverte" },
  { id: "coverage", label: "Couverture" },
];

/** Discovery hub: review found sites, launch discovery ops, measure coverage. */
export function DiscoveryPage() {
  const [tab, setTab] = useState("candidates");

  return (
    <>
      <PageHeader
        title="Découverte de sources"
        subtitle="FastJob déniche de nouveaux sites d'offres ; vous validez ce qui entre au catalogue."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "candidates" && <CandidatesPanel />}
        {tab === "operations" && <DiscoveryOpsPanel />}
        {tab === "coverage" && <CoveragePanel />}
      </div>
    </>
  );
}
