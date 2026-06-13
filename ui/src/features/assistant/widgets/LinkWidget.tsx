import { Link } from "react-router-dom";
import { WidgetShell } from "./WidgetShell";

export interface LinkAction {
  to: string;
  label: string;
  icon?: string;
  description?: string;
}

/** A simple widget offering one or more navigation actions (CV, profile, sources…). */
export function LinkWidget({
  title,
  icon,
  actions,
}: {
  title: string;
  icon?: string;
  actions: LinkAction[];
}) {
  return (
    <WidgetShell title={title} icon={icon}>
      <div className="grid-cards">
        {actions.map((action) => (
          <Link
            key={action.to}
            to={action.to}
            className="card"
            style={{ display: "block", padding: 14, color: "inherit", textDecoration: "none" }}
          >
            <div className="stack-sm" style={{ gap: 4 }}>
              <strong>
                {action.icon ? `${action.icon} ` : ""}
                {action.label}
              </strong>
              {action.description && (
                <span className="small muted">{action.description}</span>
              )}
            </div>
          </Link>
        ))}
      </div>
    </WidgetShell>
  );
}
