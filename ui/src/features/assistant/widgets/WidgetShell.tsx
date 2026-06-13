import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Icon, type IconName } from "../../../components/ui/Icon";

interface WidgetShellProps {
  title: string;
  icon?: IconName;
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
        <h3 className="card__title row" style={{ gap: 8 }}>
          {icon && <Icon name={icon} size={18} />}
          {title}
        </h3>
        <span className="spacer" />
        {actions}
        {to && (
          <Link to={to} className="small row" style={{ gap: 4 }}>
            {toLabel}
            <Icon name="arrow-right" size={14} />
          </Link>
        )}
      </header>
      <div className="card__body">{children}</div>
    </section>
  );
}
