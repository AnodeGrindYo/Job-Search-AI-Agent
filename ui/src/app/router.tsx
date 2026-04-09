import { createBrowserRouter } from "react-router-dom";

import { AppShell, buildPlaceholderPage, navigationItems } from "./App";
import { AnalyticsPage } from "./analytics";
import { ApplicationsPage } from "./applications";
import { CompaniesPage } from "./companies";
import { DashboardPage } from "./dashboard";
import { MachinePage } from "./machine";
import { OpeningsPage } from "./openings";
import { SourcesPage } from "./sources";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: navigationItems.map((item) => {
      const element =
        item.to === "/"
          ? <DashboardPage />
          : item.to === "/machine"
            ? <MachinePage />
            : item.to === "/sources"
              ? <SourcesPage />
            : item.to === "/companies"
              ? <CompaniesPage />
            : item.to === "/openings"
                ? <OpeningsPage />
            : item.to === "/applications"
                  ? <ApplicationsPage />
            : item.to === "/analytics"
                  ? <AnalyticsPage />
              : buildPlaceholderPage(item);
      return {
        path: item.to === "/" ? undefined : item.to.slice(1),
        index: item.to === "/",
        element,
      };
    }),
  },
]);
