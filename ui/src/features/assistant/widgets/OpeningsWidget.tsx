import { Link } from "react-router-dom";
import { openingsApi } from "../../../api/endpoints/openings";
import { profileApi } from "../../../api/endpoints/profile";
import { AsyncView } from "../../../components/ui/AsyncView";
import { useQuery } from "../../../hooks/useQuery";
import { asArray, asString, pickList, unwrap } from "../../../lib/format";
import { OpeningCard } from "../../openings/OpeningCard";
import { WidgetShell } from "./WidgetShell";

function hasUsableProfile(payload: unknown): boolean {
  const profile = unwrap(payload);
  const remoteLevel = asString(profile.remote_level, "");
  const meaningfulRemoteLevel =
    remoteLevel && !["any", "indifferent", "none"].includes(remoteLevel);
  return (
    asArray(profile.skills_required).length > 0 ||
    asArray(profile.skills_optional).length > 0 ||
    asArray(profile.skills_nice_to_have).length > 0 ||
    asArray(profile.onsite_zones).length > 0 ||
    Boolean(meaningfulRemoteLevel)
  );
}

/** Top compatible openings, surfaced in the conversation. */
export function OpeningsWidget() {
  const profile = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const profileReady = hasUsableProfile(profile.data);
  const query = useQuery(
    () => openingsApi.list({ sort: "relevance_score", order: "desc", limit: 5 }),
    [profileReady],
    { enabled: profileReady, cacheKey: "assistant.openings.profiled.5" },
  );
  const openings = pickList<Record<string, unknown>>(query.data);

  return (
    <WidgetShell title="Offres compatibles" icon="openings" to="/openings">
      {!profile.loading && !profileReady ? (
        <div className="stack-sm">
          <p className="small muted">
            Donnez-moi d'abord un CV ou quelques criteres. Ensuite je pourrai
            trier les offres et preparer des candidatures pertinentes.
          </p>
          <Link className="btn btn--outline" to="/cv">
            Construire mon CV
          </Link>
        </div>
      ) : (
      <AsyncView
        loading={profile.loading || query.loading}
        error={profile.error || query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => openings.length === 0}
        emptyTitle="Aucune offre strictement compatible pour l'instant"
        emptyHint="Confiez une mission a FastJob pour chercher plus largement sans vous montrer de fausses pistes."
        emptyAction={
          <Link className="btn btn--outline" to="/autopilot">
            Confier une mission
          </Link>
        }
      >
        {() => (
          <div className="stack-sm">
            {openings.map((opening) => (
              <OpeningCard key={String(opening.id)} opening={opening} />
            ))}
          </div>
        )}
      </AsyncView>
      )}
    </WidgetShell>
  );
}
