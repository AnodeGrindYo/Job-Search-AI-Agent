import { Link } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { Button } from "../ui/Button";
import { WorkflowStatusPill } from "./WorkflowStatusPill";

/** Sticky top bar: brand (mobile), live workflow status, current user, logout. */
export function TopBar() {
  const { me, logout } = useAuth();

  return (
    <header className="topbar">
      <Link to="/" className="topbar__brand">
        <span className="brand-mark">F</span>
        FastJob
      </Link>
      <span className="spacer" />
      <WorkflowStatusPill />
      <span className="small muted truncate" style={{ maxWidth: 160 }}>
        {me?.display_name || me?.email || (me?.is_local_dev ? "Mode local" : "")}
      </span>
      {!me?.is_local_dev && (
        <Button variant="outline" size="sm" onClick={() => void logout()}>
          Déconnexion
        </Button>
      )}
    </header>
  );
}
