import { Suspense, lazy, type ReactNode } from "react";
import { createBrowserRouter } from "react-router-dom";

import { AppShell, buildPlaceholderPage, navigationItems } from "./App";

const DashboardPage = lazy(() =>
  import("./dashboard").then((module) => ({ default: module.DashboardPage })),
);
const MachinePage = lazy(() =>
  import("./machine").then((module) => ({ default: module.MachinePage })),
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
const AnalyticsPage = lazy(() =>
  import("./analytics").then((module) => ({ default: module.AnalyticsPage })),
);
const ProfilePage = lazy(() =>
  import("./profile").then((module) => ({ default: module.ProfilePage })),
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

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: navigationItems.map((item) => {
      const element =
        item.to === "/"
          ? withRouteSuspense(<DashboardPage />)
          : item.to === "/machine"
            ? withRouteSuspense(<MachinePage />)
            : item.to === "/sources"
              ? withRouteSuspense(<SourcesPage />)
            : item.to === "/companies"
              ? withRouteSuspense(<CompaniesPage />)
            : item.to === "/openings"
                ? withRouteSuspense(<OpeningsPage />)
            : item.to === "/applications"
                  ? withRouteSuspense(<ApplicationsPage />)
            : item.to === "/analytics"
              ? withRouteSuspense(<AnalyticsPage />)
            : item.to === "/profile"
              ? withRouteSuspense(<ProfilePage />)
            : item.to === "/settings"
              ? withRouteSuspense(<SettingsPage />)
            : buildPlaceholderPage(item);
      return {
        path: item.to === "/" ? undefined : item.to.slice(1),
        index: item.to === "/",
        element,
      };
    }),
  },
]);
