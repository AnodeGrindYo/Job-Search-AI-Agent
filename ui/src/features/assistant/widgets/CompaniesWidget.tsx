import { Link } from "react-router-dom";
import { companiesApi } from "../../../api/endpoints/companies";
import { profileApi } from "../../../api/endpoints/profile";
import { AsyncView } from "../../../components/ui/AsyncView";
import { Badge } from "../../../components/ui/Badge";
import { DataTable } from "../../../components/ui/DataTable";
import { useQuery } from "../../../hooks/useQuery";
import { asArray, asNumber, asString, pickList, unwrap } from "../../../lib/format";
import { WidgetShell } from "./WidgetShell";

function hasUsableMission(payload: unknown): boolean {
  const profile = unwrap(payload);
  const remoteLevel = asString(profile.remote_level, "");
  const meaningfulRemoteLevel =
    remoteLevel && !["any", "indifferent", "none"].includes(remoteLevel);
  return (
    asArray(profile.skills_required).length > 0 ||
    asArray(profile.skills_optional).length > 0 ||
    asArray(profile.skills_nice_to_have).length > 0 ||
    asArray(profile.onsite_zones).length > 0 ||
    Boolean(asString(profile.target_title, "").trim()) ||
    Boolean(meaningfulRemoteLevel)
  );
}

/** Top priority companies, surfaced in the conversation. */
export function CompaniesWidget() {
  const profile = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profile.data);
  const query = useQuery(
    () => companiesApi.list({ sort: "priority_score", order: "desc", limit: 5 }),
    [missionReady],
    { enabled: missionReady, cacheKey: "assistant.companies.priority.5" },
  );
  const companies = pickList<Record<string, unknown>>(query.data, "companies");

  return (
    <WidgetShell title="Entreprises prioritaires" icon="companies" to="/companies">
      {!profile.loading && !missionReady ? (
        <div className="stack-sm">
          <p className="small muted">
            Donnez-moi d'abord votre CV, le poste vise ou vos criteres. Ensuite
            je pourrai chercher les entreprises utiles au lieu d'afficher un CRM
            vide.
          </p>
          <Link className="btn btn--outline" to="/">
            Demarrer dans l'assistant
          </Link>
        </div>
      ) : (
      <AsyncView
        loading={profile.loading || query.loading}
        error={profile.error || query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => companies.length === 0}
        emptyTitle="Aucune entreprise prioritaire pour l'instant"
        emptyHint="Confiez une mission a FastJob pour qu'il decouvre et classe les entreprises pertinentes."
      >
        {() => (
          <DataTable
            rows={companies}
            rowKey={(row) => asString(row.id, "?")}
            columns={[
              {
                key: "name",
                header: "Entreprise",
                render: (row) => <strong>{asString(row.name)}</strong>,
              },
              {
                key: "offers",
                header: "Offres",
                render: (row) => asString(row.openings_count, "0"),
              },
              {
                key: "fit",
                header: "Adéquation",
                render: (row) => {
                  const fit = asNumber(row.fit_score);
                  return fit !== null ? <Badge tone="ok">{fit}/10</Badge> : "—";
                },
              },
            ]}
          />
        )}
      </AsyncView>
      )}
    </WidgetShell>
  );
}
