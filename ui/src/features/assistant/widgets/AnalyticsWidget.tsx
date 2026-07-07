import { Link } from "react-router-dom";
import { analyticsApi } from "../../../api/endpoints/analytics";
import { profileApi } from "../../../api/endpoints/profile";
import { AsyncView } from "../../../components/ui/AsyncView";
import { BarChart } from "../../../components/ui/BarChart";
import { useQuery } from "../../../hooks/useQuery";
import { asArray, asNumber, asString, formatNumber, unwrap } from "../../../lib/format";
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

/** Conversion funnel mini-chart, surfaced in the conversation. */
export function AnalyticsWidget() {
  const profile = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profile.data);
  const query = useQuery(() => analyticsApi.funnel(), [missionReady], {
    enabled: missionReady,
    cacheKey: "assistant.analytics.funnel",
  });

  return (
    <WidgetShell title="Performance" icon="analytics" to="/analytics">
      {!profile.loading && !missionReady ? (
        <div className="stack-sm">
          <p className="small muted">
            Les statistiques apparaitront apres une premiere mission: offres
            trouvees, candidatures preparees, envois et retours.
          </p>
          <Link className="btn btn--outline" to="/">
            Demarrer la mission
          </Link>
        </div>
      ) : (
        <AsyncView
          loading={profile.loading || query.loading}
          error={profile.error || query.error}
          data={query.data}
          onRetry={query.refetch}
        >
          {(payload) => {
            const funnel = unwrap(payload);
            return (
              <BarChart
                format={formatNumber}
                items={[
                  { label: "Offres collectees", value: asNumber(funnel.openings_total) ?? 0 },
                  { label: "Qualifiees", value: asNumber(funnel.qualified_openings) ?? 0 },
                  { label: "Candidatures", value: asNumber(funnel.applications_total) ?? 0 },
                  { label: "Reponses", value: asNumber(funnel.responses_total) ?? 0 },
                  { label: "Entretiens", value: asNumber(funnel.interviews_total) ?? 0 },
                ]}
              />
            );
          }}
        </AsyncView>
      )}
    </WidgetShell>
  );
}
