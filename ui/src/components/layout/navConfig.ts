/** Single source of truth for app navigation (desktop sidebar + mobile menu). */
import type { IconName } from "../ui/Icon";

export interface NavItem {
  path: string;
  label: string;
  icon: IconName;
  adminOnly?: boolean;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Ma recherche",
    items: [
      { path: "/", label: "Assistant", icon: "assistant" },
      { path: "/dashboard", label: "Tableau de bord", icon: "dashboard" },
      { path: "/autopilot", label: "Auto-pilote", icon: "autopilot" },
      { path: "/openings", label: "Offres", icon: "openings" },
      { path: "/qualification", label: "Tri des offres", icon: "qualification" },
      { path: "/companies", label: "Entreprises", icon: "companies" },
      { path: "/applications", label: "Candidatures", icon: "applications" },
      { path: "/interviews", label: "Entretiens", icon: "interviews" },
    ],
  },
  {
    label: "Mon dossier",
    items: [
      { path: "/profile", label: "Profil & préférences", icon: "profile" },
      { path: "/cv", label: "CV", icon: "cv" },
      { path: "/learning", label: "Retours & apprentissage", icon: "learning" },
    ],
  },
  {
    label: "Données & outils",
    items: [
      { path: "/sources", label: "Sources d'offres", icon: "sources" },
      { path: "/discovery", label: "Découverte", icon: "discovery", adminOnly: true },
      { path: "/forms", label: "Formulaires ATS", icon: "forms" },
      { path: "/analytics", label: "Statistiques", icon: "analytics" },
      { path: "/exports", label: "Exports & Sheets", icon: "exports", adminOnly: true },
    ],
  },
  {
    label: "Système",
    items: [
      { path: "/settings", label: "Réglages", icon: "settings" },
      { path: "/admin", label: "Console admin", icon: "admin", adminOnly: true },
    ],
  },
];

/** Bottom navigation (mobile): the four primary destinations + menu. */
export const BOTTOM_NAV: NavItem[] = [
  { path: "/", label: "Assistant", icon: "assistant" },
  { path: "/openings", label: "Offres", icon: "openings" },
  { path: "/applications", label: "Candidatures", icon: "applications" },
  { path: "/autopilot", label: "Pilote", icon: "autopilot" },
];

export function visibleGroups(isAdmin: boolean): NavGroup[] {
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.filter((item) => !item.adminOnly || isAdmin),
  })).filter((group) => group.items.length > 0);
}
