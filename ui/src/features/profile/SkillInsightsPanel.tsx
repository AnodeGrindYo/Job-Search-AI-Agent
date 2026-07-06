import { useState } from "react";
import { Link } from "react-router-dom";
import { profileApi } from "../../api/endpoints/profile";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asRecord } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

const GAP_LABELS: Record<string, string> = {
  soft_skills: "Competences relationnelles",
  sectors: "Secteurs vises",
  skills: "Competences",
  technical_skills: "Competences",
  experiences: "Experiences detaillees",
  education: "Formation",
  languages: "Langues",
};

/** Profile completeness and optional diploma-based enrichment. */
export function SkillInsightsPanel() {
  const { notify } = useToast();
  const profileQuery = useQuery(() => profileApi.get(), [], {
    cacheKey: "profile.current",
  });
  const profile = asRecord(profileQuery.data);
  const hasProfileSignal =
    Boolean(profile.first_name) ||
    Boolean(profile.last_name) ||
    asArray(profile.skills_required).length > 0 ||
    asArray(profile.skills_nice_to_have).length > 0 ||
    asArray(profile.onsite_zones).length > 0 ||
    Boolean(profile.portfolio_url) ||
    Boolean(profile.linkedin_url);

  const gapsQuery = useQuery(() => profileApi.skillGaps(), [], {
    enabled: Boolean(profileQuery.data) && hasProfileSignal,
    cacheKey: "profile.skill-gaps",
  });
  const [confirmOpen, setConfirmOpen] = useState(false);

  const research = useAction(
    (confirm: boolean) =>
      profileApi.researchDiplomas({ dry_run: !confirm, confirm }),
    {
      onSuccess: (result) => {
        setConfirmOpen(false);
        const record = asRecord(result);
        notify(
          record.dry_run === true
            ? "Preparation verifiee. Aucune recherche externe lancee."
            : "Recherche lancee : FastJob enrichira votre profil.",
          "success",
        );
      },
    },
  );

  const gaps = asArray<string>(asRecord(gapsQuery.data).skill_gaps);

  if (profileQuery.error) {
    return (
      <AsyncView
        loading={false}
        error={profileQuery.error}
        data={profileQuery.data}
        onRetry={profileQuery.refetch}
      >
        {() => null}
      </AsyncView>
    );
  }

  if (!hasProfileSignal) {
    return (
      <Card title="Analyse du profil">
        <div className="stack">
          <p className="muted">
            FastJob n'a pas encore assez d'informations pour analyser votre
            profil. Le plus rapide est de fournir votre CV; l'agent en tirera
            les competences, experiences, contraintes et pistes de recherche.
          </p>
          <div className="row-wrap">
            <Link to="/cv?tab=import" className="btn">
              Importer mon CV
            </Link>
            <Link to="/profile" className="btn btn--outline">
              Completer mes preferences
            </Link>
          </div>
        </div>
      </Card>
    );
  }

  return (
    <div className="grid-2">
      <Card title="Points a completer">
        <AsyncView
          loading={gapsQuery.loading}
          error={gapsQuery.error}
          data={gapsQuery.data}
          onRetry={gapsQuery.refetch}
          isEmpty={() => gaps.length === 0}
          emptyTitle="Profil exploitable"
          emptyHint="FastJob ne detecte pas de zone bloquante a ce stade."
        >
          {() => (
            <ul className="stack-sm" style={{ margin: 0, paddingLeft: 18 }}>
              {gaps.map((gap) => (
                <li key={gap}>
                  <Badge tone="warn">{GAP_LABELS[gap] ?? gap}</Badge>
                </li>
              ))}
            </ul>
          )}
        </AsyncView>
      </Card>

      <Card title="Formations et competences implicites">
        <div className="stack">
          <p className="small muted">
            Si vous avez renseigne des formations, FastJob peut rechercher les
            programmes associes pour recuperer des competences utiles dans vos
            candidatures.
          </p>
          <RiskBanner kinds={["network", "llm"]}>
            Cette action utilise internet et un modele d'analyse. Elle ne se
            lance qu'apres votre confirmation.
          </RiskBanner>
          {research.error && (
            <p className="small text-danger">{research.error.message}</p>
          )}
          <div className="row-wrap">
            <Button variant="outline" onClick={() => void research.run(false)}>
              Verifier sans lancer
            </Button>
            <Button onClick={() => setConfirmOpen(true)}>
              Enrichir depuis mes formations
            </Button>
          </div>
        </div>
      </Card>

      {confirmOpen && (
        <ConfirmDialog
          title="Enrichir depuis vos formations ?"
          confirmLabel="Lancer l'enrichissement"
          pending={research.pending}
          onConfirm={() => void research.run(true)}
          onCancel={() => setConfirmOpen(false)}
        >
          <div className="stack-sm">
            <RiskBanner kinds={["network", "llm"]}>
              FastJob recherchera les programmes de formation disponibles puis
              ajoutera les competences detectees a votre profil.
            </RiskBanner>
            <p className="small">
              Vous pourrez relire et corriger les elements ajoutes.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </div>
  );
}
