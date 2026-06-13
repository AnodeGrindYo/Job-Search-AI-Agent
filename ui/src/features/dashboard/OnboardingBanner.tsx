import { Link } from "react-router-dom";
import { useAuth } from "../../state/AuthContext";

/** Invites the user to finish onboarding while automation is gated. */
export function OnboardingBanner() {
  const { me } = useAuth();
  if (!me || me.onboarding_complete !== false) {
    return null;
  }

  return (
    <div className="risk-banner risk-banner--info" style={{ marginBottom: 16 }}>
      <span aria-hidden>🧭</span>
      <div className="stack-sm" style={{ gap: 4 }}>
        <strong>Terminez votre profil pour activer l'automatisation</strong>
        <span>
          Quelques questions suffisent pour que FastJob candidate à votre place
          avec des dossiers vraiment personnalisés.{" "}
          <Link to="/onboarding">Reprendre l'onboarding →</Link>
        </span>
      </div>
    </div>
  );
}
