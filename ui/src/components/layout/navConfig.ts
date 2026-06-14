/** Single source of truth for app navigation (desktop sidebar + mobile menu). */
import type { IconName } from "../ui/Icon";

/**
 * Navigation tier:
 * - "core": always visible — the agent-led path that delivers the product
 *   promise (delegate the job search, inspect what the agent prepared).
 * - "advanced": inspection / operator surfaces, hidden until the user opts in
 *   to "Mode avancé". These let a user take back fine-grained control; they
 *   must never be a mandatory step of the normal path.
 */
export type NavTier = "core" | "advanced";

export interface NavItem {
  path: string;
  label: string;
  icon: IconName;
  /** Defaults to "core" when omitted. */
  tier?: NavTier;
  adminOnly?: boolean;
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
      { path: "/autopilot", label: "Auto-pilote", icon: "autopilot" },
      { path: "/openings", label: "Offres trouvées", icon: "openings" },
      { path: "/applications", label: "Candidatures", icon: "applications" },
    ],
  },
  {
    label: "Mon dossier",
    items: [
      { path: "/profile", label: "Profil & préférences", icon: "profile" },
      { path: "/cv", label: "CV", icon: "cv" },
      { path: "/settings", label: "Contrôle & limites", icon: "settings" },
    ],
  },
  {
    label: "Suivi",
    items: [
      { path: "/dashboard", label: "Tableau de bord", icon: "dashboard", tier: "advanced" },
      { path: "/qualification", label: "Tri des offres", icon: "qualification", tier: "advanced" },
      { path: "/companies", label: "Entreprises", icon: "companies", tier: "advanced" },
      { path: "/interviews", label: "Entretiens", icon: "interviews", tier: "advanced" },
      { path: "/learning", label: "Retours & apprentissage", icon: "learning", tier: "advanced" },
    ],
  },
  {
    label: "Données & outils",
    items: [
      { path: "/sources", label: "Sources d'offres", icon: "sources", tier: "advanced" },
      { path: "/discovery", label: "Découverte", icon: "discovery", tier: "advanced", adminOnly: true },
      { path: "/forms", label: "Formulaires ATS", icon: "forms", tier: "advanced" },
      { path: "/analytics", label: "Statistiques", icon: "analytics", tier: "advanced" },
      { path: "/exports", label: "Exports & Sheets", icon: "exports", tier: "advanced", adminOnly: true },
    ],
  },
  {
    label: "Administration",
    items: [
      { path: "/admin", label: "Console admin", icon: "admin", tier: "advanced", adminOnly: true },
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

/**
 * Groups visible for the current role + view mode.
 *
 * - admin-only items are hidden unless {@link isAdmin}.
 * - "advanced" items are hidden unless {@link advanced} (Mode avancé).
 */
export function visibleGroups(isAdmin: boolean, advanced: boolean): NavGroup[] {
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.filter(
      (item) =>
        (!item.adminOnly || isAdmin) && (item.tier !== "advanced" || advanced),
    ),
  })).filter((group) => group.items.length > 0);
}
