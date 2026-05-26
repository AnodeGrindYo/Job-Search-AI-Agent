import { Suspense, lazy, type ReactNode } from "react";
import { createBrowserRouter } from "react-router-dom";

import { AppShell, buildPlaceholderPage, navigationItems } from "./App";

const DashboardPage = lazy(() =>
  import("./dashboard").then((module) => ({ default: module.DashboardPage })),
);
const MachinePage = lazy(() =>
  import("./machine").then((module) => ({ default: module.MachinePage })),
);
const WorkflowPage = lazy(() =>
  import("./workflow").then((module) => ({ default: module.WorkflowPage })),
);
const SourcesPage = lazy(() =>
  import("./sources").then((module) => ({ default: module.SourcesPage })),
);
const CompaniesPage = lazy(() =>
  import("./companies").then((module) => ({ default: module.CompaniesPage })),
);
const OpeningsPage = lazy(() =>
  import("./openings").then((module) => ({ default: module.OpeningsPage })),
);
const ApplicationsPage = lazy(() =>
  import("./applications").then((module) => ({ default: module.ApplicationsPage })),
);
const CVBuilderPage = lazy(() =>
  import("./cv").then((module) => ({ default: module.CVBuilderPage })),
);
const InterviewPrepPage = lazy(() =>
  import("./interview").then((module) => ({ default: module.InterviewPrepPage })),
);
const AnalyticsPage = lazy(() =>
  import("./analytics").then((module) => ({ default: module.AnalyticsPage })),
);
const ProfilePage = lazy(() =>
  import("./profile").then((module) => ({ default: module.ProfilePage })),
);
const OnboardingPage = lazy(() =>
  import("./onboarding").then((module) => ({ default: module.OnboardingPage })),
);
const SettingsPage = lazy(() =>
  import("./settings").then((module) => ({ default: module.SettingsPage })),
);

function RouteLoadingState() {
  return (
    <section className="page-panel">
      <div className="page-panel__header">
        <p className="eyebrow">Route loading</p>
        <h1>Loading UI module</h1>
        <p className="page-panel__description">
          The page chunk is being fetched on demand to keep the initial shell bundle smaller.
        </p>
      </div>
    </section>
  );
}

function withRouteSuspense(element: ReactNode) {
  return <Suspense fallback={<RouteLoadingState />}>{element}</Suspense>;
}

function buildRouteElement(item: (typeof navigationItems)[number]) {
  switch (item.to) {
    case "/":
      return withRouteSuspense(<DashboardPage />);
    case "/machine":
      return withRouteSuspense(<MachinePage />);
    case "/sources":
      return withRouteSuspense(<SourcesPage />);
    case "/companies":
      return withRouteSuspense(<CompaniesPage />);
    case "/openings":
      return withRouteSuspense(<OpeningsPage />);
    case "/applications":
      return withRouteSuspense(<ApplicationsPage />);
    case "/cv":
      return withRouteSuspense(<CVBuilderPage />);
    case "/interview":
      return withRouteSuspense(<InterviewPrepPage />);
    case "/analytics":
      return withRouteSuspense(<AnalyticsPage />);
    case "/profile":
      return withRouteSuspense(<ProfilePage />);
    case "/onboarding":
      return withRouteSuspense(<OnboardingPage />);
    case "/settings":
      return withRouteSuspense(<SettingsPage />);
    default:
      return buildPlaceholderPage(item);
  }
}

export const router = createBrowserRouter([
  {
    path: "/workflow",
    element: withRouteSuspense(<WorkflowPage />),
  },
  {
    path: "/",
    element: <AppShell />,
    children: navigationItems.map((item) => {
      return {
        path: item.to === "/" ? undefined : item.to.slice(1),
        index: item.to === "/",
        element: buildRouteElement(item),
      };
    }),
  },
]);
