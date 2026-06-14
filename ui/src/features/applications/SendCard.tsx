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
  application?: Record<string, unknown>;
  onSent: () => void;
}

function issueMessages(value: unknown): string[] {
  return asArray<unknown>(value).map((item) => {
    if (typeof item === "string") return item;
    const record =
      item && typeof item === "object" ? (item as Record<string, unknown>) : {};
    return asString(record.message ?? record.code, "Problème détecté");
  });
}

function hasPlaceholder(text: unknown): boolean {
  const value = asString(text, "");
  return /\{\{|\}\}|\bTODO\b|\bA_COMPLETER\b|\[.+?\]/i.test(value);
}

/** Email sending: simulation preflight first, then explicit confirmed real send. */
export function SendCard({ applicationId, application, onSent }: SendCardProps) {
  const { notify } = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);

  const preflight = useAction(() => applicationsApi.send(applicationId, true));

  const send = useAction(() => applicationsApi.send(applicationId, false), {
    onSuccess: () => {
      setConfirmOpen(false);
      notify("Candidature envoyée.", "success");
      onSent();
    },
    onError: () => setConfirmOpen(false),
  });

  const draft = preflight.result ? unwrap(preflight.result) : null;
  const problems = draft ? issueMessages(draft.problems ?? draft.issues) : [];
  const preflightReady = asString(draft?.status) === "dry_run_ready";
  const placeholderBlocked =
    hasPlaceholder(application?.cover_letter_body) ||
    hasPlaceholder(application?.message_version);
  const canSend =
    Boolean(draft) && preflightReady && problems.length === 0 && !placeholderBlocked;

  return (
    <Card title="Envoi par email">
      <div className="stack">
        <p className="small muted">
          Lancez d'abord une simulation : FastJob vérifie le destinataire, le
          sujet, les pièces jointes et les problèmes détectés sans rien envoyer.
        </p>
        <div className="row-wrap">
          <Button
            variant="outline"
            busy={preflight.pending}
            onClick={() => void preflight.run()}
          >
            Simuler et vérifier
          </Button>
          <Button disabled={!canSend} onClick={() => setConfirmOpen(true)}>
            Envoyer réellement
          </Button>
        </div>
        {!draft && (
          <RiskBanner kinds={["email"]} tone="info">
            Aucun email réel ne peut partir avant cette simulation.
          </RiskBanner>
        )}
        {placeholderBlocked && (
          <RiskBanner kinds={["email"]} tone="danger">
            Cette candidature contient encore un placeholder. Corrigez la lettre
            ou le message avant tout envoi réel.
          </RiskBanner>
        )}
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
                  value: asArray(draft.attachments).length || "-",
                },
              ]}
            />
            {problems.length > 0 && (
              <RiskBanner kinds={["email"]} tone="danger">
                Problèmes détectés : {problems.join(" · ")}
              </RiskBanner>
            )}
            <details>
              <summary className="small">Détail du brouillon</summary>
              <pre
                className="mono prewrap small"
                style={{ maxHeight: 220, overflow: "auto" }}
              >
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
              La simulation est prête et n'a signalé aucun blocage. Vérifiez une
              dernière fois le destinataire et le contenu.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </Card>
  );
}
