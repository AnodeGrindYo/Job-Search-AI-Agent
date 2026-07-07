import { gameApi } from "../../api/endpoints/game";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { ToggleField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asRecord } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Explicit consent switches gating every sensitive automation behaviour. */
export function ConsentCard() {
  const { notify } = useToast();
  const query = useQuery(() => gameApi.consent(), [], {
    cacheKey: "game.consent",
  });

  const save = useAction(
    (key: string, value: boolean) => gameApi.saveConsent({ [key]: value }),
    {
      onSuccess: () => {
        notify("Consentement mis à jour ", "success");
        query.refresh();
      },
    },
  );

  return (
    <Card title="Vos autorisations">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
      >
        {(payload) => {
          const consent = asRecord(payload);
          return (
            <div className="stack">
              <p className="small muted">
                FastJob ne fait rien de sensible sans votre accord explicite.
                Ces interrupteurs sont vérifiés avant chaque action.
              </p>
              <ToggleField
                label="Autoriser l'automatisation"
                hint="Le moteur peut enchaîner les étapes (collecte, tri, préparation)."
                checked={consent.automation_permission === true}
                onChange={(checked) => void save.run("automation_permission", checked)}
              />
              <ToggleField
                label="Autoriser les envois réels"
                hint="Emails de candidature et relances réellement expédiés."
                checked={consent.send_permission === true}
                onChange={(checked) => void save.run("send_permission", checked)}
              />
              <ToggleField
                label="Utiliser mes données réelles"
                hint="Sinon, FastJob reste en données de démonstration."
                checked={consent.real_data_permission === true}
                onChange={(checked) => void save.run("real_data_permission", checked)}
              />
              {save.error && (
                <p className="small text-danger">{save.error.message}</p>
              )}
            </div>
          );
        }}
      </AsyncView>
    </Card>
  );
}
