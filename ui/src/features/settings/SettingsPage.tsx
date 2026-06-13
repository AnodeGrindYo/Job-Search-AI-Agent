import { systemApi } from "../../api/endpoints/system";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useQuery } from "../../hooks/useQuery";
import { asRecord, asString, unwrap } from "../../lib/format";
import { useAuth } from "../../state/AuthContext";

/** Product configuration view + account info + API health. */
export function SettingsPage() {
  const { me, logout } = useAuth();
  const settingsQuery = useQuery(() => systemApi.settings(), []);
  const healthQuery = useQuery(() => systemApi.health(), []);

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
                    value: me?.onboarding_complete ? "Terminé ✓" : "À compléter",
                  },
                  {
                    label: "Automatisation",
                    value: me?.automation_allowed
                      ? "Autorisée ✓"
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
      </div>
    </>
  );
}
