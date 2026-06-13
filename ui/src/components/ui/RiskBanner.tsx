import type { ReactNode } from "react";

export type RiskKind = "network" | "llm" | "email" | "personal-data" | "sheets";

const RISK_LABELS: Record<RiskKind, string> = {
  network: "Accès réseau externe",
  llm: "Utilisation de l'IA locale (LLM)",
  email: "Envoi d'email réel",
  "personal-data": "Export de données personnelles",
  sheets: "Écriture vers Google Sheets",
};

interface RiskBannerProps {
  kinds: RiskKind[];
  tone?: "warn" | "danger" | "info";
  children?: ReactNode;
}

/** Visible marker for sensitive actions (réseau, LLM, email, exports, Sheets). */
export function RiskBanner({ kinds, tone = "warn", children }: RiskBannerProps) {
  const toneClass =
    tone === "danger"
      ? "risk-banner risk-banner--danger"
      : tone === "info"
        ? "risk-banner risk-banner--info"
        : "risk-banner";
  return (
    <div className={toneClass} role="note">
      <span aria-hidden>⚡</span>
      <div className="stack-sm" style={{ gap: 4 }}>
        <strong>{kinds.map((kind) => RISK_LABELS[kind]).join(" · ")}</strong>
        {children && <span>{children}</span>}
      </div>
    </div>
  );
}
