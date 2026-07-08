import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/http";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/Field";
import { useAuth } from "../../state/AuthContext";

/** Token-based sign-in screen for invited FastJob users. */
export function LoginPage() {
  const { loginWithToken, error: bootError } = useAuth();
  const [token, setToken] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!token.trim()) {
      setError("Saisissez votre cle d'acces.");
      return;
    }
    setPending(true);
    setError(null);
    try {
      await loginWithToken(token);
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 401
          ? "Cle d'acces invalide ou expiree."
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
        <input
          type="text"
          name="username"
          value="fastjob-beta-access"
          autoComplete="username"
          readOnly
          hidden
        />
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
          FastJob trouve les offres, adapte votre CV, redige vos lettres et suit
          vos candidatures, sans jamais rien envoyer sans votre accord.
        </p>
        <TextField
          label="Cle d'acces"
          type="password"
          placeholder="Collez votre cle d'acces beta"
          value={token}
          onChange={(event) => setToken(event.target.value)}
          autoComplete="current-password"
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
        <p className="small muted">
          Pas encore de cle ? L'acces est sur invitation pendant la beta privee.
        </p>
      </form>
    </div>
  );
}
