import { useEffect, useMemo, useRef } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";

/** Diploma/degree names declared in the profile's education entries. */
export function detectFormations(profile: Record<string, unknown>): string[] {
  return asArray<Record<string, unknown>>(profile.education_entries)
    .map((entry) =>
      asString(entry.degree ?? entry.title ?? entry.name ?? entry.label).trim(),
    )
    .filter(Boolean);
}

const RUNNING_STATES = new Set(["queued", "running", "in_progress", "started"]);
const FAILED_STATES = new Set(["failed", "error"]);

interface FormationResearchBannerProps {
  profile: Record<string, unknown> | null | undefined;
  onResearched?: () => void;
}

/**
 * When the profile declares formations, FastJob looks up their official
 * curriculum itself and extracts the skills they teach — the agent does the
 * work, the user does not click. The lookup runs as a background job, so it
 * never blocks; the banner reports progress and result.
 */
export function FormationResearchBanner({
  profile,
  onResearched,
}: FormationResearchBannerProps) {
  const { me } = useAuth();
  const formations = useMemo(
    () => (profile ? detectFormations(profile) : []),
    [profile],
  );
  const statusQuery = useQuery(() => profileApi.researchDiplomasStatus(), []);
  const firedRef = useRef(false);
  const notifiedRef = useRef(false);

  const status = asRecord(statusQuery.data);
  const job = asRecord(status.latest_job);
  const jobStatus = asString(job.status, "");
  const running = RUNNING_STATES.has(jobStatus);
  const failed = FAILED_STATES.has(jobStatus);
  const succeeded = jobStatus === "succeeded";
  const skillsAdded = asNumber(job.skills_added) ?? 0;
  const eligible = me?.onboarding_complete !== false && formations.length > 0;

  const start = useAction(() =>
    profileApi.researchDiplomasStart({ confirm: true }),
  );

  // The agent starts the lookup on its own once there is a real profile with
  // formations and no prior job. Fires exactly once per mount.
  useEffect(() => {
    if (firedRef.current || statusQuery.loading || !eligible) {
      return;
    }
    if (jobStatus) {
      return;
    }
    firedRef.current = true;
    void start.run().then(() => statusQuery.refetch());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusQuery.loading, eligible, jobStatus]);

  // Poll while the background job is in flight.
  useEffect(() => {
    if (!running && !(firedRef.current && !jobStatus)) {
      return;
    }
    const timer = setInterval(() => statusQuery.refetch(), 4000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, jobStatus]);

  // Refresh the surrounding profile view once enrichment finishes.
  useEffect(() => {
    if (succeeded && !notifiedRef.current) {
      notifiedRef.current = true;
      onResearched?.();
    }
  }, [succeeded, onResearched]);

  if (!eligible || succeeded) {
    return null;
  }

  if (failed) {
    return (
      <RiskBanner kinds={[]} tone="warn">
        <div className="stack-sm">
          <strong>FastJob n'a pas pu analyser vos formations</strong>
          <span className="small muted">
            La recherche du programme n'a pas abouti (modèle local ou accès
            réseau). FastJob réessaiera plus tard.
          </span>
        </div>
      </RiskBanner>
    );
  }

  return (
    <RiskBanner kinds={[]} tone="info">
      <div className="stack-sm">
        <strong>FastJob analyse vos formations</strong>
        <span className="small muted">
          FastJob a repéré {formations.length} formation
          {formations.length > 1 ? "s" : ""} et cherche leur programme officiel
          en ligne pour en extraire les compétences apprises. C'est en cours, en
          arrière-plan{skillsAdded > 0 ? ` (${skillsAdded} déjà ajoutées)` : ""}.
        </span>
      </div>
    </RiskBanner>
  );
}
