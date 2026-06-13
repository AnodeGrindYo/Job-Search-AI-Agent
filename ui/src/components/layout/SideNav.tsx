import { NavLink } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { visibleGroups } from "./navConfig";

/** Fixed desktop sidebar navigation. */
export function SideNav() {
  const { me } = useAuth();
  const groups = visibleGroups(Boolean(me?.is_admin));

  return (
    <nav className="sidenav" aria-label="Navigation principale">
      <NavLink to="/" className="sidenav__brand">
        <span className="brand-mark">F</span>
        FastJob
      </NavLink>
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
              <span aria-hidden>{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </div>
      ))}
      <div className="sidenav__footer">
        FastJob — recherche d'emploi automatisée
      </div>
    </nav>
  );
}
