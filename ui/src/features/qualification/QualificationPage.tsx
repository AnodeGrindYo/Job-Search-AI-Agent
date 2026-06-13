import { useState } from "react";
import { qualificationApi } from "../../api/endpoints/qualification";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button } from "../../components/ui/Button";
import { CheckboxField } from "../../components/ui/Field";
import { StatCard } from "../../components/ui/StatCard";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, formatPercent } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { QualificationColumn } from "./QualificationColumn";

/** Triage board: queue / matched / rejected columns + qualification engine. */
export function QualificationPage() {
  const { notify } = useToast();
  const [dryRun, setDryRun] = useState(false);
  const [boardVersion, setBoardVersion] = useState(0);

  const summaryQuery = useQuery(() => qualificationApi.summary(), [boardVersion]);
  const statsQuery = useQuery(() => qualificationApi.stats(), [boardVersion]);

  const run = useAction(() => qualificationApi.run({ dry_run: dryRun }), {
    onSuccess: () => {
      notify(
        dryRun
          ? "Simulation de tri effectuée (aucune modification)."
          : "Tri des offres terminé ✓",
        "success",
      );
      setBoardVersion((version) => version + 1);
    },
  });

  const summary = asRecord(summaryQuery.data);
  const stats = asRecord(statsQuery.data);
  const rates = asRecord(stats.rates);
  const profileConfigured = stats.profile_configured !== false;

  return (
    <>
      <PageHeader
        title="Tri des offres"
        subtitle="FastJob compare chaque offre à votre profil et garde les meilleures."
        actions={
          <div className="row-wrap">
            <CheckboxField
              label="Simulation (dry-run)"
              checked={dryRun}
              onChange={setDryRun}
            />
            <Button busy={run.pending} onClick={() => void run.run()}>
              🎯 Qualifier maintenant
            </Button>
          </div>
        }
      />
      {run.error && (
        <p className="small text-danger" role="alert">
          {run.error.message}
        </p>
      )}
      {!profileConfigured && (
        <div className="risk-banner" style={{ marginBottom: 16 }}>
          <span aria-hidden>⚠️</span>
          <span>
            Votre profil de recherche n'est pas configuré : le tri sera peu
            pertinent. Complétez d'abord vos préférences.
          </span>
        </div>
      )}
      <div className="stack">
        <div className="grid-cards">
          <StatCard
            label="Offres vues"
            value={asNumber(summary.total) ?? 0}
          />
          <StatCard
            label="À trier"
            value={asNumber(summary.discovered) ?? 0}
          />
          <StatCard
            label="Compatibles"
            value={asNumber(summary.qualified) ?? 0}
            hint={`Taux de match : ${formatPercent(rates.qualification_rate)}`}
          />
          <StatCard
            label="Écartées"
            value={asNumber(summary.rejected) ?? 0}
            hint={`Taux de rejet : ${formatPercent(rates.rejection_rate)}`}
          />
        </div>

        <div className="kanban">
          <QualificationColumn
            title="À trier"
            tone="warn"
            fetcher={(query) => qualificationApi.queue(query)}
            version={boardVersion}
            emptyHint="Aucune offre en attente : tout est trié."
          />
          <QualificationColumn
            title="Compatibles"
            tone="ok"
            fetcher={(query) => qualificationApi.matched(query)}
            version={boardVersion}
            emptyHint="Lancez la qualification pour identifier vos opportunités."
          />
          <QualificationColumn
            title="Écartées"
            tone="danger"
            fetcher={(query) => qualificationApi.rejected(query)}
            version={boardVersion}
            emptyHint="Aucune offre écartée."
          />
        </div>
      </div>
    </>
  );
}
