import { useQuery } from "../../hooks/useQuery";
import { workflowApi } from "../../api/endpoints/workflow";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { asString, unwrap } from "../../lib/format";

/** Live workflow engine indicator (idle / running / stopping) shown in the top bar. */
export function WorkflowStatusPill() {
  const { data, refresh } = useQuery(() => workflowApi.status(), [], {
    cacheKey: "workflow.status",
  });

  useRealtimeEffect(
    (event) => event.channel === "workflow",
    () => refresh(),
  );

  const status = data ? unwrap(data) : null;
  const rawState = status
    ? asString(
        status.state ??
          (status.stop_requested
            ? "stopping"
            : status.running
              ? "running"
              : "idle"),
        "idle",
      )
    : "…";
  const state = rawState.toLowerCase();
  const variant = state.includes("run")
    ? " live-pill--running"
    : state.includes("stop") || state.includes("paus")
      ? " live-pill--stopping"
      : "";
  const label = state.includes("run")
    ? "Moteur actif"
    : state.includes("paus")
      ? "En pause"
      : state.includes("stop")
        ? "Arrêt en cours"
        : state === "…"
          ? "…"
          : "Moteur au repos";

  return (
    <span className={`live-pill${variant}`} title={`Workflow : ${rawState}`}>
      <span className="live-pill__dot" />
      {label}
    </span>
  );
}
