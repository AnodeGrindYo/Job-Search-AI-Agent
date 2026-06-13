import { useState } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { asArray, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface SendCardProps {
  applicationId: number;
  onSent: () => void;
}

/** Email sending: dry-run preflight first, then explicit confirmed real send. */
export function SendCard({ applicationId, onSent }: SendCardProps) {
  const { notify } = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);

  const preflight = useAction(() => applicationsApi.send(applicationId, true));

  const send = useAction(() => applicationsApi.send(applicationId, false), {
    onSuccess: () => {
      setConfirmOpen(false);
      notify("Candidature envoyée ✓", "success");
      onSent();
    },
    onError: () => setConfirmOpen(false),
  });

  const draft = preflight.result ? unwrap(preflight.result) : null;
  const problems = draft ? asArray<string>(draft.problems ?? draft.issues) : [];

  return (
    <Card title="Envoi par email">
      <div className="stack">
        <p className="small muted">
          Vérifiez d'abord le brouillon (destinataire, sujet, problèmes
          détectés), puis envoyez en toute connaissance.
        </p>
        <div className="row-wrap">
          <Button
            variant="outline"
            busy={preflight.pending}
            onClick={() => void preflight.run()}
          >
            🔎 Vérifier le brouillon (dry-run)
          </Button>
          <Button onClick={() => setConfirmOpen(true)}>📨 Envoyer…</Button>
        </div>
        {preflight.error && (
          <p className="small text-danger">{preflight.error.message}</p>
        )}
        {send.error && <p className="small text-danger">{send.error.message}</p>}
        {draft && (
          <div className="stack-sm">
            <KeyValueList
              items={[
                {
                  label: "Destinataire",
                  value: asString(draft.recipient ?? draft.to ?? draft.email_to),
                },
                { label: "Sujet", value: asString(draft.subject) },
                {
                  label: "Pièces jointes",
                  value: asArray(draft.attachments).length || "—",
                },
              ]}
            />
            {problems.length > 0 && (
              <RiskBanner kinds={["email"]} tone="danger">
                Problèmes détectés : {problems.map(String).join(" · ")}
              </RiskBanner>
            )}
            <details>
              <summary className="small">Détail du brouillon</summary>
              <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
                {JSON.stringify(draft, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>

      {confirmOpen && (
        <ConfirmDialog
          title="Envoyer cette candidature par email ?"
          confirmLabel="Envoyer maintenant"
          tone="danger"
          pending={send.pending}
          onConfirm={() => void send.run()}
          onCancel={() => setConfirmOpen(false)}
        >
          <div className="stack-sm">
            <RiskBanner kinds={["email"]} tone="danger">
              Un email réel sera envoyé via votre SMTP configuré. Cette action
              est visible par le recruteur et ne peut pas être annulée.
            </RiskBanner>
            <p className="small">
              Conseil : lancez d'abord la vérification dry-run pour contrôler le
              destinataire et le contenu.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </Card>
  );
}
