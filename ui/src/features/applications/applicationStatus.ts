import { asString } from "../../lib/format";

/** Application pipeline statuses shown across the product. */
export const APPLICATION_STATUSES = [
  { id: "draft", label: "Brouillon" },
  { id: "ready", label: "Prête à vérifier" },
  { id: "sent", label: "Envoyée réelle" },
  { id: "followup", label: "Relancée" },
  { id: "response", label: "Réponse reçue" },
  { id: "interview", label: "Entretien" },
  { id: "offer", label: "Offre reçue" },
  { id: "rejected", label: "Refusée" },
  { id: "closed", label: "Clôturée" },
] as const;

export function statusLabel(status: unknown): string {
  const found = APPLICATION_STATUSES.find((item) => item.id === status);
  return found?.label ?? String(status ?? "-");
}

/**
 * Statuses that only exist once an application was really sent (or imported as
 * sent). Drafts and "ready" are deliberately excluded: the trust journal must
 * never claim a simulation or unsent draft as a real send.
 */
export const REAL_SENT_STATUS_IDS: readonly string[] = [
  "sent",
  "followup",
  "response",
  "interview",
  "offer",
  "rejected",
  "closed",
];

/**
 * True only when the row reflects a real send: a post-"ready" status AND a
 * concrete send timestamp. Conservative on purpose — better to under-claim a
 * send than to show something as sent without proof.
 */
export function isRealSend(row: Record<string, unknown>): boolean {
  const status = asString(row.status, "");
  const appliedAt = asString(row.applied_at ?? row.application_date, "");
  return REAL_SENT_STATUS_IDS.includes(status) && appliedAt.trim() !== "";
}

/**
 * Detects leftover placeholders in a letter/message body (e.g. "[Your Name]",
 * "{{var}}", "A_COMPLETER"). A sent application that still matches is shown as
 * incomplete, never as a clean send.
 */
export function hasPlaceholder(text: unknown): boolean {
  const value = asString(text, "");
  return /\{\{|\}\}|\bTODO\b|\bA_COMPLETER\b|\[.+?\]/i.test(value);
}

/** True when a row was really sent but still carries placeholder content. */
export function isIncompleteSend(row: Record<string, unknown>): boolean {
  return (
    isRealSend(row) &&
    (hasPlaceholder(row.cover_letter_body) || hasPlaceholder(row.message_version))
  );
}
