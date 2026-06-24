import { useState } from "react";
import { systemApi } from "../../api/endpoints/system";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asRecord, asString, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useToast } from "../../state/ToastContext";
import { clearAssistantConversation } from "../assistant/conversationStore";

export function SettingsPage() {
  const { me, logout, refreshMe } = useAuth();
  const { notify } = useToast();
  const [confirmReset, setConfirmReset] = useState(false);
  const settingsQuery = useQuery(() => systemApi.settings(), []);
  const healthQuery = useQuery(() => systemApi.health(), []);

  const resetWorkspace = useAction(() => systemApi.resetWorkspace(), {
    onSuccess: async () => {
      setConfirmReset(false);
      if (me?.user_id) {
        clearAssistantConversation(me.user_id);
      }
      await refreshMe();
      window.dispatchEvent(new Event("fastjob:workspace-reset"));
      notify("Dossier reinitialise. Le token d'acces a ete conserve.", "success");
    },
    onError: (error) => notify(error.message, "error"),
  });

  return (
    <>
      <PageHeader
        title="Reglages"
        subtitle="Configuration visible du produit et etat de votre compte."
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
                        ? "Mode local (developpement)"
                        : "Cle d'acces beta",
                  },
                  { label: "Administrateur", value: me?.is_admin ? "Oui" : "Non" },
                  {
                    label: "Onboarding",
                    value: me?.onboarding_complete ? "Termine" : "A completer",
                  },
                  {
                    label: "Automatisation",
                    value: me?.automation_allowed
                      ? "Autorisee"
                      : "Bloquee (profil ou consentements incomplets)",
                  },
                ]}
              />
              <div className="row-wrap">
                {!me?.is_local_dev && (
                  <Button variant="outline" onClick={() => void logout()}>
                    Se deconnecter
                  </Button>
                )}
                <Button
                  variant="danger"
                  busy={resetWorkspace.pending}
                  onClick={() => setConfirmReset(true)}
                >
                  Supprimer mes donnees
                </Button>
              </div>
              <p className="small muted">
                Cette action supprime vos donnees de travail et conserve votre acces au compte.
              </p>
            </div>
          </Card>

          <Card
            title="Etat de l'API"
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
                    value: String(value ?? "-"),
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
                          : String(value ?? "-")}
                      </dd>
                    </div>
                  ))}
                </dl>
              );
            }}
          </AsyncView>
        </Card>
      </div>
      {confirmReset && (
        <ConfirmDialog
          title="Supprimer vos donnees FastJob ?"
          tone="danger"
          confirmLabel="Supprimer mes donnees"
          pending={resetWorkspace.pending}
          onCancel={() => setConfirmReset(false)}
          onConfirm={() => void resetWorkspace.run()}
        >
          <div className="stack">
            <p>
              FastJob va supprimer votre dossier de travail : profil, CV,
              candidatures, historiques, usages LLM, journaux et preferences
              lies a votre compte.
            </p>
            <p className="small muted">
              Votre compte et votre token d'acces sont conserves pour que vous
              puissiez repartir de zero sans redemander une invitation.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </>
  );
}
