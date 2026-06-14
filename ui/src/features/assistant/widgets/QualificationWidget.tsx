import { qualificationApi } from "../../../api/endpoints/qualification";
import { AsyncView } from "../../../components/ui/AsyncView";
import { Button } from "../../../components/ui/Button";
import { StatCard } from "../../../components/ui/StatCard";
import { useAction } from "../../../hooks/useAction";
import { useQuery } from "../../../hooks/useQuery";
import { asNumber, asRecord, formatNumber } from "../../../lib/format";
import { useToast } from "../../../state/ToastContext";
import { WidgetShell } from "./WidgetShell";

/** Qualification counters + a one-tap "qualify now" (dry-run) action. */
export function QualificationWidget() {
  const { notify } = useToast();
  const query = useQuery(() => qualificationApi.summary(), []);
  const summary = asRecord(query.data);

  const run = useAction(() => qualificationApi.run({ dry_run: false }), {
    onSuccess: () => {
      notify("Tri des offres terminé ", "success");
      query.refetch();
    },
  });

  return (
    <WidgetShell
      title="Tri des offres"
      icon="qualification"
      to="/qualification"
      actions={
        <Button size="sm" busy={run.pending} onClick={() => void run.run()}>
          Qualifier
        </Button>
      }
    >
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {() => (
          <div className="grid-cards">
            <StatCard label="À trier" value={formatNumber(asNumber(summary.discovered) ?? 0)} />
            <StatCard label="Compatibles" value={formatNumber(asNumber(summary.qualified) ?? 0)} />
            <StatCard label="Écartées" value={formatNumber(asNumber(summary.rejected) ?? 0)} />
          </div>
        )}
      </AsyncView>
    </WidgetShell>
  );
}
