import { Link } from "react-router-dom";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { asNumber, asString } from "../../lib/format";

export const REMOTE_LABELS: Record<string, string> = {
  full: "Full remote",
  full_remote: "Full remote",
  remote: "Remote",
  hybrid: "Hybride",
  onsite: "Sur site",
};

/** Compact opening summary used in lists (offres, qualification, entreprise). */
export function OpeningCard({ opening }: { opening: Record<string, unknown> }) {
  const id = asNumber(opening.id);
  const title = asString(opening.normalized_title ?? opening.raw_title, "Sans titre");
  const remote = asString(opening.remote_type, "");
  const score = asNumber(opening.relevance_score);

  return (
    <Link
      to={`/openings/${id}`}
      className="card"
      style={{ display: "block", padding: 14, color: "inherit", textDecoration: "none" }}
    >
      <div className="stack-sm" style={{ gap: 6 }}>
        <strong>{title}</strong>
        <span className="small muted">
          {asString(opening.company_name, "Entreprise inconnue")}
          {asString(opening.normalized_location ?? opening.raw_location, "") !== "—" &&
          asString(opening.normalized_location ?? opening.raw_location, "")
            ? ` · ${asString(opening.normalized_location ?? opening.raw_location)}`
            : ""}
        </span>
        <div className="row-wrap" style={{ gap: 6 }}>
          {remote && <Badge tone="info">{REMOTE_LABELS[remote] ?? remote}</Badge>}
          {asString(opening.contract_type, "") !== "" &&
            asString(opening.contract_type, "—") !== "—" && (
              <Badge>{asString(opening.contract_type)}</Badge>
            )}
          {score !== null && (
            <Badge tone={score >= 0.7 ? "ok" : score >= 0.4 ? "warn" : "neutral"}>
              Score {Math.round(score * 100)} %
            </Badge>
          )}
          <StatusBadge status={opening.status} />
          {asString(opening.salary_raw, "") !== "" &&
            asString(opening.salary_raw, "—") !== "—" && (
              <span className="small muted">{asString(opening.salary_raw)}</span>
            )}
        </div>
      </div>
    </Link>
  );
}
