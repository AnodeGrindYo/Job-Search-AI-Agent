import type { WsEvent } from "../../api/types";
import { asRecord, asString } from "../../lib/format";

interface ActivityLine {
  icon: string;
  text: string;
}

/** Human-readable label + icon for each backend WebSocket event type. */
const EVENT_LABELS: Record<string, { icon: string; label: string }> = {
  "cycle.started": { icon: "🔄", label: "Nouveau cycle démarré" },
  "cycle.completed": { icon: "✅", label: "Cycle terminé" },
  "step.started": { icon: "▶️", label: "Étape lancée" },
  "step.completed": { icon: "☑️", label: "Étape terminée" },
  "step.failed": { icon: "⚠️", label: "Étape en échec" },
  "source.discovered": { icon: "🌐", label: "Source découverte" },
  "source.crawled": { icon: "🕷️", label: "Source explorée" },
  "opening.found": { icon: "💼", label: "Offre trouvée" },
  "company.discovered": { icon: "🏢", label: "Entreprise découverte" },
  "llm.call.started": { icon: "🧠", label: "IA en cours…" },
  "llm.call.completed": { icon: "🧠", label: "IA terminée" },
  "intelligence.built": { icon: "🔎", label: "Analyse entreprise construite" },
  "letter.generated": { icon: "✍️", label: "Lettre générée" },
  "opening.qualified": { icon: "🎯", label: "Offre qualifiée" },
  "cv.generated": { icon: "📄", label: "CV généré" },
  "application.generated": { icon: "🗂️", label: "Candidature préparée" },
  "application.sent": { icon: "📨", label: "Candidature envoyée" },
  "application.response": { icon: "📬", label: "Réponse reçue" },
  "followup.sent": { icon: "⏰", label: "Relance envoyée" },
  "form.filled": { icon: "📋", label: "Formulaire rempli" },
  "form.fill.failed": { icon: "⚠️", label: "Échec de remplissage" },
  "interview.scheduled": { icon: "🎤", label: "Entretien planifié" },
  "interview.simulation.started": { icon: "🎬", label: "Simulation démarrée" },
  "interview.feedback.ready": { icon: "📋", label: "Bilan d'entretien prêt" },
  "learning.feedback.recorded": { icon: "📈", label: "Retour enregistré" },
  "learning.form.learned": { icon: "🧩", label: "Nouveau formulaire appris" },
  "application.updated": { icon: "✏️", label: "Candidature mise à jour" },
  "priority.changed": { icon: "🔝", label: "Priorité modifiée" },
  "game.state.changed": { icon: "🔁", label: "État mis à jour" },
  "game.scan.started": { icon: "📡", label: "Scan démarré" },
  "game.scan.completed": { icon: "📡", label: "Scan terminé" },
  "game.opportunity.found": { icon: "💡", label: "Opportunité trouvée" },
  "game.draft.created": { icon: "🛠️", label: "Brouillon créé" },
  "game.application.status_changed": { icon: "🔔", label: "Statut candidature changé" },
  "game.machine.degraded": { icon: "🩺", label: "Moteur dégradé" },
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
