import type { AssistantWidget } from "../../api/types";

export interface IntentResult {
  reply: string;
  widgets?: AssistantWidget[];
  suggestions?: string[];
  matched: boolean;
}

interface Intent {
  id: string;
  keywords: string[];
  build: () => IntentResult;
}

const FOLLOW_UPS = [
  "Mes offres compatibles",
  "Ou en sont mes candidatures ?",
  "Lance l'auto-pilote",
  "Construire mon CV",
  "Mes statistiques",
];

const linkWidget = (
  title: string,
  icon: string,
  actions: Array<{ to: string; label: string; description?: string }>,
): AssistantWidget => ({
  type: "links",
  title,
  icon,
  actions,
});

const INTENTS: Intent[] = [
  {
    id: "overview",
    keywords: [
      "vue d'ensemble", "vue d ensemble", "resume", "ou j en suis", "ou en suis",
      "tableau de bord", "dashboard", "bilan", "synthese", "global", "recap",
    ],
    build: () => ({
      reply: "Voici votre vue d'ensemble.",
      widgets: [{ type: "overview" }],
      suggestions: FOLLOW_UPS,
      matched: true,
    }),
  },
  {
    id: "openings",
    keywords: ["offre", "offres", "job", "jobs", "poste", "postes", "opportunit", "annonce"],
    build: () => ({
      reply: "Voici vos offres compatibles.",
      widgets: [{ type: "openings" }],
      suggestions: ["Trier les offres", "Ou en sont mes candidatures ?", "Mes statistiques"],
      matched: true,
    }),
  },
  {
    id: "qualification",
    keywords: ["trier", "tri ", "qualifi", "compatible", "matching", "pertinen", "filtrer les offres"],
    build: () => ({
      reply: "Voici l'etat du tri de vos offres.",
      widgets: [
        linkWidget("Tri des offres", "qualification", [
          { to: "/qualification", label: "Ouvrir le tri des offres" },
          { to: "/autopilot", label: "Lancer la mission agent" },
        ]),
      ],
      suggestions: ["Mes offres compatibles", "Lance l'auto-pilote"],
      matched: true,
    }),
  },
  {
    id: "applications",
    keywords: ["candidatur", "postul", "pipeline", "relance", "mes envois", "ou en sont"],
    build: () => ({
      reply: "Voici vos candidatures recentes.",
      widgets: [{ type: "applications" }],
      suggestions: ["Mes statistiques", "Lance l'auto-pilote"],
      matched: true,
    }),
  },
  {
    id: "companies",
    keywords: ["entreprise", "entreprises", "boite", "societe", "employeur", "crm"],
    build: () => ({
      reply: "Voici vos entreprises prioritaires.",
      widgets: [
        linkWidget("Entreprises", "companies", [
          { to: "/companies", label: "Voir les entreprises" },
          { to: "/autopilot", label: "Trouver de nouvelles entreprises" },
        ]),
      ],
      suggestions: ["Mes offres compatibles", "Mes candidatures"],
      matched: true,
    }),
  },
  {
    id: "autopilot",
    keywords: [
      "auto-pilote", "autopilote", "pilote", "scan", "scanne", "lance", "lancer", "demarre",
      "demarrer", "candidate pour moi", "automatis", "moteur", "postule pour moi", "go",
    ],
    build: () => ({
      reply: "Voici l'auto-pilote. Il collecte, trie et prepare vos candidatures; aucun envoi reel ne part sans validation explicite.",
      widgets: [{ type: "autopilot" }],
      suggestions: ["Ou en sont mes candidatures ?", "Mes statistiques"],
      matched: true,
    }),
  },
  {
    id: "analytics",
    keywords: ["statistique", "stats", "performance", "taux", "analytics", "conversion", "chiffre", "entonnoir", "funnel"],
    build: () => ({
      reply: "Voici votre entonnoir de conversion.",
      widgets: [{ type: "analytics" }],
      suggestions: ["Mes candidatures", "Mes offres compatibles"],
      matched: true,
    }),
  },
  {
    id: "interviews",
    keywords: ["entretien", "interview", "simulation", "entrainement", "negociation", "salaire"],
    build: () => ({
      reply: "Voici vos entretiens et votre preparation.",
      widgets: [linkWidget("Entretiens", "interviews", [{ to: "/interviews", label: "Voir mes entretiens" }])],
      suggestions: ["Mes candidatures", "Mes statistiques"],
      matched: true,
    }),
  },
  {
    id: "cv",
    keywords: ["cv", "curriculum", "lettre", "document de candidature"],
    build: () => ({
      reply: "On construit votre base de candidature directement ici.",
      widgets: [{ type: "cv_start", status: "build" }],
      suggestions: ["Mes offres compatibles", "Mon profil"],
      matched: true,
    }),
  },
  {
    id: "profile",
    keywords: ["profil", "preference", "competence", "ciblage"],
    build: () => ({
      reply: "Voici votre profil et vos preferences de recherche.",
      widgets: [
        linkWidget("Profil & preferences", "profile", [
          { to: "/profile", label: "Preferences de recherche" },
          { to: "/cv", label: "Mon CV" },
        ]),
      ],
      suggestions: ["Construire mon CV", "Mes offres compatibles"],
      matched: true,
    }),
  },
  {
    id: "sources",
    keywords: ["source", "sources", "job board", "decouverte", "crawl"],
    build: () => ({
      reply: "Voici les sources d'offres et la decouverte.",
      widgets: [
        linkWidget("Sources & decouverte", "sources", [
          { to: "/sources", label: "Catalogue des sources" },
          { to: "/discovery", label: "Decouvrir de nouvelles sources" },
        ]),
      ],
      suggestions: ["Lance l'auto-pilote", "Mes offres compatibles"],
      matched: true,
    }),
  },
];

function normalize(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function helpResult(): IntentResult {
  return {
    reply:
      "Dites-moi ce que vous voulez deleguer: construire votre CV, trouver des offres, preparer des candidatures, lancer l'auto-pilote ou suivre les resultats.",
    suggestions: FOLLOW_UPS,
    matched: true,
  };
}

export function routeIntent(text: string): IntentResult {
  const normalized = normalize(text);
  if (!normalized.trim()) {
    return helpResult();
  }

  if (/(bonjour|salut|hello|hi|aide|help|que peux|quoi faire|comment ca marche|menu)/.test(normalized)) {
    return helpResult();
  }

  let best: { intent: Intent; score: number } | null = null;
  for (const intent of INTENTS) {
    let score = 0;
    for (const keyword of intent.keywords) {
      if (normalized.includes(normalize(keyword))) {
        score += keyword.length;
      }
    }
    if (score > 0 && (best === null || score > best.score)) {
      best = { intent, score };
    }
  }

  if (best) {
    return best.intent.build();
  }

  return {
    reply:
      "Je n'ai pas tout saisi. Je peux vous aider a construire le CV, chercher des offres, preparer des candidatures, lancer l'auto-pilote ou suivre les resultats.",
    suggestions: FOLLOW_UPS,
    matched: false,
  };
}
