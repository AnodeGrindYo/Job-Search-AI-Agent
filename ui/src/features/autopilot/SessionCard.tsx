import { gameApi } from "../../api/endpoints/game";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Demo vs real mode switch + preference reset. */
export function SessionCard() {
  const { notify } = useToast();
  const query = useQuery(() => gameApi.session(), [], {
    cacheKey: "game.session",
  });

  const setMode = useAction(
    (mode: string) => gameApi.saveSession({ mode }),
    {
      onSuccess: () => {
        notify("Mode mis à jour ", "success");
        query.refresh();
      },
    },
  );

  const reset = useAction(
    () => gameApi.saveSession({ reset_game_preferences: true }),
    {
      onSuccess: () => {
        notify("Préférences d'affichage réinitialisées ", "success");
        query.refresh();
      },
    },
  );

  return (
    <Card title="Mode de fonctionnement">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {(payload) => {
          const session = asRecord(payload);
          const mode = asString(session.mode, "demo");
          return (
            <div className="stack">
              <div className="row-wrap">
                <span className="small muted">Mode actuel :</span>
                <Badge tone={mode === "real" ? "ok" : "info"}>
                  {mode === "real" ? "Données réelles" : "Démonstration"}
                </Badge>
              </div>
              <p className="small muted">
                En mode démonstration, vous explorez le produit sans risque. Le
                mode réel active vos vraies données et vos vraies candidatures.
              </p>
              <div className="row-wrap">
                <Button
                  variant={mode === "demo" ? "primary" : "outline"}
                  busy={setMode.pending}
                  onClick={() => void setMode.run("demo")}
                >
                  Mode démo
                </Button>
                <Button
                  variant={mode === "real" ? "primary" : "outline"}
                  busy={setMode.pending}
                  onClick={() => void setMode.run("real")}
                >
                  Mode réel
                </Button>
                <Button
                  variant="ghost"
                  busy={reset.pending}
                  onClick={() => void reset.run()}
                >
                  Réinitialiser l'affichage
                </Button>
              </div>
              {(setMode.error || reset.error) && (
                <p className="small text-danger">
                  {(setMode.error ?? reset.error)?.message}
                </p>
              )}
            </div>
          );
        }}
      </AsyncView>
    </Card>
  );
}
