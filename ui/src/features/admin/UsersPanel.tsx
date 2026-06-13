import { useState } from "react";
import { adminConsoleApi } from "../../api/endpoints/adminConsole";
import { authApi } from "../../api/endpoints/auth";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { TextField } from "../../components/ui/Field";
import { Modal } from "../../components/ui/Modal";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asString, pickList, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Beta accounts: create users, issue tokens, enable/disable, revoke sessions. */
export function UsersPanel() {
  const { notify } = useToast();
  const usersQuery = useQuery(() => adminConsoleApi.users(), []);

  const [newEmail, setNewEmail] = useState("");
  const [newName, setNewName] = useState("");
  const [tokenEmail, setTokenEmail] = useState("");
  const [issuedToken, setIssuedToken] = useState<string | null>(null);

  const createUser = useAction(
    () => authApi.createUser(newEmail, newName),
    {
      onSuccess: () => {
        notify("Compte beta créé ✓", "success");
        setNewEmail("");
        setNewName("");
        usersQuery.refetch();
      },
    },
  );

  const createToken = useAction(
    () => authApi.createSession(tokenEmail, "beta-ui"),
    {
      onSuccess: (result) => {
        const token = asString(unwrap(result).token ?? (result as Record<string, unknown>).token, "");
        setIssuedToken(token || null);
      },
    },
  );

  const toggleUser = useAction(
    (userId: number, enable: boolean) =>
      enable
        ? adminConsoleApi.enableUser(userId)
        : adminConsoleApi.disableUser(userId),
    {
      onSuccess: () => {
        notify("Compte mis à jour ✓", "success");
        usersQuery.refetch();
      },
    },
  );

  const revokeSessions = useAction(
    (userId: number) => adminConsoleApi.revokeUserSessions(userId),
    { onSuccess: () => notify("Sessions révoquées ✓", "success") },
  );

  const users = pickList<Record<string, unknown>>(usersQuery.data, "users");

  return (
    <div className="stack">
      <div className="grid-2">
        <Card title="Créer un compte beta">
          <div className="stack">
            <TextField
              label="Email"
              type="email"
              value={newEmail}
              onChange={(event) => setNewEmail(event.target.value)}
            />
            <TextField
              label="Nom affiché"
              value={newName}
              onChange={(event) => setNewName(event.target.value)}
            />
            {createUser.error && (
              <p className="small text-danger">{createUser.error.message}</p>
            )}
            <div>
              <Button
                busy={createUser.pending}
                disabled={!newEmail.trim() || !newName.trim()}
                onClick={() => void createUser.run()}
              >
                ＋ Créer le compte
              </Button>
            </div>
          </div>
        </Card>

        <Card title="Générer une clé d'accès">
          <div className="stack">
            <TextField
              label="Email du compte"
              type="email"
              value={tokenEmail}
              onChange={(event) => setTokenEmail(event.target.value)}
            />
            {createToken.error && (
              <p className="small text-danger">{createToken.error.message}</p>
            )}
            <div>
              <Button
                busy={createToken.pending}
                disabled={!tokenEmail.trim()}
                onClick={() => void createToken.run()}
              >
                🔑 Générer la clé
              </Button>
            </div>
          </div>
        </Card>
      </div>

      <Card title="Comptes">
        <AsyncView
          loading={usersQuery.loading}
          error={usersQuery.error}
          data={usersQuery.data}
          onRetry={usersQuery.refetch}
          isEmpty={() => users.length === 0}
          emptyTitle="Aucun compte"
        >
          {() => (
            <DataTable
              rows={users}
              rowKey={(row) => asString(row.user_id ?? row.id, "?")}
              columns={[
                {
                  key: "user",
                  header: "Utilisateur",
                  render: (row) => (
                    <div className="stack-sm" style={{ gap: 2 }}>
                      <strong>{asString(row.display_name)}</strong>
                      <span className="small muted">{asString(row.email)}</span>
                    </div>
                  ),
                },
                {
                  key: "status",
                  header: "Statut",
                  render: (row) => <StatusBadge status={row.status} />,
                },
                {
                  key: "admin",
                  header: "Admin",
                  render: (row) => (row.is_admin ? "Oui" : "—"),
                },
                {
                  key: "actions",
                  header: "",
                  render: (row) => {
                    const userId = asNumber(row.user_id ?? row.id);
                    if (userId === null) {
                      return null;
                    }
                    const active = asString(row.status) === "active";
                    return (
                      <div className="row" style={{ gap: 6 }}>
                        <Button
                          size="sm"
                          variant="outline"
                          busy={toggleUser.pending}
                          onClick={() => void toggleUser.run(userId, !active)}
                        >
                          {active ? "Désactiver" : "Activer"}
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          busy={revokeSessions.pending}
                          onClick={() => void revokeSessions.run(userId)}
                        >
                          Révoquer les sessions
                        </Button>
                      </div>
                    );
                  },
                },
              ]}
            />
          )}
        </AsyncView>
      </Card>

      {issuedToken && (
        <Modal title="Clé d'accès générée" onClose={() => setIssuedToken(null)}>
          <div className="stack">
            <div className="risk-banner">
              <span aria-hidden>🔑</span>
              <span>
                Cette clé n'est affichée qu'une seule fois. Transmettez-la de
                façon sécurisée.
              </span>
            </div>
            <code className="mono prewrap" style={{ padding: 12, display: "block" }}>
              {issuedToken}
            </code>
            <Button
              variant="outline"
              onClick={() => {
                void navigator.clipboard.writeText(issuedToken);
                notify("Clé copiée dans le presse-papiers ✓", "success");
              }}
            >
              📋 Copier
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
