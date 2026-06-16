import { NavLink } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { Icon } from "../ui/Icon";
import { visibleBottomNav } from "./navConfig";

interface BottomNavProps {
  onOpenMenu: () => void;
}

/** Mobile bottom navigation: primary destinations + full menu. */
export function BottomNav({ onOpenMenu }: BottomNavProps) {
  const { me } = useAuth();
  const items = visibleBottomNav(Boolean(me?.onboarding_complete));

  return (
    <nav className="bottomnav" aria-label="Navigation mobile">
      {items.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          end={item.path === "/"}
          className={({ isActive }) =>
            isActive ? "bottomnav__item active" : "bottomnav__item"
          }
        >
          <span className="bottomnav__icon">
            <Icon name={item.icon} size={20} />
          </span>
          {item.label}
        </NavLink>
      ))}
      <button type="button" className="bottomnav__item" onClick={onOpenMenu}>
        <span className="bottomnav__icon">
          <Icon name="menu" size={20} />
        </span>
        Menu
      </button>
    </nav>
  );
}
