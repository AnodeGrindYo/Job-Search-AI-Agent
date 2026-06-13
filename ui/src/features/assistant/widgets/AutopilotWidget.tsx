import { workflowApi } from "../../../api/endpoints/workflow";
import { AsyncView } from "../../../components/ui/AsyncView";
import { StatusBadge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { useAction } from "../../../hooks/useAction";
import { useQuery } from "../../../hooks/useQuery";
import { useRealtimeEffect } from "../../../state/RealtimeContext";
import { asString, unwrap } from "../../../lib/format";
import { useToast } from "../../../state/ToastContext";
import { ActivityFeed } from "../../autopilot/ActivityFeed";
import { WidgetShell } from "./WidgetShell";

/** Engine status + quick start/stop + live activity, in the conversation. */
export function AutopilotWidget() {
  const { notify } = useToast();
  const query = useQuery(() => workflowApi.status(), []);
  useRealtimeEffect(
    (event) => event.channel === "workflow",
    () => query.refresh(),
  );

  const status = unwrap(query.data ?? {});
  const running = status.running === true || asString(status.state).includes("run");

  const start = useAction(
    () => workflowApi.start({ once: true, dry_run: false }),
    {
      onSuccess: () => {
        notify("Auto-pilote démarré ", "success");
        query.refresh();
      },
    },
  );
  const stop = useAction(() => workflowApi.stop(), {
    onSuccess: () => {
      notify("Arrêt demandé.", "success");
      query.refresh();
    },
  });

  return (
    <WidgetShell
      title="Auto-pilote"
      icon="autopilot"
      to="/autopilot"
      actions={
        running ? (
          <Button size="sm" variant="danger" busy={stop.pending} onClick={() => void stop.run()}>
            Arrêter
          </Button>
        ) : (
          <Button size="sm" busy={start.pending} onClick={() => void start.run()}>
            Démarrer
          </Button>
        )
      }
    >
      <div className="stack-sm">
        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
        >
          {() => (
            <div className="row-wrap">
              <StatusBadge status={running ? "running" : status.stop_requested ? "stopping" : "idle"} />
              {asString(status.current_step, "") && (
                <span className="small muted">Étape : {asString(status.current_step)}</span>
              )}
            </div>
          )}
        </AsyncView>
        <ActivityFeed max={8} />
      </div>
    </WidgetShell>
  );
}
