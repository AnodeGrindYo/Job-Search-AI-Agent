import { createBrowserRouter } from "react-router-dom";

import { AppShell, buildPlaceholderPage, navigationItems } from "./App";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: navigationItems.map((item) => ({
      path: item.to === "/" ? undefined : item.to.slice(1),
      index: item.to === "/",
      element: buildPlaceholderPage(item),
    })),
  },
]);
