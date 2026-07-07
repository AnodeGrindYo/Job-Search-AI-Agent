import type { IconName } from "../../../components/ui/Icon";
import { WidgetShell } from "./WidgetShell";

export interface LinkAction {
  to: string;
  label: string;
  description?: string;
}

/** A simple widget offering one or more navigation actions (CV, profile, sources…). */
export function LinkWidget({
  title,
  icon,
  actions,
}: {
  title: string;
  icon?: IconName;
  actions: LinkAction[];
}) {
  return (
    <WidgetShell title={title} icon={icon}>
      <div className="grid-cards">
        {actions.map((action) => (
          <article
            key={`${action.to}-${action.label}`}
            className="card link-tile"
          >
            <div className="stack-sm" style={{ gap: 4 }}>
              <strong className="row" style={{ gap: 6 }}>
                {action.label}
              </strong>
              {action.description && (
                <span className="small muted">{action.description}</span>
              )}
            </div>
          </article>
        ))}
      </div>
    </WidgetShell>
  );
}
