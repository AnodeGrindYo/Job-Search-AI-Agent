import { Link } from "react-router-dom";
import { Card } from "../../components/ui/Card";
import { StatusBadge } from "../../components/ui/Badge";
import { asArray, asRecord, asString, formatDateTime } from "../../lib/format";

/** Summary of the most recent automation cycle and its steps. */
export function LastCycleCard({ lastCycle }: { lastCycle: unknown }) {
  const cycle = asRecord(lastCycle);
  const steps = asArray<Record<string, unknown>>(cycle.steps);

  if (!cycle.workflow_run_id) {
    return (
      <Card title="Dernier cycle">
        <p className="muted small">
          Aucun cycle n'a encore tourné. Lancez l'auto-pilote pour démarrer la
          collecte et la préparation de vos candidatures.
        </p>
      </Card>
    );
  }

  return (
    <Card
      title="Dernier cycle"
      actions={<StatusBadge status={cycle.status} />}
    >
      <div className="stack-sm">
        <p className="small muted">
          Démarré le {formatDateTime(cycle.started_at)}
          {cycle.dry_run === true ? " · simulation (dry-run)" : ""}
        </p>
        {asString(cycle.error_message, "") !== "" && (
          <p className="small text-danger prewrap">{asString(cycle.error_message)}</p>
        )}
        <ul style={{ margin: 0, paddingLeft: 18 }} className="small">
          {steps.slice(0, 6).map((step, index) => (
            <li key={index}>
              {asString(step.step_name)} — <StatusBadge status={step.status} />
            </li>
          ))}
        </ul>
        <Link to="/autopilot" className="small">
          Voir tout l'historique →
        </Link>
      </div>
    </Card>
  );
}
