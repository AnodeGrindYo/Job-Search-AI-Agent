import { useState } from "react";
import { systemApi } from "../../api/endpoints/system";
import { workspaceApi } from "../../api/endpoints/workspace";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asRecord, asString, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";

/** Product configuration view + account info + API health. */
export function SettingsPage() {
  const { me, logout } = useAuth();
  const { notify } = useToast();
  const settingsQuery = useQuery(() => systemApi.settings(), []);
  const healthQuery = useQuery(() => systemApi.health(), []);
  const [confirmReset, setConfirmReset] = useState(false);

  const reset = useAction(() => workspaceApi.reset(), {
    onSuccess: () => {
      notify("Espace réinitialisé.", "success");
      window.location.assign("/");
    },
  });

  return (
    <>
      <PageHeader
        title="Réglages"
        subtitle="Configuration visible du produit et état de votre compte."
      />
      <div className="stack">
        <div className="grid-2">
          <Card title="Votre compte">
            <div className="stack">
              <KeyValueList
                items={[
                  { label: "Nom", value: asString(me?.display_name) },
                  { label: "Email", value: asString(me?.email) },
                  {
                    label: "Connexion",
                    value:
                      me?.auth_mode === "local_dev"
                        ? "Mode local (développement)"
                        : "Clé d'accès beta",
                  },
                  { label: "Administrateur", value: me?.is_admin ? "Oui" : "Non" },
                  {
                    label: "Onboarding",
                    value: me?.onboarding_complete ? "Terminé " : "À compléter",
                  },
                  {
                    label: "Automatisation",
                    value: me?.automation_allowed
                      ? "Autorisée "
                      : "Bloquée (profil ou consentements incomplets)",
                  },
                ]}
              />
              {!me?.is_local_dev && (
                <div>
                  <Button variant="outline" onClick={() => void logout()}>
                    Se déconnecter
                  </Button>
                </div>
              )}
            </div>
          </Card>

          <Card
            title="État de l'API"
            actions={
              <StatusBadge
                status={healthQuery.error ? "error" : asRecord(healthQuery.data).status ?? "ok"}
              />
            }
          >
            <AsyncView
              loading={healthQuery.loading}
              error={healthQuery.error}
              data={healthQuery.data}
              onRetry={healthQuery.refetch}
            >
              {(payload) => (
                <KeyValueList
                  items={Object.entries(asRecord(payload)).map(([key, value]) => ({
                    label: key.split("_").join(" "),
                    value: String(value ?? "—"),
                  }))}
                />
              )}
            </AsyncView>
          </Card>
        </div>

        <Card title="Configuration du produit">
          <AsyncView
            loading={settingsQuery.loading}
            error={settingsQuery.error}
            data={settingsQuery.data}
            onRetry={settingsQuery.refetch}
          >
            {(payload) => {
              const settings = unwrap(payload);
              return (
                <dl className="kv">
                  {Object.entries(settings).map(([key, value]) => (
                    <div key={key} style={{ display: "contents" }}>
                      <dt>{key.split("_").join(" ")}</dt>
                      <dd className="prewrap">
                        {typeof value === "object" && value !== null
                          ? JSON.stringify(value, null, 1)
                          : String(value ?? "—")}
                      </dd>
                    </div>
                  ))}
                </dl>
              );
            }}
          </AsyncView>
        </Card>

        <Card title="Réinitialiser mon espace">
          <div className="stack">
            <p className="small muted">
              Repartir d'un espace vide, par exemple pour tester : FastJob efface
              votre profil, votre CV, les offres collectées, les candidatures et
              les analyses, puis relance l'onboarding. Vous restez connecté.
              Cette action est irréversible.
            </p>
            {reset.error && (
              <p className="small text-danger">{reset.error.message}</p>
            )}
            <div>
              <Button variant="outline" onClick={() => setConfirmReset(true)}>
                Réinitialiser mon espace
              </Button>
            </div>
          </div>
        </Card>
      </div>

      {confirmReset && (
        <ConfirmDialog
          title="Réinitialiser tout votre espace ?"
          confirmLabel="Tout réinitialiser"
          tone="danger"
          pending={reset.pending}
          onConfirm={() => void reset.run()}
          onCancel={() => setConfirmReset(false)}
        >
          <RiskBanner kinds={[]} tone="danger">
            Profil, CV, offres collectées, candidatures et analyses seront
            effacés. Vous resterez connecté et l'onboarding redémarrera.
          </RiskBanner>
        </ConfirmDialog>
      )}
    </>
  );
}
