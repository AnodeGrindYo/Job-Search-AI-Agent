import { useState } from "react";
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
  soft_skills: "Compétences relationnelles (soft skills)",
  sectors: "Secteurs visés",
  skills: "Compétences techniques",
  experiences: "Expériences détaillées",
  education: "Formation",
  languages: "Langues",
};

/** Profile completeness: detected gaps + diploma-based skill enrichment. */
export function SkillInsightsPanel() {
  const { notify } = useToast();
  const gapsQuery = useQuery(() => profileApi.skillGaps(), []);
  const [confirmOpen, setConfirmOpen] = useState(false);

  const research = useAction(
    (confirm: boolean) =>
      profileApi.researchDiplomas({ dry_run: !confirm, confirm }),
    {
      onSuccess: (result, ) => {
        setConfirmOpen(false);
        const record = asRecord(result);
        notify(
          record.dry_run === true
            ? "Simulation effectuée — aucune recherche réseau lancée."
            : "Recherche lancée : vos compétences seront enrichies.",
          "success",
        );
      },
    },
  );

  const gaps = asArray<string>(asRecord(gapsQuery.data).skill_gaps);

  return (
    <div className="grid-2">
      <Card title="Ce qui manque à votre profil">
        <AsyncView
          loading={gapsQuery.loading}
          error={gapsQuery.error}
          data={gapsQuery.data}
          onRetry={gapsQuery.refetch}
          isEmpty={() => gaps.length === 0}
          emptyTitle="Votre profil est complet 🎉"
          emptyHint="FastJob ne détecte aucune zone floue."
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

      <Card title="Enrichir depuis vos diplômes">
        <div className="stack">
          <p className="small muted">
            FastJob recherche ce que vos formations impliquent comme compétences
            pour ne manquer aucun mot-clé utile dans vos candidatures.
          </p>
          <RiskBanner kinds={["network", "llm"]}>
            Le mode réel effectue des recherches web puis une extraction par IA
            locale. La simulation ne lance rien.
          </RiskBanner>
          {research.error && (
            <p className="small text-danger">{research.error.message}</p>
          )}
          <div className="row-wrap">
            <Button
              variant="outline"
              busy={research.pending && !confirmOpen}
              onClick={() => void research.run(false)}
            >
              Simuler (dry-run)
            </Button>
            <Button onClick={() => setConfirmOpen(true)}>
              Lancer la recherche réelle…
            </Button>
          </div>
          {research.result && (
            <details>
              <summary className="small">Détail du dernier résultat</summary>
              <pre className="mono prewrap small" style={{ maxHeight: 240, overflow: "auto" }}>
                {JSON.stringify(research.result, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </Card>

      {confirmOpen && (
        <ConfirmDialog
          title="Lancer la recherche réelle ?"
          confirmLabel="Lancer la recherche"
          pending={research.pending}
          onConfirm={() => void research.run(true)}
          onCancel={() => setConfirmOpen(false)}
        >
          <div className="stack-sm">
            <RiskBanner kinds={["network", "llm"]}>
              Cette action accède à internet pour rechercher vos diplômes, puis
              utilise le modèle local pour en extraire des compétences.
            </RiskBanner>
            <p className="small">
              Les compétences trouvées seront ajoutées à votre profil. Vous
              pourrez les corriger ensuite.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </div>
  );
}
