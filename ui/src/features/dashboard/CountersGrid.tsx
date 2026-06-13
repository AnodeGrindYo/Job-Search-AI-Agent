import { StatCard } from "../../components/ui/StatCard";
import { asNumber, asRecord, formatNumber } from "../../lib/format";

interface CountersGridProps {
  counts: unknown;
  deltas: unknown;
}

const COUNTERS: { key: string; label: string; deltaKey?: string }[] = [
  { key: "openings", label: "Offres collectées", deltaKey: "openings" },
  { key: "qualified", label: "Offres compatibles", deltaKey: "qualified" },
  { key: "applied", label: "Candidatures lancées", deltaKey: "applied" },
  { key: "responses", label: "Réponses reçues", deltaKey: "responses" },
  { key: "companies", label: "Entreprises suivies" },
  { key: "sources", label: "Sources actives" },
];

/** Key product counters with per-cycle deltas. */
export function CountersGrid({ counts, deltas }: CountersGridProps) {
  const countRecord = asRecord(counts);
  const deltaRecord = asRecord(deltas);

  return (
    <div className="grid-cards">
      {COUNTERS.map(({ key, label, deltaKey }) => {
        const delta = deltaKey ? asNumber(deltaRecord[deltaKey]) : null;
        return (
          <StatCard
            key={key}
            label={label}
            value={formatNumber(asNumber(countRecord[key]) ?? 0)}
            hint={delta && delta > 0 ? `+${delta} au dernier cycle` : undefined}
          />
        );
      })}
    </div>
  );
}
