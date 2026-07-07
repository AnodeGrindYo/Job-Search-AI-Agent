import { Link } from "react-router-dom";
import { applicationsApi } from "../../../api/endpoints/applications";
import { profileApi } from "../../../api/endpoints/profile";
import { AsyncView } from "../../../components/ui/AsyncView";
import { StatusBadge } from "../../../components/ui/Badge";
import { DataTable } from "../../../components/ui/DataTable";
import { useQuery } from "../../../hooks/useQuery";
import { asArray, asString, formatDate, pickList, unwrap } from "../../../lib/format";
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

/** Recent applications, surfaced in the conversation. */
export function ApplicationsWidget() {
  const profile = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profile.data);
  const query = useQuery(
    () => applicationsApi.list({ sort: "id", order: "desc", limit: 5 }),
    [missionReady],
    { enabled: missionReady, cacheKey: "assistant.applications.recent.5" },
  );
  const applications = pickList<Record<string, unknown>>(query.data);

  return (
    <WidgetShell title="Mes candidatures recentes" icon="applications" to="/applications">
      {!profile.loading && !missionReady ? (
        <div className="stack-sm">
          <p className="small muted">
            Aucune candidature ne peut etre preparee tant que FastJob n'a pas
            votre CV ou une mission claire. Donnez-moi d'abord le poste vise et
            vos criteres.
          </p>
          <Link className="btn btn--outline" to="/">
            Construire mon dossier
          </Link>
        </div>
      ) : (
        <AsyncView
          loading={profile.loading || query.loading}
          error={profile.error || query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => applications.length === 0}
          emptyTitle="Aucune candidature pour l'instant"
          emptyHint="Confiez une mission a FastJob pour qu'il prepare les candidatures."
        >
          {() => (
            <DataTable
              rows={applications}
              rowKey={(row) => asString(row.id, "?")}
              columns={[
                {
                  key: "target",
                  header: "Cible",
                  render: (row) =>
                    asString(row.opening_title, "") ||
                    `Spontanee - ${asString(row.company_name, "?")}`,
                },
                {
                  key: "status",
                  header: "Statut",
                  render: (row) => <StatusBadge status={row.status} />,
                },
                {
                  key: "date",
                  header: "Envoyee",
                  render: (row) => formatDate(row.applied_at),
                },
              ]}
            />
          )}
        </AsyncView>
      )}
    </WidgetShell>
  );
}
