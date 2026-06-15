import { useEffect, useMemo, useRef } from "react";
import { Link } from "react-router-dom";
import { githubApi } from "../../api/endpoints/github";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";

/** GitHub path segments that are never a username/org. */
const RESERVED = new Set([
  "orgs",
  "sponsors",
  "about",
  "features",
  "topics",
  "collections",
  "trending",
  "marketplace",
  "pulls",
  "issues",
  "notifications",
  "settings",
  "explore",
  "login",
  "join",
  "search",
]);

const GITHUB_RE = /github\.com\/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/i;

/**
 * Find a GitHub username already present in the user's CV data (project links,
 * summary, experiences). The point is that the user should not have to tell
 * FastJob they have a GitHub — if their CV mentions one, the agent mines it.
 */
export function detectGithubUsername(profile: Record<string, unknown>): string | null {
  const texts: string[] = [];
  const push = (value: unknown) => {
    const s = asString(value).trim();
    if (s) texts.push(s);
  };
  push(profile.github_url);
  push(profile.github);
  push(profile.website);
  push(profile.summary);
  push(profile.headline);
  asArray<unknown>(profile.links).forEach(push);
  asArray<Record<string, unknown>>(profile.projects).forEach((project) => {
    push(project.url);
    push(project.link);
    push(project.description);
  });
  asArray<Record<string, unknown>>(profile.experiences).forEach((exp) =>
    push(exp.description),
  );

  for (const text of texts) {
    const match = text.match(GITHUB_RE);
    if (match) {
      const user = match[1];
      if (!RESERVED.has(user.toLowerCase())) {
        return user;
      }
    }
  }
  return null;
}

const RUNNING_STATES = new Set(["queued", "running", "in_progress", "started"]);
const FAILED_STATES = new Set(["failed", "error"]);

interface GithubDetectionBannerProps {
  profile: Record<string, unknown> | null | undefined;
}

/**
 * When the user's CV mentions a GitHub, FastJob mines the repositories itself —
 * the agent does the work, the user does not click "analyse". Extraction runs
 * in a background job (token-optional, public repos), so this never blocks; the
 * banner just reports progress and links to the detailed view.
 */
export function GithubDetectionBanner({ profile }: GithubDetectionBannerProps) {
  const { me } = useAuth();
  const username = useMemo(
    () => (profile ? detectGithubUsername(profile) : null),
    [profile],
  );
  const statusQuery = useQuery(() => githubApi.status(), []);
  const firedRef = useRef(false);

  const status = asRecord(statusQuery.data);
  const job = asRecord(status.latest_job);
  const jobStatus = asString(job.status, "");
  const repoCount = asNumber(status.repo_count) ?? 0;
  const analysed = repoCount > 0;
  const running = RUNNING_STATES.has(jobStatus);
  const failed = FAILED_STATES.has(jobStatus);
  const eligible = me?.onboarding_complete !== false && Boolean(username);

  const extract = useAction(() =>
    githubApi.extract({ username: username ?? undefined, max_repos: 50 }),
  );

  // The agent starts the analysis on its own: a real profile, a detected
  // GitHub, and no prior job/result yet. Fires exactly once.
  useEffect(() => {
    if (firedRef.current || statusQuery.loading || !eligible) {
      return;
    }
    if (analysed || running || jobStatus) {
      return;
    }
    firedRef.current = true;
    void extract.run().then(() => statusQuery.refetch());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusQuery.loading, eligible, analysed, running, jobStatus]);

  // Poll while a background job is in flight so the banner reflects completion.
  useEffect(() => {
    if (!running && !(firedRef.current && !analysed && !failed)) {
      return;
    }
    const timer = setInterval(() => statusQuery.refetch(), 4000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, analysed, failed]);

  if (!eligible || analysed) {
    return null;
  }

  if (failed) {
    return (
      <RiskBanner kinds={[]} tone="warn">
        <div className="stack-sm">
          <strong>FastJob n'a pas pu lire votre GitHub (@{username})</strong>
          <span className="small muted">
            Pour les dépôts privés ou en cas de limite GitHub, ajoutez un accès
            en lecture et FastJob réessaiera.
          </span>
          <div>
            <Link to="/profile?tab=github" className="btn btn--sm">
              Ajouter un accès GitHub
            </Link>
          </div>
        </div>
      </RiskBanner>
    );
  }

  return (
    <RiskBanner kinds={[]} tone="info">
      <div className="stack-sm">
        <strong>FastJob analyse votre GitHub (@{username})</strong>
        <span className="small muted">
          FastJob lit vos dépôts en arrière-plan pour prouver automatiquement vos
          compétences (langages, frameworks, projets). Vous pouvez continuer,
          c'est en cours.
        </span>
        <div>
          <Link to="/profile?tab=github" className="btn btn--sm btn--outline">
            Voir l'avancement
          </Link>
        </div>
      </div>
    </RiskBanner>
  );
}
