import { useMemo } from "react";
import { Link } from "react-router-dom";
import { githubApi } from "../../api/endpoints/github";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";

const RESERVED_GITHUB_PATHS = new Set([
  "about",
  "collections",
  "explore",
  "features",
  "issues",
  "join",
  "login",
  "marketplace",
  "notifications",
  "orgs",
  "pulls",
  "search",
  "settings",
  "sponsors",
  "topics",
  "trending",
]);

const GITHUB_RE = /github\.com\/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/i;

export function detectGithubUsername(profile: Record<string, unknown>): string | null {
  const texts: string[] = [];
  const push = (value: unknown) => {
    const text = asString(value, "").trim();
    if (text) {
      texts.push(text);
    }
  };

  push(profile.github_url);
  push(profile.github);
  push(profile.website);
  push(profile.portfolio_url);
  push(profile.summary);
  push(profile.headline);
  asArray<unknown>(profile.links).forEach(push);
  asArray<Record<string, unknown>>(profile.projects).forEach((project) => {
    push(project.url);
    push(project.link);
    push(project.description);
  });
  asArray<Record<string, unknown>>(profile.experiences).forEach((experience) => {
    push(experience.description);
    push(experience.url);
  });

  for (const text of texts) {
    const match = text.match(GITHUB_RE);
    if (!match) {
      continue;
    }
    const username = match[1];
    if (!RESERVED_GITHUB_PATHS.has(username.toLowerCase())) {
      return username;
    }
  }
  return null;
}

interface GithubDetectionBannerProps {
  profile: Record<string, unknown> | null | undefined;
}

export function GithubDetectionBanner({ profile }: GithubDetectionBannerProps) {
  const username = useMemo(
    () => (profile ? detectGithubUsername(profile) : null),
    [profile],
  );
  const statusQuery = useQuery(() => githubApi.status(), [username], {
    enabled: Boolean(username),
    cacheKey: "github.status",
  });

  if (!username) {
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
        <strong>FastJob a repere votre GitHub : @{username}</strong>
        <span className="small muted">
          FastJob peut lire vos depots pour prouver automatiquement vos
          competences et enrichir vos candidatures. Vous n'avez pas a ressaisir
          ces projets a la main.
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
