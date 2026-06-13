import type { ReactNode } from "react";
import { Link } from "react-router-dom";

interface WidgetShellProps {
  title: string;
  icon?: string;
  /** Link to the full screen this widget summarises. */
  to?: string;
  toLabel?: string;
  actions?: ReactNode;
  children: ReactNode;
}

/** Card frame for an inline conversation widget, with a deep link to the full screen. */
export function WidgetShell({
  title,
  icon,
  to,
  toLabel = "Ouvrir l'écran complet",
  actions,
  children,
}: WidgetShellProps) {
  return (
    <section className="card" style={{ width: "100%" }}>
      <header className="card__header">
        <h3 className="card__title">
          {icon ? `${icon} ` : ""}
          {title}
        </h3>
        <span className="spacer" />
        {actions}
        {to && (
          <Link to={to} className="small">
            {toLabel} →
          </Link>
        )}
      </header>
      <div className="card__body">{children}</div>
    </section>
  );
}
