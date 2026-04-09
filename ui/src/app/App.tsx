import { NavLink, Outlet } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";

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
    to: "/analytics",
    label: "Analytics",
    shortLabel: "Data",
    accent: "Trend",
    summary: "Pipeline performance, funnel metrics, and source productivity.",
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
  const [apiState, setApiState] = useState<"loading" | "ready" | "failed">("loading");
  const [socketState, setSocketState] = useState<"connecting" | "open" | "closed">(
    "connecting",
  );
  const [liveMessage, setLiveMessage] = useState<RealtimeMessage | null>(null);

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

  const subscribedChannels = useMemo<EventChannel[]>(
    () => ["workflow", "applications", "discovery"],
    [],
  );

  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const client = new RealtimeClient(
      `${protocol}//${window.location.host}/ws`,
      (message) => setLiveMessage(message),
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
            <p className="eyebrow">Phase 3 scaffold</p>
            <h2>UI platform ready for business pages</h2>
          </div>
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
                  ? `WS live · ${subscribedChannels.length} channels`
                  : socketState === "connecting"
                    ? "WS connecting"
                    : "WS reconnecting"
              }
              tone={socketState === "open" ? "live" : "muted"}
            />
          </div>
        </header>

        <section className="hero-strip">
          <div className="hero-strip__copy">
            <p className="eyebrow">What this item delivers</p>
            <h3>Router, layout, API client, WebSocket client, static serving.</h3>
            <p>
              The business pages stay intentionally skeletal here. Their contracts now
              have a stable frontend shell to plug into.
            </p>
          </div>
          <div className="live-card">
            <p className="eyebrow">Latest live frame</p>
            {liveMessage ? (
              <>
                <strong>{liveMessage.type}</strong>
                <span>{new Date(liveMessage.timestamp).toLocaleTimeString()}</span>
              </>
            ) : (
              <>
                <strong>Waiting for events</strong>
                <span>Subscribed to workflow, applications, discovery</span>
              </>
            )}
          </div>
        </section>

        <Outlet />

        <nav className="mobile-nav" aria-label="Primary">
          {navigationItems.slice(0, 5).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                isActive ? "mobile-nav__link mobile-nav__link--active" : "mobile-nav__link"
              }
            >
              {item.shortLabel}
            </NavLink>
          ))}
        </nav>
      </main>
    </div>
  );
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
