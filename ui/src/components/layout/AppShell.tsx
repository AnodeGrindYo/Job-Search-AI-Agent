import { useState } from "react";
import { Outlet } from "react-router-dom";
import { BottomNav } from "./BottomNav";
import { MobileMenu } from "./MobileMenu";
import { SideNav } from "./SideNav";
import { TopBar } from "./TopBar";

/** Authenticated app frame: sidebar (desktop), bottom bar (mobile), content outlet. */
export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="shell">
      <SideNav />
      <TopBar />
      <main className="shell__main">
        <Outlet />
      </main>
      <BottomNav onOpenMenu={() => setMenuOpen(true)} />
      {menuOpen && <MobileMenu onClose={() => setMenuOpen(false)} />}
    </div>
  );
}
