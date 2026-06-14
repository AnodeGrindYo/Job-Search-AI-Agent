import type { ReactNode } from "react";
import { OverviewWidget } from "./widgets/OverviewWidget";
import { OpeningsWidget } from "./widgets/OpeningsWidget";
import { QualificationWidget } from "./widgets/QualificationWidget";
import { ApplicationsWidget } from "./widgets/ApplicationsWidget";
import { CompaniesWidget } from "./widgets/CompaniesWidget";
import { AutopilotWidget } from "./widgets/AutopilotWidget";
import { AnalyticsWidget } from "./widgets/AnalyticsWidget";
import { InterviewsWidget } from "./widgets/InterviewsWidget";
import { LinkWidget } from "./widgets/LinkWidget";

export interface IntentResult {
  reply: string;
  widget?: ReactNode;
  suggestions?: string[];
}

interface Intent {
  id: string;
  keywords: string[];
  build: () => IntentResult;
}

const FOLLOW_UPS = [
  "Mes offres compatibles",
  "Où en sont mes candidatures ?",
  "Lance l'auto-pilote",
  "Construire mon CV",
  "Mes statistiques",
];

const INTENTS: Intent[] = [
  {
    id: "overview",
    keywords: [
      "vue d'ensemble", "vue d ensemble", "resume", "ou j en suis", "ou en suis",
      "tableau de bord", "dashboard", "bilan", "synthese", "global", "recap",
    ],
    build: () => ({
      reply: "Voici votre vue d'ensemble.",
      widget: <OverviewWidget />,
      suggestions: FOLLOW_UPS,
    }),
  },
  {
    id: "openings",
    keywords: ["offre", "offres", "job", "jobs", "poste", "postes", "opportunit", "annonce"],
    build: () => ({
      reply: "Voici vos meilleures offres compatibles.",
      widget: <OpeningsWidget />,
      suggestions: ["Trier les offres", "Où en sont mes candidatures ?", "Mes statistiques"],
    }),
  },
  {
    id: "qualification",
    keywords: ["trier", "tri ", "qualifi", "compatible", "matching", "pertinen", "filtrer les offres"],
    build: () => ({
      reply: "Voici l'état du tri de vos offres. Vous pouvez relancer la qualification.",
      widget: <QualificationWidget />,
      suggestions: ["Mes offres compatibles", "Lance l'auto-pilote"],
    }),
  },
  {
    id: "applications",
    keywords: ["candidatur", "postul", "pipeline", "relance", "mes envois", "ou en sont"],
    build: () => ({
      reply: "Voici vos candidatures récentes.",
      widget: <ApplicationsWidget />,
      suggestions: ["Mes entretiens", "Mes statistiques", "Lance l'auto-pilote"],
    }),
  },
  {
    id: "companies",
    keywords: ["entreprise", "entreprises", "boite", "societe", "société", "employeur", "crm"],
    build: () => ({
      reply: "Voici vos entreprises prioritaires.",
      widget: <CompaniesWidget />,
      suggestions: ["Mes offres compatibles", "Mes candidatures"],
    }),
  },
  {
    id: "autopilot",
    keywords: [
      "auto-pilote", "autopilote", "pilote", "scan", "scanne", "lance", "lancer", "demarre",
      "demarrer", "candidate pour moi", "automatis", "moteur", "postule pour moi", "go",
    ],
    build: () => ({
      reply: "Voici l'auto-pilote. Démarrez-le pour collecter, trier et préparer vos candidatures.",
      widget: <AutopilotWidget />,
      suggestions: ["Où en sont mes candidatures ?", "Mes statistiques"],
    }),
  },
  {
    id: "analytics",
    keywords: ["statistique", "stats", "performance", "taux", "analytics", "conversion", "chiffre", "entonnoir", "funnel"],
    build: () => ({
      reply: "Voici votre entonnoir de conversion.",
      widget: <AnalyticsWidget />,
      suggestions: ["Mes candidatures", "Mes offres compatibles"],
    }),
  },
  {
    id: "interviews",
    keywords: ["entretien", "interview", "simulation", "entrainement", "entraînement", "negociation", "salaire"],
    build: () => ({
      reply: "Voici vos entretiens à venir. Ouvrez-en un pour vous entraîner avec le coach IA.",
      widget: <InterviewsWidget />,
      suggestions: ["Mes candidatures", "Mes statistiques"],
    }),
  },
  {
    id: "cv",
    keywords: ["cv", "curriculum", "lettre", "document de candidature"],
    build: () => ({
      reply: "Comment voulez-vous travailler votre CV ?",
      widget: (
        <LinkWidget
          title="Votre CV"
          icon="cv"
          actions={[
            { to: "/cv?tab=import", label: "Importer un CV", description: "Déposez un fichier, l'agent s'occupe du reste" },
            { to: "/cv?tab=chat", label: "Construire avec l'IA", description: "Bâtir votre CV en discutant" },
            { to: "/cv", label: "Éditer à la main", description: "Le formulaire complet" },
          ]}
        />
      ),
      suggestions: ["Mes offres compatibles", "Mon profil"],
    }),
  },
  {
    id: "profile",
    keywords: ["profil", "preference", "préférence", "competence", "compétence", "ciblage", "github"],
    build: () => ({
      reply: "Voici l'accès à votre profil et vos préférences de recherche.",
      widget: (
        <LinkWidget
          title="Profil & préférences"
          icon="profile"
          actions={[
            { to: "/profile", label: "Préférences de recherche" },
            { to: "/profile", label: "GitHub", description: "Prouver vos compétences par le code" },
            { to: "/cv", label: "Mon CV" },
          ]}
        />
      ),
      suggestions: ["Construire mon CV", "Mes offres compatibles"],
    }),
  },
  {
    id: "sources",
    keywords: ["source", "sources", "job board", "decouverte", "découverte", "crawl"],
    build: () => ({
      reply: "Voici l'accès aux sources d'offres et à la découverte.",
      widget: (
        <LinkWidget
          title="Sources & découverte"
          icon="sources"
          actions={[
            { to: "/sources", label: "Catalogue des sources" },
            { to: "/discovery", label: "Découvrir de nouvelles sources" },
          ]}
        />
      ),
      suggestions: ["Lance l'auto-pilote", "Mes offres compatibles"],
    }),
  },
];

function normalize(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "");
}

function helpResult(): IntentResult {
  return {
    reply:
      "Je suis votre assistant FastJob. Dites-moi ce que vous voulez faire — " +
      "voir vos offres, vos candidatures, lancer l'auto-pilote, construire votre CV, " +
      "préparer un entretien… Tout reste aussi accessible dans le menu.",
    suggestions: FOLLOW_UPS,
  };
}

/** Map a free-text message to the best-matching intent (client-side routing). */
export function routeIntent(text: string): IntentResult {
  const normalized = normalize(text);
  if (!normalized.trim()) {
    return helpResult();
  }

  if (/(bonjour|salut|hello|hi|aide|help|que peux|quoi faire|comment ca marche|menu)/.test(normalized)) {
    return helpResult();
  }

  if (normalized.includes("confier") || normalized.includes("recherche")) {
    const autopilot = INTENTS.find((intent) => intent.id === "autopilot");
    if (autopilot) {
      return autopilot.build();
    }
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
      "Je n'ai pas tout saisi. Voici ce que je peux afficher — ou utilisez le menu pour aller plus loin.",
    suggestions: FOLLOW_UPS,
  };
}
