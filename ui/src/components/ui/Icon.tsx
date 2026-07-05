import type { ReactNode } from "react";

export type IconName =
  | "assistant"
  | "dashboard"
  | "autopilot"
  | "openings"
  | "qualification"
  | "companies"
  | "applications"
  | "interviews"
  | "profile"
  | "cv"
  | "learning"
  | "sources"
  | "discovery"
  | "forms"
  | "analytics"
  | "exports"
  | "settings"
  | "admin"
  | "agent"
  | "user"
  | "warning"
  | "info"
  | "check"
  | "arrow-right"
  | "send"
  | "play"
  | "stop"
  | "refresh"
  | "plus"
  | "search"
  | "download"
  | "external"
  | "spark"
  | "menu"
  | "bolt"
  | "maximize"
  | "minimize";

/** Inner SVG geometry for each icon (24×24, stroked, currentColor). */
const PATHS: Record<IconName, ReactNode> = {
  assistant: <path d="M21 11.5a8.38 8.38 0 0 1-8.5 8.5 8.5 8.5 0 0 1-3.6-.8L3 21l1.9-5.5A8.5 8.5 0 1 1 21 11.5Z" />,
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="9" rx="1" />
      <rect x="14" y="3" width="7" height="5" rx="1" />
      <rect x="14" y="12" width="7" height="9" rx="1" />
      <rect x="3" y="16" width="7" height="5" rx="1" />
    </>
  ),
  autopilot: (
    <>
      <path d="M4.5 16.5 3 21l4.5-1.5" />
      <path d="M15 6c3.5 0 6 2.5 6 6-2 4-6 6-6 6l-3-3s2-4 3-9Z" />
      <path d="M9 9s-3.5.5-5 3l3 3" />
      <circle cx="15" cy="9" r="1.4" />
    </>
  ),
  openings: (
    <>
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
    </>
  ),
  qualification: (
    <>
      <circle cx="12" cy="12" r="8" />
      <circle cx="12" cy="12" r="3.5" />
    </>
  ),
  companies: (
    <>
      <rect x="4" y="3" width="11" height="18" rx="1.5" />
      <path d="M15 9h5v12H4" />
      <path d="M8 7h3M8 11h3M8 15h3" />
    </>
  ),
  applications: <path d="m22 3-11 11M22 3l-7 18-4-7-7-4 18-7Z" />,
  interviews: (
    <>
      <rect x="9" y="2" width="6" height="12" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </>
  ),
  profile: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M5 21a7 7 0 0 1 14 0" />
    </>
  ),
  cv: (
    <>
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z" />
      <path d="M14 3v5h5M8 13h8M8 17h6" />
    </>
  ),
  learning: <path d="M3 17l5-5 4 4 8-9M16 7h5v5" />,
  sources: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18Z" />
    </>
  ),
  discovery: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="m15.5 8.5-2 5-5 2 2-5 5-2Z" />
    </>
  ),
  forms: (
    <>
      <rect x="5" y="3" width="14" height="18" rx="2" />
      <path d="M9 8h6M9 12h6M9 16h4" />
    </>
  ),
  analytics: <path d="M5 21V10M12 21V4M19 21v-7" />,
  exports: <path d="M12 15V3m0 0 4 4m-4-4L8 7M5 15v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4" />,
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M19 12a7 7 0 0 0-.1-1.3l2-1.5-2-3.4-2.3 1a7 7 0 0 0-2.2-1.3L14 2h-4l-.4 2.5a7 7 0 0 0-2.2 1.3l-2.3-1-2 3.4 2 1.5A7 7 0 0 0 5 12c0 .4 0 .9.1 1.3l-2 1.5 2 3.4 2.3-1a7 7 0 0 0 2.2 1.3L10 22h4l.4-2.5a7 7 0 0 0 2.2-1.3l2.3 1 2-3.4-2-1.5c.1-.4.1-.9.1-1.3Z" />
    </>
  ),
  admin: <path d="M12 2 4 5v6c0 5 3.5 8.5 8 11 4.5-2.5 8-6 8-11V5l-8-3Z" />,
  agent: (
    <>
      <rect x="4" y="7" width="16" height="12" rx="3" />
      <path d="M12 7V4M9 13h.01M15 13h.01M2 12h2M20 12h2" />
    </>
  ),
  user: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M5 21a7 7 0 0 1 14 0" />
    </>
  ),
  warning: <path d="M12 3 2 20h20L12 3Zm0 6v5m0 3h.01" />,
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5m0-8h.01" />
    </>
  ),
  check: <path d="m4 12 5 5L20 6" />,
  "arrow-right": <path d="M5 12h14m-6-6 6 6-6 6" />,
  send: <path d="m22 3-11 11M22 3l-7 18-4-7-7-4 18-7Z" />,
  play: <path d="M6 4v16l13-8L6 4Z" />,
  stop: <rect x="6" y="6" width="12" height="12" rx="2" />,
  refresh: <path d="M21 12a9 9 0 1 1-3-6.7L21 8m0-5v5h-5" />,
  plus: <path d="M12 5v14M5 12h14" />,
  search: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </>
  ),
  download: <path d="M12 3v12m0 0 4-4m-4 4-4-4M5 21h14" />,
  external: <path d="M14 4h6v6m0-6L10 14M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5" />,
  spark: <path d="M12 3v6m0 6v6m9-9h-6m-6 0H3m13.5-6.5L14 8m-4 8-2.5 2.5m9 0L14 16m-4-8L7.5 5.5" />,
  menu: <path d="M3 6h18M3 12h18M3 18h18" />,
  bolt: <path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z" />,
  maximize: <path d="M8 3H3v5M16 3h5v5M8 21H3v-5M21 16v5h-5" />,
  minimize: <path d="M4 9h5V4M15 4v5h5M9 20v-5H4M20 15h-5v5" />,
};

interface IconProps {
  name: IconName;
  size?: number;
  className?: string;
  /** Accessible label; omit for decorative icons. */
  title?: string;
}

/** Inline stroked SVG icon set — replaces emoji glyphs across the product. */
export function Icon({ name, size = 18, className, title }: IconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      role={title ? "img" : undefined}
      focusable="false"
    >
      {title ? <title>{title}</title> : null}
      {PATHS[name]}
    </svg>
  );
}
