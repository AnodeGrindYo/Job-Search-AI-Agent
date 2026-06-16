import { NavLink } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { useViewMode } from "../../state/ViewModeContext";
import { Icon } from "../ui/Icon";
import { visibleGroups } from "./navConfig";
import { ViewModeToggle } from "./ViewModeToggle";

/** Fixed desktop sidebar navigation. */
export function SideNav() {
  const { me } = useAuth();
  const { advanced } = useViewMode();
  const groups = visibleGroups(
    Boolean(me?.is_admin),
    advanced,
    Boolean(me?.onboarding_complete),
  );

  return (
    <nav className="sidenav" aria-label="Navigation principale">
      <NavLink to="/" className="sidenav__brand">
        <span className="brand-mark">F</span>
        FastJob
      </NavLink>
      <p className="sidenav__tagline">Recherche d'emploi automatisée</p>
      {groups.map((group) => (
        <div key={group.label} className="sidenav__group">
          <div className="sidenav__group-label">{group.label}</div>
          {group.items.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) =>
                isActive ? "sidenav__link active" : "sidenav__link"
              }
            >
              <Icon name={item.icon} />
              {item.label}
            </NavLink>
          ))}
        </div>
      ))}
      <div className="sidenav__footer">
        <ViewModeToggle />
      </div>
    </nav>
  );
}
