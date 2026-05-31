import { startTransition, useEffect, useMemo, useState } from "react";
import { NavLink, Outlet, useLocation, useOutletContext } from "react-router-dom";

import { apiClient } from "./api";
import { RealtimeClient, type EventChannel, type RealtimeMessage } from "./realtime";

// ---------------------------------------------------------------------------
// Navigation — user-facing labels, no jargon
// ---------------------------------------------------------------------------

export type NavigationItem = {
  to: string;
  label: string;
  shortLabel: string;
  icon: string;
  summary: string;
  operatorOnly?: boolean;
};

export const navigationItems: NavigationItem[] = [
  {
    to: "/",
    label: "Tableau de bord",
    shortLabel: "Accueil",
    icon: "⚡",
    summary: "Vue d'ensemble de votre recherche d'emploi.",
  },
  {
    to: "/openings",
    label: "Offres pour moi",
    shortLabel: "Offres",
    icon: "🎯",
    summary: "Offres qualifiées selon votre profil, prêtes à candidater.",
  },
  {
    to: "/applications",
    label: "Mes candidatures",
    shortLabel: "Cand.",
    icon: "📬",
    summary: "Suivi de toutes vos candidatures envoyées.",
  },
  {
    to: "/cv",
    label: "CV & Lettres",
    shortLabel: "CV",
    icon: "📄",
    summary: "Vos CVs et lettres générés par l'IA.",
  },
  {
    to: "/interview",
    label: "Entretiens",
    shortLabel: "Entret.",
    icon: "🎤",
    summary: "Préparation et simulation d'entretiens.",
  },
  {
    to: "/analytics",
    label: "Statistiques",
    shortLabel: "Stats",
    icon: "📊",
    summary: "Votre entonnoir de candidature et performances.",
  },
  {
    to: "/profile",
    label: "Mon profil",
    shortLabel: "Profil",
    icon: "👤",
    summary: "Vos compétences, préférences et profil cible.",
  },
  // Operator-only — hidden from main nav but accessible
  {
    to: "/machine",
    label: "Workflow",
    shortLabel: "Flow",
    icon: "⚙️",
    summary: "Contrôle du pipeline d'automatisation.",
    operatorOnly: true,
  },
  {
    to: "/sources",
    label: "Sources",
    shortLabel: "Src",
    icon: "🔍",
    summary: "Sources de crawl et découverte.",
    operatorOnly: true,
  },
  {
    to: "/companies",
    label: "Entreprises",
    shortLabel: "Entr.",
    icon: "🏢",
    summary: "Intelligence sur les entreprises ciblées.",
    operatorOnly: true,
  },
];

// Items shown in main sidebar (non-operator)
const mainNavItems = navigationItems.filter((i) => !i.operatorOnly);

// ---------------------------------------------------------------------------
// Shell context
// ---------------------------------------------------------------------------

export type ShellOutletContext = {
  socketState: "connecting" | "open" | "closed";
  subscribedChannels: EventChannel[];
  liveMessages: RealtimeMessage[];
};

export function useShellContext() {
  return useOutletContext<ShellOutletContext>();
}

// ---------------------------------------------------------------------------
// Theme
// ---------------------------------------------------------------------------

type ThemeMode = "dark" | "light";
const THEME_KEY = "fastjobcrawler.theme";

function readTheme(): ThemeMode {
  try {
    return window.localStorage.getItem(THEME_KEY) === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

function applyTheme(t: ThemeMode) {
  document.documentElement.dataset.theme = t;
  document.documentElement.style.colorScheme = t;
}

// ---------------------------------------------------------------------------
// AppShell
// ---------------------------------------------------------------------------

export function AppShell() {
  const location = useLocation();
  const [apiOk, setApiOk] = useState<boolean | null>(null);
  const [socketState, setSocketState] = useState<"connecting" | "open" | "closed">("connecting");
  const [liveMessages, setLiveMessages] = useState<RealtimeMessage[]>([]);
  const [theme, setTheme] = useState<ThemeMode>(() => readTheme());
  const [sidebarOpen, setSidebarOpen] = useState(true);

  // API health check
  useEffect(() => {
    let alive = true;
    apiClient
      .get<{ status: string }>("/health")
      .then((p) => { if (alive) setApiOk(p.status === "ok"); })
      .catch(() => { if (alive) setApiOk(false); });
    return () => { alive = false; };
  }, []);

  // Theme
  useEffect(() => {
    applyTheme(theme);
    window.localStorage.setItem(THEME_KEY, theme);
  }, [theme]);

  // WebSocket
  const subscribedChannels = useMemo<EventChannel[]>(
    () => ["workflow", "applications", "discovery", "machine", "intelligence", "qualification", "cv", "interview"],
    [],
  );

  useEffect(() => {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const client = new RealtimeClient(
      `${proto}//${window.location.host}/ws`,
      (msg) => startTransition(() => setLiveMessages((c) => [msg, ...c].slice(0, 20))),
      (s) => setSocketState(s),
    );
    client.connect();
    client.subscribe(subscribedChannels);
    return () => client.disconnect();
  }, [subscribedChannels]);

  const activeItem = useMemo(() => {
    if (location.pathname === "/") return navigationItems[0];
    return (
      navigationItems.find((i) => i.to !== "/" && location.pathname.startsWith(i.to))
      ?? navigationItems[0]
    );
  }, [location.pathname]);

  return (
    <div className="shell" data-sidebar={sidebarOpen ? "open" : "collapsed"}>
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        {/* Brand */}
        <div className="sidebar__brand">
          <span className="sidebar__logo">⚡</span>
          {sidebarOpen && (
            <div className="sidebar__brand-text">
              <strong>FastJobCrawler</strong>
              <small>Recherche d'emploi IA</small>
            </div>
          )}
          <button
            className="sidebar__collapse"
            onClick={() => setSidebarOpen((v) => !v)}
            aria-label="Réduire le menu"
          >
            {sidebarOpen ? "←" : "→"}
          </button>
        </div>

        {/* Nav */}
        <nav className="nav">
          {mainNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) => `nav-link${isActive ? " nav-link--active" : ""}`}
              title={sidebarOpen ? undefined : item.label}
            >
              <span className="nav-link__icon">{item.icon}</span>
              {sidebarOpen && <span className="nav-link__label">{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* Status dot */}
        {sidebarOpen && (
          <div className="sidebar__status">
            <span
              className={`sidebar__dot sidebar__dot--${apiOk === null ? "muted" : apiOk ? "live" : "warn"}`}
            />
            <span>{apiOk === null ? "Connexion…" : apiOk ? "API connectée" : "API hors ligne"}</span>
          </div>
        )}
      </aside>

      {/* ── Main ── */}
      <main className="content">
        {/* Topbar */}
        <header className="topbar">
          <div className="topbar__title">
            <span className="topbar__icon">{activeItem.icon}</span>
            <h1>{activeItem.label}</h1>
          </div>
          <div className="topbar__actions">
            <button
              className="theme-toggle"
              onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
              title="Changer le thème"
            >
              {theme === "dark" ? "☀️" : "🌙"}
            </button>
            <span
              className={`status-badge status-badge--${socketState === "open" ? "live" : "muted"}`}
              title={`WebSocket ${socketState}`}
            >
              {socketState === "open" ? "🟢 Live" : "⚪ Hors ligne"}
            </span>
          </div>
        </header>

        {/* Page content */}
        <div className="page-content">
          <Outlet context={{ socketState, subscribedChannels, liveMessages } satisfies ShellOutletContext} />
        </div>

        {/* Mobile bottom nav */}
        <nav className="mobile-nav" aria-label="Navigation principale">
          {mainNavItems.slice(0, 6).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `mobile-nav__link${isActive ? " mobile-nav__link--active" : ""}`
              }
              aria-label={item.label}
            >
              <span>{item.icon}</span>
              <small>{item.shortLabel}</small>
            </NavLink>
          ))}
        </nav>
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Placeholder (for pages not yet implemented)
// ---------------------------------------------------------------------------

export function buildPlaceholderPage(item: NavigationItem) {
  return (
    <section className="page-panel">
      <div className="page-panel__header">
        <h1>{item.icon} {item.label}</h1>
        <p className="page-panel__description">{item.summary}</p>
        <p style={{ color: "var(--text-muted)", marginTop: "16px" }}>
          Cette section est en cours de développement.
        </p>
      </div>
    </section>
  );
}
