import { useMemo } from "react";
import { Link } from "react-router-dom";
import { githubApi } from "../../api/endpoints/github";
import { RiskBanner } from "../../components/ui/RiskBanner";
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
 * FastJob they have a GitHub — if their CV mentions one, the agent offers to
 * mine it.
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

interface GithubDetectionBannerProps {
  profile: Record<string, unknown> | null | undefined;
}

/**
 * When the user's CV mentions a GitHub but no analysis has run yet, proactively
 * offer to mine their repositories. Renders nothing when there is no detectable
 * GitHub or the portfolio was already analysed.
 */
export function GithubDetectionBanner({ profile }: GithubDetectionBannerProps) {
  const { me } = useAuth();
  const username = useMemo(
    () => (profile ? detectGithubUsername(profile) : null),
    [profile],
  );
  const statusQuery = useQuery(() => githubApi.status(), []);

  // Never surface on a profile the user has not yet established (stale/dev data).
  if (me?.onboarding_complete === false || !username) {
    return null;
  }
  const status = asRecord(statusQuery.data);
  const alreadyAnalysed = (asNumber(status.repo_count) ?? 0) > 0;
  if (alreadyAnalysed) {
    return null;
  }

  return (
    <RiskBanner kinds={[]} tone="info">
      <div className="stack-sm">
        <strong>FastJob a repéré votre GitHub : @{username}</strong>
        <span className="small muted">
          FastJob peut lire vos dépôts pour prouver automatiquement vos
          compétences (langages, frameworks, projets) et les mettre en avant,
          sans que vous ayez à les saisir.
        </span>
        <div>
          <Link to="/profile?tab=github" className="btn btn--sm">
            Analyser mon GitHub
          </Link>
        </div>
      </div>
    </RiskBanner>
  );
}
