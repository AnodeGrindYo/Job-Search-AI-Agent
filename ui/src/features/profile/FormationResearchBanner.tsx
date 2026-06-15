import { useMemo } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { Button } from "../../components/ui/Button";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { asArray, asNumber, asRecord, asString, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";

/** Diploma/degree names declared in the profile's education entries. */
export function detectFormations(profile: Record<string, unknown>): string[] {
  return asArray<Record<string, unknown>>(profile.education_entries)
    .map((entry) =>
      asString(entry.degree ?? entry.title ?? entry.name ?? entry.label).trim(),
    )
    .filter(Boolean);
}

interface FormationResearchBannerProps {
  profile: Record<string, unknown> | null | undefined;
  onResearched?: () => void;
}

/**
 * When the profile declares formations, FastJob can look up their official
 * curriculum online and extract the skills they teach — work the user would
 * otherwise have to do by hand. The action is a real web + local-model lookup,
 * so it runs only on an explicit click (consent).
 */
export function FormationResearchBanner({
  profile,
  onResearched,
}: FormationResearchBannerProps) {
  const { notify } = useToast();
  const { me } = useAuth();
  const formations = useMemo(
    () => (profile ? detectFormations(profile) : []),
    [profile],
  );

  const research = useAction(
    () => profileApi.researchDiplomas({ dry_run: false, confirm: true }),
    {
      onSuccess: () => {
        notify("Formations analysées.", "success");
        onResearched?.();
      },
    },
  );

  // Never surface on a profile the user has not yet established (stale/dev data).
  if (me?.onboarding_complete === false || formations.length === 0) {
    return null;
  }

  const result = research.result ? asRecord(unwrap(research.result)) : null;
  const done = result !== null;
  const skillsAdded = asNumber(result?.skills_added) ?? 0;
  const processed = asNumber(result?.diplomas_processed) ?? 0;

  return (
    <RiskBanner kinds={[]} tone="info">
      <div className="stack-sm">
        <strong>FastJob peut analyser vos formations</strong>
        <span className="small muted">
          FastJob a repéré {formations.length} formation
          {formations.length > 1 ? "s" : ""}. Il peut chercher leur programme
          officiel en ligne pour en extraire automatiquement les compétences
          apprises, sans que vous ayez à les lister.
        </span>
        {research.error && (
          <span className="small text-danger">{research.error.message}</span>
        )}
        {done && (
          <span className="small">
            {processed} formation{processed > 1 ? "s" : ""} analysée
            {processed > 1 ? "s" : ""}, {skillsAdded} compétence
            {skillsAdded > 1 ? "s" : ""} ajoutée{skillsAdded > 1 ? "s" : ""}.
          </span>
        )}
        <div>
          <Button
            size="sm"
            busy={research.pending}
            disabled={done}
            onClick={() => void research.run()}
          >
            {done ? "Formations analysées" : "Analyser mes formations"}
          </Button>
        </div>
      </div>
    </RiskBanner>
  );
}
