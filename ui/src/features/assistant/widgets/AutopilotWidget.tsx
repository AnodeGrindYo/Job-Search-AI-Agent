import { Link } from "react-router-dom";
import { profileApi } from "../../../api/endpoints/profile";
import { workflowApi } from "../../../api/endpoints/workflow";
import { AsyncView } from "../../../components/ui/AsyncView";
import { StatusBadge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { useAction } from "../../../hooks/useAction";
import { useQuery } from "../../../hooks/useQuery";
import { useRealtimeEffect } from "../../../state/RealtimeContext";
import { asArray, asString, unwrap } from "../../../lib/format";
import { useToast } from "../../../state/ToastContext";
import { ActivityFeed } from "../../autopilot/ActivityFeed";
import { WidgetShell } from "./WidgetShell";

function hasUsableMission(payload: unknown): boolean {
  const profile = unwrap(payload);
  const remoteLevel = asString(profile.remote_level, "");
  const meaningfulRemoteLevel =
    remoteLevel && !["any", "indifferent", "none"].includes(remoteLevel);
  return (
    asArray(profile.skills_required).length > 0 ||
    asArray(profile.skills_optional).length > 0 ||
    asArray(profile.skills_nice_to_have).length > 0 ||
    asArray(profile.onsite_zones).length > 0 ||
    Boolean(asString(profile.target_title, "").trim()) ||
    Boolean(meaningfulRemoteLevel)
  );
}

/** Engine status + quick start/stop + live activity, in the conversation. */
export function AutopilotWidget() {
  const { notify } = useToast();
  const profile = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profile.data);
  const query = useQuery(() => workflowApi.status(), [missionReady], {
    enabled: missionReady,
    cacheKey: "assistant.workflow.status",
  });
  useRealtimeEffect(
    (event) => missionReady && event.channel === "workflow",
    () => query.refresh(),
  );

  const status = unwrap(query.data ?? {});
  const running = status.running === true || asString(status.state).includes("run");

  const start = useAction(
    () => workflowApi.start({ once: true, dry_run: false }),
    {
      onSuccess: () => {
        notify("Auto-pilote demarre.", "success");
        query.refresh();
      },
    },
  );
  const stop = useAction(() => workflowApi.stop(), {
    onSuccess: () => {
      notify("Arret demande.", "success");
      query.refresh();
    },
  });

  return (
    <WidgetShell
      title="Auto-pilote"
      icon="autopilot"
      to="/autopilot"
      actions={
        missionReady ? (
          running ? (
            <Button size="sm" variant="danger" busy={stop.pending} onClick={() => void stop.run()}>
              Arreter
            </Button>
          ) : (
            <Button size="sm" busy={start.pending} onClick={() => void start.run()}>
              Demarrer
            </Button>
          )
        ) : undefined
      }
    >
      {!profile.loading && !missionReady ? (
        <div className="stack-sm">
          <p className="small muted">
            Je peux lancer la prospection quand votre base est suffisante:
            poste vise, criteres importants, limites et CV de reference ou
            parcours reconstruit.
          </p>
          <Link className="btn btn--outline" to="/">
            Completer la mission
          </Link>
        </div>
      ) : (
        <div className="stack-sm">
          <AsyncView
            loading={profile.loading || query.loading}
            error={profile.error || query.error}
            data={query.data}
            onRetry={query.refetch}
          >
            {() => (
              <div className="row-wrap">
                <StatusBadge status={running ? "running" : status.stop_requested ? "stopping" : "idle"} />
                {asString(status.current_step, "") && (
                  <span className="small muted">Etape : {asString(status.current_step)}</span>
                )}
              </div>
            )}
          </AsyncView>
          <ActivityFeed max={8} />
        </div>
      )}
    </WidgetShell>
  );
}
