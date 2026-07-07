import type { AssistantWidget } from "../../../api/types";
import { LinkWidget } from "./LinkWidget";
import { JourneyWidget } from "./JourneyWidget";
import { CvStartWidget } from "./CvStartWidget";
import { CvImportWidget } from "./CvImportWidget";
import { ProfilePreferencesWidget } from "./ProfilePreferencesWidget";
import { OnboardingChecklistWidget } from "./OnboardingChecklistWidget";
import { ClarificationTasksWidget } from "./ClarificationTasksWidget";
import { OverviewWidget } from "./OverviewWidget";
import { OpeningsWidget } from "./OpeningsWidget";
import { ApplicationsWidget } from "./ApplicationsWidget";
import { AutopilotWidget } from "./AutopilotWidget";
import { AnalyticsWidget } from "./AnalyticsWidget";

export function AssistantWidgetRenderer({
  widget,
  onRefreshContext,
  onStartCvBuild,
}: {
  widget: AssistantWidget;
  onRefreshContext?: () => void;
  onStartCvBuild?: () => void;
}) {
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
    case "journey":
      return <JourneyWidget widget={widget} />;
    case "cv_start":
      return (
        <CvStartWidget
          initialMode={widget.status === "build" ? "build" : "import"}
          onRefreshContext={onRefreshContext}
          onStartBuild={onStartCvBuild}
        />
      );
    case "cv_import":
      return <CvImportWidget onRefreshContext={onRefreshContext} />;
    case "profile_preferences":
      return <ProfilePreferencesWidget onRefreshContext={onRefreshContext} />;
    case "onboarding_checklist":
      return <OnboardingChecklistWidget onRefreshContext={onRefreshContext} />;
    case "clarification_tasks":
      return <ClarificationTasksWidget onRefreshContext={onRefreshContext} />;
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
