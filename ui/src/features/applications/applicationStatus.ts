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
