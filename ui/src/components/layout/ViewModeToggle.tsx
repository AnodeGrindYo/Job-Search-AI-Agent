import { useViewMode } from "../../state/ViewModeContext";
import { Icon } from "../ui/Icon";

/**
 * Switch between the simple agent-led view (default) and the advanced view
 * that reveals inspection/operator surfaces. Placed in the navigation so the
 * choice stays explicit and reversible.
 */
export function ViewModeToggle() {
  const { advanced, toggle } = useViewMode();

  return (
    <button
      type="button"
      className={advanced ? "viewmode-toggle is-on" : "viewmode-toggle"}
      onClick={toggle}
      aria-pressed={advanced}
      title={
        advanced
          ? "Masquer les ecrans avances (sources, statistiques, exports)"
          : "Afficher les ecrans avances pour inspecter et reprendre le controle"
      }
    >
      <Icon name="settings" size={16} />
      <span className="viewmode-toggle__label">
        {advanced ? "Mode avance active" : "Mode avance"}
      </span>
      <span className="viewmode-toggle__state" aria-hidden="true" />
    </button>
  );
}
