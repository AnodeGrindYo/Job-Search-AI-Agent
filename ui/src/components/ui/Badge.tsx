import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "brand" | "ok" | "warn" | "danger" | "info";

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: BadgeTone;
  children: ReactNode;
}) {
  const cls = tone === "neutral" ? "badge" : `badge badge--${tone}`;
  return <span className={cls}>{children}</span>;
}

/** Map common backend status strings to a badge tone. */
export function statusTone(status: unknown): BadgeTone {
  const value = String(status ?? "").toLowerCase();
  if (
    [
      "active",
      "qualified",
      "sent",
      "succeeded",
      "success",
      "completed",
      "done",
      "ok",
      "ready",
      "matched",
      "promoted",
      "interview",
      "offer",
      "accepted",
      "positive",
      "covered",
    ].includes(value)
  ) {
    return "ok";
  }
  if (
    ["pending", "draft", "running", "in_progress", "paused", "discovered", "queued", "pending_generation"].includes(
      value,
    )
  ) {
    return "warn";
  }
  if (["rejected", "failed", "error", "disabled", "blocked", "no_response", "excluded"].includes(value)) {
    return "danger";
  }
  if (["idle", "stopped", "skipped", "dry_run", "new"].includes(value)) {
    return "info";
  }
  return "neutral";
}

function statusLabel(status: unknown): string {
  const value = String(status ?? "").toLowerCase();
  const labels: Record<string, string> = {
    dry_run: "Preparation uniquement",
    in_progress: "En cours",
    no_response: "Sans reponse",
    pending_generation: "Preparation",
    succeeded: "Reussi",
    failed: "Echec",
    running: "En cours",
    stopped: "Arrete",
    skipped: "Ignore",
  };
  return labels[value] ?? (String(status ?? "-") || "-");
}

export function StatusBadge({ status }: { status: unknown }) {
  return <Badge tone={statusTone(status)}>{statusLabel(status)}</Badge>;
}
