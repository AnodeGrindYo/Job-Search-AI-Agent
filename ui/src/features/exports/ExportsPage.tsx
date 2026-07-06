import { useState } from "react";
import { PageHeader } from "../../components/layout/PageHeader";
import { Tabs } from "../../components/ui/Tabs";
import { DownloadsPanel } from "./DownloadsPanel";
import { SheetsPanel } from "./SheetsPanel";
import { ProofPackPanel } from "./ProofPackPanel";

const TABS = [
  { id: "downloads", label: "Téléchargements" },
  { id: "sheets", label: "Google Sheets" },
  { id: "proof", label: "Dossier de preuves" },
];

/** Data out: file exports, Google Sheets projections, audit proof packs. */
export function ExportsPage() {
  const [tab, setTab] = useState("downloads");

  return (
    <>
      <PageHeader
        title="Exports & Google Sheets"
        subtitle="Vos donnees restent dans votre dossier FastJob : ici, vous choisissez explicitement ce qui sort."
      />
      <div className="stack">
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === "downloads" && <DownloadsPanel />}
        {tab === "sheets" && <SheetsPanel />}
        {tab === "proof" && <ProofPackPanel />}
      </div>
    </>
  );
}
