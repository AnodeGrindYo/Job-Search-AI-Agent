import { useState } from "react";
import { systemApi } from "../../api/endpoints/system";
import { PageHeader } from "../../components/layout/PageHeader";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache, useQuery } from "../../hooks/useQuery";
import { asRecord, asString, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";
import { useViewMode } from "../../state/ViewModeContext";
import { useToast } from "../../state/ToastContext";
import { clearAssistantConversation } from "../assistant/conversationStore";

function publicDisplayName(value: string | null | undefined): string {
  const name = (value ?? "").trim();
  const normalized = name.toLowerCase();
  if (
    !name ||
    normalized === "testeur" ||
    normalized.startsWith("testeur ") ||
    normalized.startsWith("testeur-") ||
    normalized.startsWith("testeur_")
  ) {
    return "Non renseigne";
  }
  return name;
}

function productFacts(settingsPayload: unknown) {
  const settings = unwrap(settingsPayload);
  const app = asRecord(settings.app);
  const runtime = asRecord(settings.runtime);
  const crawler = asRecord(runtime.crawler);
  const llm = asRecord(runtime.llm);
  const scope = asRecord(runtime.scope);
  const workflowDefaults = asRecord(settings.workflow_defaults);
  return [
    { label: "Produit", value: asString(app.name, "FastJob") },
    { label: "Version", value: asString(app.version, "-") },
    { label: "Acces", value: "Application web FastJob avec acces securise" },
    { label: "Donnees", value: "Dossier utilisateur gere par le serveur FastJob" },
    { label: "Recherche", value: asString(crawler.primary_backend, "Agent FastJob") },
    { label: "Analyse", value: asString(llm.primary_model, "Modele configure") },
    {
      label: "Teletravail",
      value: scope.include_full_remote === true ? "Inclus dans la recherche" : "Selon vos preferences",
    },
    {
      label: "Automatisation",
      value: asRecord(workflowDefaults.start_payload).dry_run === false
        ? "Actions reelles seulement avec vos autorisations"
        : "Preparation sans envoi par defaut",
    },
  ];
}

export function SettingsPage() {
  const { me, logout, refreshMe } = useAuth();
  const { advanced } = useViewMode();
  const { notify } = useToast();
  const [confirmReset, setConfirmReset] = useState(false);
  const settingsQuery = useQuery(() => systemApi.settings(), [], {
    cacheKey: "system.settings",
  });
  const healthQuery = useQuery(() => systemApi.health(), [], {
    cacheKey: "system.health",
  });

  const resetWorkspace = useAction(() => systemApi.resetWorkspace(), {
    onSuccess: async () => {
      setConfirmReset(false);
      if (me?.user_id) {
        clearAssistantConversation(me.user_id);
      }
      invalidateQueryCache();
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
        subtitle="Etat de votre compte, acces et limites de securite."
      />
      <div className="stack">
        <div className="grid-2">
          <Card title="Votre compte">
            <div className="stack">
              <KeyValueList
                items={[
                  { label: "Nom", value: publicDisplayName(me?.display_name) },
                  { label: "Email", value: asString(me?.email) },
                  {
                    label: "Connexion",
                    value: me?.auth_mode === "bearer_token" ? "Cle d'acces beta" : "Session",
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
                status={
                  healthQuery.error
                    ? "error"
                    : healthQuery.loading
                      ? "verification"
                      : asRecord(healthQuery.data).status ?? "ok"
                }
              />
            }
          >
            <div className="stack">
              <KeyValueList
                items={
                  healthQuery.data
                    ? Object.entries(asRecord(healthQuery.data)).map(([key, value]) => ({
                        label: key.split("_").join(" "),
                        value: String(value ?? "-"),
                      }))
                    : [
                        {
                          label: "Statut",
                          value: healthQuery.error
                            ? healthQuery.error.message
                            : "Verification en cours",
                        },
                      ]
                }
              />
              {healthQuery.error && (
                <Button variant="outline" onClick={healthQuery.refetch}>
                  Reessayer
                </Button>
              )}
            </div>
          </Card>
        </div>

        {advanced && (
          <Card title="Configuration du produit">
            <div className="stack">
              <p className="muted">
                Parametres utiles pour comprendre ce que FastJob utilise sur ce
                compte. Les details techniques restent caches ici.
              </p>
              <KeyValueList items={productFacts(settingsQuery.data)} />
              {settingsQuery.error && (
                <Button variant="outline" onClick={settingsQuery.refetch}>
                  Recharger la configuration
                </Button>
              )}
            </div>
          </Card>
        )}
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
