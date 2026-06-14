import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/http";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/Field";
import { useAuth } from "../../state/AuthContext";

/** Token-based sign-in screen (private beta access). */
export function LoginPage() {
  const { loginWithToken, error: bootError, refreshMe } = useAuth();
  const [token, setToken] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!token.trim()) {
      setError("Saisissez votre clé d'accès.");
      return;
    }
    setPending(true);
    setError(null);
    try {
      await loginWithToken(token);
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 401
          ? "Clé d'accès invalide ou expirée."
          : err instanceof ApiError
            ? err.message
            : "Connexion impossible.",
      );
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="login-screen">
      <form className="login-card" onSubmit={onSubmit}>
        <div className="row">
          <span className="brand-mark" style={{ width: 38, height: 38, fontSize: 20 }}>
            F
          </span>
          <div>
            <h1 style={{ fontSize: "1.4rem" }}>FastJob</h1>
            <p className="small muted">Votre recherche d'emploi en pilote automatique</p>
          </div>
        </div>
        <p className="small">
          FastJob trouve les offres, adapte votre CV, rédige vos lettres et suit
          vos candidatures - par centaines, sans jamais rien envoyer sans votre
          accord.
        </p>
        <TextField
          label="Clé d'accès"
          type="password"
          placeholder="Collez votre clé d'accès beta"
          value={token}
          onChange={(event) => setToken(event.target.value)}
          autoFocus
        />
        {(error || bootError) && (
          <p className="small text-danger" role="alert">
            {error ?? bootError}
          </p>
        )}
        <Button type="submit" busy={pending}>
          Se connecter
        </Button>
        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={() => void refreshMe()}
        >
          Réessayer en mode local
        </button>
        <p className="small muted">
          Pas encore de clé ? L'accès est sur invitation pendant la beta privée.
        </p>
      </form>
    </div>
  );
}
