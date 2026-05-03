import { startTransition, useEffect, useMemo, useState } from "react";
import { NavLink, Outlet, useLocation, useOutletContext } from "react-router-dom";

import { apiClient } from "./api";
import { RealtimeClient, type EventChannel, type RealtimeMessage } from "./realtime";

type NavigationItem = {
  to: string;
  label: string;
  shortLabel: string;
  accent: string;
  summary: string;
};

export const navigationItems: NavigationItem[] = [
  {
    to: "/",
    label: "Dashboard",
    shortLabel: "Dash",
    accent: "Pulse",
    summary: "Global system status, recent activity, and live machine heartbeat.",
  },
  {
    to: "/machine",
    label: "Machine",
    shortLabel: "Pipe",
    accent: "Auto",
    summary: "Workflow control room, step execution, and live logs.",
  },
  {
    to: "/sources",
    label: "Sources",
    shortLabel: "Src",
    accent: "Wide",
    summary: "Crawler source inventory, candidate promotion, and yield control.",
  },
  {
    to: "/companies",
    label: "Companies",
    shortLabel: "Entr",
    accent: "Intel",
    summary: "Qualified companies, intelligence records, and recrawl actions.",
  },
  {
    to: "/openings",
    label: "Openings",
    shortLabel: "Offr",
    accent: "Queue",
    summary: "Discovered openings, filters, and quick application hand-off.",
  },
  {
    to: "/applications",
    label: "Applications",
    shortLabel: "Cand",
    accent: "Ops",
    summary: "Operational application flow, statuses, and follow-up handling.",
  },
  {
    to: "/cv",
    label: "CV Builder",
    shortLabel: "CV",
    accent: "CV",
    summary: "Generated CV gallery, ATS metadata, and inline PDF review.",
  },
  {
    to: "/interview",
    label: "Interview Prep",
    shortLabel: "Prep",
    accent: "Coach",
    summary: "Upcoming interviews, local evidence checks, and bounded coaching workspace.",
  },
  {
    to: "/analytics",
    label: "Analytics",
    shortLabel: "Data",
    accent: "Trend",
    summary: "Pipeline performance, funnel metrics, and source productivity.",
  },
  {
    to: "/profile",
    label: "Profile",
    shortLabel: "Prof",
    accent: "Match",
    summary: "Prospecting constraints, qualification contract, and live match output.",
  },
  {
    to: "/onboarding",
    label: "Onboarding",
    shortLabel: "Start",
    accent: "Guide",
    summary: "Guided profile intake, language flow, and structured career context.",
  },
  {
    to: "/settings",
    label: "Settings",
    shortLabel: "Cfg",
    accent: "Tune",
    summary: "Runtime configuration, local integrations, and machine defaults.",
  },
];

type PlaceholderPageProps = {
  title: string;
  kicker: string;
  description: string;
  bullets: string[];
};

export type ShellOutletContext = {
  socketState: "connecting" | "open" | "closed";
  subscribedChannels: EventChannel[];
  liveMessages: RealtimeMessage[];
};

type ThemeMode = "dark" | "light";

const THEME_STORAGE_KEY = "fastjobcrawler.theme";

function readThemePreference(): ThemeMode {
  if (typeof window === "undefined") {
    return "dark";
  }

  const storedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
  return storedTheme === "light" ? "light" : "dark";
}

function applyThemePreference(theme: ThemeMode) {
  if (typeof document === "undefined") {
    return;
  }

  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
}

type HealthPayload = {
  status: string;
};

function Badge({
  label,
  tone,
}: {
  label: string;
  tone: "live" | "muted" | "warn";
}) {
  return <span className={`status-badge status-badge--${tone}`}>{label}</span>;
}

function PlaceholderPage({
  title,
  kicker,
  description,
  bullets,
}: PlaceholderPageProps) {
  return (
    <section className="page-panel">
      <div className="page-panel__header">
        <p className="eyebrow">{kicker}</p>
        <h1>{title}</h1>
        <p className="page-panel__description">{description}</p>
      </div>

      <div className="placeholder-grid">
        {bullets.map((bullet) => (
          <article className="placeholder-card" key={bullet}>
            <div className="placeholder-card__marker" />
            <p>{bullet}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

export function AppShell() {
  const location = useLocation();
  const [apiState, setApiState] = useState<"loading" | "ready" | "failed">("loading");
  const [socketState, setSocketState] = useState<"connecting" | "open" | "closed">(
    "connecting",
  );
  const [liveMessages, setLiveMessages] = useState<RealtimeMessage[]>([]);
  const [theme, setTheme] = useState<ThemeMode>(() => readThemePreference());

  useEffect(() => {
    let active = true;

    apiClient
      .get<HealthPayload>("/health")
      .then((payload) => {
        if (!active) {
          return;
        }
        setApiState(payload.status === "ok" ? "ready" : "failed");
      })
      .catch(() => {
        if (active) {
          setApiState("failed");
        }
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    applyThemePreference(theme);
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);

  const subscribedChannels = useMemo<EventChannel[]>(
    () => [
      "workflow",
      "applications",
      "discovery",
      "machine",
      "intelligence",
      "qualification",
      "cv",
      "interview",
    ],
    [],
  );
  const activeItem = useMemo(() => {
    if (location.pathname === "/") {
      return navigationItems[0];
    }
    return (
      navigationItems.find((item) =>
        item.to !== "/" ? location.pathname.startsWith(item.to) : location.pathname === "/",
      ) ?? navigationItems[0]
    );
  }, [location.pathname]);
  const themeLabel = theme === "dark" ? "Dark" : "Light";

  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const client = new RealtimeClient(
      `${protocol}//${window.location.host}/ws`,
      (message) =>
        startTransition(() => {
          setLiveMessages((current) => [message, ...current].slice(0, 8));
        }),
      (state) => setSocketState(state),
    );

    client.connect();
    client.subscribe(subscribedChannels);

    return () => {
      client.disconnect();
    };
  }, [subscribedChannels]);

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand-card">
          <p className="eyebrow">FastJobCrawler</p>
          <h1>Control Room</h1>
          <p className="brand-card__copy">
            React scaffold for the local-first job prospecting cockpit.
          </p>
        </div>

        <nav className="nav">
          {navigationItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                isActive ? "nav-link nav-link--active" : "nav-link"
              }
            >
              <span className="nav-link__accent">{item.accent}</span>
              <span className="nav-link__content">
                <strong>{item.label}</strong>
                <small>{item.summary}</small>
              </span>
            </NavLink>
          ))}
        </nav>
      </aside>

      <main className="content">
        <header className="content-header">
          <div>
            <p className="eyebrow">Control room | {activeItem.accent}</p>
            <h2>{activeItem.label}</h2>
            <p className="content-header__summary">{activeItem.summary}</p>
          </div>
          <div className="content-header__actions">
            <button
              type="button"
              className="theme-toggle"
              onClick={() => setTheme((current) => (current === "dark" ? "light" : "dark"))}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              aria-pressed={theme === "light"}
            >
              <span className="theme-toggle__label">Theme</span>
              <strong className="theme-toggle__value">{themeLabel}</strong>
            </button>
            <div className="status-row">
              <Badge
                label={
                  apiState === "loading"
                    ? "API checking"
                    : apiState === "ready"
                      ? "API ready"
                      : "API unavailable"
                }
                tone={apiState === "ready" ? "live" : apiState === "failed" ? "warn" : "muted"}
              />
              <Badge
                label={
                  socketState === "open"
                    ? `WS live | ${subscribedChannels.length} channels`
                    : socketState === "connecting"
                      ? "WS connecting"
                      : "WS reconnecting"
                }
                tone={socketState === "open" ? "live" : "muted"}
              />
            </div>
          </div>
        </header>

        <section className="hero-strip">
          <div className="hero-strip__copy">
            <p className="eyebrow">Route brief</p>
            <h3>{activeItem.summary}</h3>
            <p>
              The shell keeps the API heartbeat and shared live socket visible while each page
              plugs into its own bounded backend contract.
            </p>
          </div>
          <div className="live-card">
            <p className="eyebrow">Latest live frame</p>
            {liveMessages[0] ? (
              <>
                <strong>{liveMessages[0].type}</strong>
                <span>{new Date(liveMessages[0].timestamp).toLocaleTimeString()}</span>
              </>
            ) : (
              <>
                <strong>Waiting for events</strong>
                <span>
                  Subscribed to {subscribedChannels.join(", ")}
                </span>
              </>
            )}
          </div>
        </section>

        <Outlet context={{ socketState, subscribedChannels, liveMessages } satisfies ShellOutletContext} />

        <nav className="mobile-nav" aria-label="Primary">
          {navigationItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                isActive ? "mobile-nav__link mobile-nav__link--active" : "mobile-nav__link"
              }
              aria-label={item.label}
            >
              {item.shortLabel}
            </NavLink>
          ))}
        </nav>
      </main>
    </div>
  );
}

export function useShellContext() {
  return useOutletContext<ShellOutletContext>();
}

export function buildPlaceholderPage(item: NavigationItem) {
  return (
    <PlaceholderPage
      title={item.label}
      kicker={item.accent}
      description={item.summary}
      bullets={[
        "Layout and route are wired, but the business widgets are intentionally deferred.",
        "REST and WebSocket clients are already available to feed the next item.",
        "FastAPI now serves the built SPA and keeps API / WebSocket routes intact.",
      ]}
    />
  );
}
