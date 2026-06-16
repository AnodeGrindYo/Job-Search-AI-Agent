import type { AssistantWidget } from "../../../api/types";
import { LinkWidget } from "./LinkWidget";
import { OverviewWidget } from "./OverviewWidget";
import { OpeningsWidget } from "./OpeningsWidget";
import { ApplicationsWidget } from "./ApplicationsWidget";
import { AutopilotWidget } from "./AutopilotWidget";
import { AnalyticsWidget } from "./AnalyticsWidget";

export function AssistantWidgetRenderer({ widget }: { widget: AssistantWidget }) {
  switch (widget.type) {
    case "links":
      return (
        <LinkWidget
          title={widget.title || "Actions"}
          icon={(widget.icon as Parameters<typeof LinkWidget>[0]["icon"]) || undefined}
          actions={(widget.actions || []).map((action) => ({
            to: String(action.to || "/"),
            label: String(action.label || "Ouvrir"),
            description:
              typeof action.description === "string" ? action.description : undefined,
          }))}
        />
      );
    case "overview":
      return <OverviewWidget />;
    case "openings":
      return <OpeningsWidget />;
    case "applications":
      return <ApplicationsWidget />;
    case "autopilot":
      return <AutopilotWidget />;
    case "analytics":
      return <AnalyticsWidget />;
    default:
      return null;
  }
}
