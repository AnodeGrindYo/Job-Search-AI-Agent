import { NavLink } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { useViewMode } from "../../state/ViewModeContext";
import { Icon } from "../ui/Icon";
import { visibleGroups } from "./navConfig";
import { ViewModeToggle } from "./ViewModeToggle";

interface MobileMenuProps {
  onClose: () => void;
}

/** Full navigation drawer for mobile (opened from the bottom bar). */
export function MobileMenu({ onClose }: MobileMenuProps) {
  const { me } = useAuth();
  const { advanced } = useViewMode();
  const groups = visibleGroups(
    Boolean(me?.is_admin),
    advanced,
    Boolean(me?.onboarding_complete),
  );

  return (
    <div className="mobile-menu" onClick={onClose}>
      <div
        className="mobile-menu__panel"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="sidenav__brand">
          <span className="brand-mark">F</span>
          FastJob
        </div>
        {groups.map((group) => (
          <div key={group.label} className="sidenav__group">
            <div className="sidenav__group-label">{group.label}</div>
            {group.items.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                onClick={onClose}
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
        <div className="mobile-menu__footer">
          <ViewModeToggle />
        </div>
      </div>
    </div>
  );
}
