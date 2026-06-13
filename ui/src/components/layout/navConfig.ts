/** Single source of truth for app navigation (desktop sidebar + mobile menu). */

export interface NavItem {
  path: string;
  label: string;
  icon: string;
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
      { path: "/", label: "Assistant", icon: "💬" },
      { path: "/dashboard", label: "Tableau de bord", icon: "🏠" },
      { path: "/autopilot", label: "Auto-pilote", icon: "🚀" },
      { path: "/openings", label: "Offres", icon: "💼" },
      { path: "/qualification", label: "Tri des offres", icon: "🎯" },
      { path: "/companies", label: "Entreprises", icon: "🏢" },
      { path: "/applications", label: "Candidatures", icon: "✉️" },
      { path: "/interviews", label: "Entretiens", icon: "🎤" },
    ],
  },
  {
    label: "Mon dossier",
    items: [
      { path: "/profile", label: "Profil & préférences", icon: "👤" },
      { path: "/cv", label: "CV", icon: "📄" },
      { path: "/learning", label: "Retours & apprentissage", icon: "📈" },
    ],
  },
  {
    label: "Données & outils",
    items: [
      { path: "/sources", label: "Sources d'offres", icon: "🌐" },
      { path: "/discovery", label: "Découverte", icon: "🧭", adminOnly: true },
      { path: "/forms", label: "Formulaires ATS", icon: "📋" },
      { path: "/analytics", label: "Statistiques", icon: "📊" },
      { path: "/exports", label: "Exports & Sheets", icon: "📤", adminOnly: true },
    ],
  },
  {
    label: "Système",
    items: [
      { path: "/settings", label: "Réglages", icon: "⚙️" },
      { path: "/admin", label: "Console admin", icon: "🛡️", adminOnly: true },
    ],
  },
];

/** Bottom navigation (mobile): the four primary destinations + menu. */
export const BOTTOM_NAV: NavItem[] = [
  { path: "/", label: "Assistant", icon: "💬" },
  { path: "/openings", label: "Offres", icon: "💼" },
  { path: "/applications", label: "Candidatures", icon: "✉️" },
  { path: "/autopilot", label: "Pilote", icon: "🚀" },
];

export function visibleGroups(isAdmin: boolean): NavGroup[] {
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.filter((item) => !item.adminOnly || isAdmin),
  })).filter((group) => group.items.length > 0);
}
