import { createBrowserRouter } from "react-router-dom";

import { AppShell, buildPlaceholderPage, navigationItems } from "./App";
import { DashboardPage } from "./dashboard";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: navigationItems.map((item) => {
      const element = item.to === "/" ? <DashboardPage /> : buildPlaceholderPage(item);
      return {
        path: item.to === "/" ? undefined : item.to.slice(1),
        index: item.to === "/",
        element,
      };
    }),
  },
]);
