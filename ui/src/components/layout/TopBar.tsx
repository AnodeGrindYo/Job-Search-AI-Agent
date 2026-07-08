import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";
import { Button } from "../ui/Button";
import { Icon } from "../ui/Icon";
import { CvLivePreviewPanel } from "./CvLivePreviewPanel";
import { WorkflowStatusPill } from "./WorkflowStatusPill";

function publicDisplayName(value: string | null | undefined): string {
  const name = (value ?? "").trim();
  if (!name) {
    return "";
  }
  const normalized = name.toLowerCase();
  if (
    normalized === "testeur" ||
    normalized.startsWith("testeur ") ||
    normalized.startsWith("testeur-") ||
    normalized.startsWith("testeur_")
  ) {
    return "";
  }
  return name;
}

/** Sticky top bar: brand (mobile), live workflow status, current user, logout. */
export function TopBar() {
  const { me, logout } = useAuth();
  const [cvPreviewOpen, setCvPreviewOpen] = useState(false);
  const displayName = publicDisplayName(me?.display_name);

  return (
    <header className="topbar">
      <Link to="/" className="topbar__brand">
        <span className="brand-mark">F</span>
        FastJob
      </Link>
      <span className="spacer" />
      <Button
        variant="outline"
        size="sm"
        className="btn--icon"
        title="Voir le CV en construction"
        aria-label="Voir le CV en construction"
        onClick={() => setCvPreviewOpen((value) => !value)}
      >
        <Icon name="cv" size={16} />
      </Button>
      <CvLivePreviewPanel
        open={cvPreviewOpen}
        onClose={() => setCvPreviewOpen(false)}
      />
      <WorkflowStatusPill />
      <span className="small muted truncate" style={{ maxWidth: 160 }}>
        {displayName}
      </span>
      {!me?.is_local_dev && (
        <Button variant="outline" size="sm" onClick={() => void logout()}>
          Déconnexion
        </Button>
      )}
    </header>
  );
}
