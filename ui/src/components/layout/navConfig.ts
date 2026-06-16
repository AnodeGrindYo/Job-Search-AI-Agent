import type { IconName } from "../ui/Icon";

export type NavTier = "core" | "advanced";
export type NavUnlock = "always" | "mission";

export interface NavItem {
  path: string;
  label: string;
  icon: IconName;
  tier?: NavTier;
  adminOnly?: boolean;
  unlock?: NavUnlock;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Mon agent",
    items: [
      { path: "/", label: "Assistant", icon: "assistant" },
      { path: "/autopilot", label: "Auto-pilote", icon: "autopilot", unlock: "mission" },
      { path: "/openings", label: "Offres trouvees", icon: "openings", unlock: "mission" },
      { path: "/applications", label: "Candidatures", icon: "applications", unlock: "mission" },
    ],
  },
  {
    label: "Mon dossier",
    items: [
      { path: "/profile", label: "Profil & preferences", icon: "profile" },
      { path: "/cv", label: "CV", icon: "cv" },
      { path: "/settings", label: "Controle & limites", icon: "settings" },
    ],
  },
  {
    label: "Suivi",
    items: [
      { path: "/dashboard", label: "Tableau de bord", icon: "dashboard", tier: "advanced", unlock: "mission" },
      { path: "/qualification", label: "Tri des offres", icon: "qualification", tier: "advanced", unlock: "mission" },
      { path: "/companies", label: "Entreprises", icon: "companies", tier: "advanced", unlock: "mission" },
      { path: "/interviews", label: "Entretiens", icon: "interviews", tier: "advanced", unlock: "mission" },
      { path: "/learning", label: "Retours & apprentissage", icon: "learning", tier: "advanced", unlock: "mission" },
    ],
  },
  {
    label: "Donnees & outils",
    items: [
      { path: "/sources", label: "Sources d'offres", icon: "sources", tier: "advanced", unlock: "mission" },
      { path: "/discovery", label: "Decouverte", icon: "discovery", tier: "advanced", adminOnly: true, unlock: "mission" },
      { path: "/forms", label: "Formulaires ATS", icon: "forms", tier: "advanced", unlock: "mission" },
      { path: "/analytics", label: "Statistiques", icon: "analytics", tier: "advanced", unlock: "mission" },
      { path: "/exports", label: "Exports & Sheets", icon: "exports", tier: "advanced", adminOnly: true, unlock: "mission" },
    ],
  },
  {
    label: "Administration",
    items: [
      { path: "/admin", label: "Console admin", icon: "admin", tier: "advanced", adminOnly: true, unlock: "mission" },
    ],
  },
];

export const BOTTOM_NAV: NavItem[] = [
  { path: "/", label: "Assistant", icon: "assistant" },
  { path: "/openings", label: "Offres", icon: "openings", unlock: "mission" },
  { path: "/applications", label: "Candidatures", icon: "applications", unlock: "mission" },
  { path: "/autopilot", label: "Pilote", icon: "autopilot", unlock: "mission" },
];

function isUnlocked(item: NavItem, onboardingComplete: boolean): boolean {
  if (item.unlock === "mission") {
    return onboardingComplete;
  }
  return true;
}

export function visibleGroups(
  isAdmin: boolean,
  advanced: boolean,
  onboardingComplete: boolean,
): NavGroup[] {
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.filter(
      (item) =>
        (!item.adminOnly || isAdmin) &&
        (item.tier !== "advanced" || advanced) &&
        isUnlocked(item, onboardingComplete),
    ),
  })).filter((group) => group.items.length > 0);
}

export function visibleBottomNav(onboardingComplete: boolean): NavItem[] {
  return BOTTOM_NAV.filter((item) => isUnlocked(item, onboardingComplete));
}
