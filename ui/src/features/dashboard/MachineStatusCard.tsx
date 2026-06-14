import { Card } from "../../components/ui/Card";
import { StatusBadge } from "../../components/ui/Badge";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { asRecord, asString, formatNumber, formatPercent } from "../../lib/format";

interface MachineStatusCardProps {
  machine: unknown;
  worker: unknown;
}

/** Snapshot of the automation engine: state, rates, coverage. */
export function MachineStatusCard({ machine, worker }: MachineStatusCardProps) {
  const record = asRecord(machine);

  return (
    <Card
      title="Moteur d'automatisation"
      actions={<StatusBadge status={record.state ?? worker} />}
    >
      <KeyValueList
        items={[
          {
            label: "Taux de candidature auto",
            value: formatPercent(record.auto_send_rate),
          },
          { label: "Taux de réponse", value: formatPercent(record.response_rate) },
          {
            label: "Offres remote couvertes",
            value: formatNumber(record.coverage_remote),
          },
          {
            label: "Offres sur site couvertes",
            value: formatNumber(record.coverage_onsite),
          },
          {
            label: "Pays couverts",
            value: asString(record.coverage_countries, "0"),
          },
        ]}
      />
    </Card>
  );
}
