import type { IconName } from "../../components/ui/Icon";
import type { WsEvent } from "../../api/types";
import { asRecord, asString } from "../../lib/format";

export interface ActivityLine {
  icon: IconName;
  text: string;
}

/** Readable label + icon for each backend WebSocket event type. */
const EVENT_LABELS: Record<string, { icon: IconName; label: string }> = {
  "cycle.started": { icon: "refresh", label: "Nouveau cycle démarré" },
  "cycle.completed": { icon: "check", label: "Cycle terminé" },
  "step.started": { icon: "play", label: "Étape lancée" },
  "step.completed": { icon: "check", label: "Étape terminée" },
  "step.failed": { icon: "warning", label: "Étape en échec" },
  "source.discovered": { icon: "sources", label: "Source découverte" },
  "source.crawled": { icon: "sources", label: "Source explorée" },
  "opening.found": { icon: "openings", label: "Offre trouvée" },
  "company.discovered": { icon: "companies", label: "Entreprise découverte" },
  "llm.call.started": { icon: "agent", label: "IA en cours" },
  "llm.call.completed": { icon: "agent", label: "IA terminée" },
  "intelligence.built": { icon: "search", label: "Analyse entreprise construite" },
  "letter.generated": { icon: "cv", label: "Lettre générée" },
  "opening.qualified": { icon: "qualification", label: "Offre qualifiée" },
  "cv.generated": { icon: "cv", label: "CV généré" },
  "application.generated": { icon: "applications", label: "Candidature préparée" },
  "application.sent": { icon: "send", label: "Candidature envoyée" },
  "application.response": { icon: "applications", label: "Réponse reçue" },
  "followup.sent": { icon: "send", label: "Relance envoyée" },
  "form.filled": { icon: "forms", label: "Formulaire rempli" },
  "form.fill.failed": { icon: "warning", label: "Échec de remplissage" },
  "interview.scheduled": { icon: "interviews", label: "Entretien planifié" },
  "interview.simulation.started": { icon: "interviews", label: "Simulation démarrée" },
  "interview.feedback.ready": { icon: "interviews", label: "Bilan d'entretien prêt" },
  "learning.feedback.recorded": { icon: "learning", label: "Retour enregistré" },
  "learning.form.learned": { icon: "forms", label: "Nouveau formulaire appris" },
  "application.updated": { icon: "check", label: "Candidature mise à jour" },
  "priority.changed": { icon: "bolt", label: "Priorité modifiée" },
  "game.state.changed": { icon: "refresh", label: "État mis à jour" },
  "game.scan.started": { icon: "search", label: "Recherche démarrée" },
  "game.scan.completed": { icon: "search", label: "Recherche terminée" },
  "game.opportunity.found": { icon: "openings", label: "Opportunité trouvée" },
  "game.draft.created": { icon: "cv", label: "Brouillon créé" },
  "game.application.status_changed": { icon: "applications", label: "Statut candidature changé" },
  "game.machine.degraded": { icon: "warning", label: "Moteur dégradé" },
};

/** Extract a meaningful detail string from an event payload. */
function eventDetail(event: WsEvent): string {
  const data = asRecord(event.data);
  for (const key of [
    "title",
    "name",
    "company_name",
    "company",
    "opening_title",
    "source_name",
    "domain",
    "step_name",
    "step",
    "status",
    "message",
    "model",
  ]) {
    const value = data[key];
    if (typeof value === "string" && value.trim()) {
      return value;
    }
    if (typeof value === "number") {
      return String(value);
    }
  }
  return "";
}

/** Turn a raw WS event into a readable activity line, or null to skip it. */
export function formatActivity(event: WsEvent): ActivityLine | null {
  const mapped = EVENT_LABELS[event.type];
  if (!mapped) {
    return null;
  }
  const detail = eventDetail(event);
  return {
    icon: mapped.icon,
    text: detail ? `${mapped.label} — ${detail}` : mapped.label,
  };
}

export function eventChannelLabel(event: WsEvent): string {
  return asString(event.channel, "système");
}
