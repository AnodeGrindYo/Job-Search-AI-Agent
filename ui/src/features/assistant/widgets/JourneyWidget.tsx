import type { AssistantWidget } from "../../../api/types";
import { Badge } from "../../../components/ui/Badge";
import { Link } from "react-router-dom";
import { Icon } from "../../../components/ui/Icon";
import { WidgetShell } from "./WidgetShell";

export function JourneyWidget({ widget }: { widget: AssistantWidget }) {
  const facts = Array.isArray(widget.facts) ? widget.facts : [];
  const actions = Array.isArray(widget.actions) ? widget.actions : [];

  return (
    <WidgetShell title={widget.title || "Progression"} icon="assistant">
      <div className="stack-sm">
        {widget.status && (
          <div className="row-wrap">
            <Badge tone="brand">{widget.status}</Badge>
          </div>
        )}
        {widget.summary && <p className="muted">{widget.summary}</p>}
        {facts.length > 0 && (
          <div className="journey-widget__facts">
            {facts.map((fact) => (
              <div key={`${fact.label}-${fact.value}`} className="journey-widget__fact">
                <div className="small muted">{fact.label}</div>
                <strong>{fact.value}</strong>
              </div>
            ))}
          </div>
        )}
        {widget.note && <p className="small muted">{widget.note}</p>}
        {actions.length > 0 && (
          <div className="grid-cards">
            {actions.map((action) => (
              <Link key={`${action.to}-${action.label}`} to={action.to} className="card link-tile">
                <div className="stack-sm" style={{ gap: 4 }}>
                  <strong className="row" style={{ gap: 6 }}>
                    {action.label}
                    <Icon name="arrow-right" size={14} />
                  </strong>
                  {action.description && (
                    <span className="small muted">{action.description}</span>
                  )}
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </WidgetShell>
  );
}
