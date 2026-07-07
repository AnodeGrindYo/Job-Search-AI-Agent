import { useEffect, useState } from "react";
import { applicationsApi } from "../../api/endpoints/applications";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { asArray, asRecord, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

interface SendCardProps {
  applicationId: number;
  onSent: () => void;
}

function issueMessage(issue: unknown): string {
  if (typeof issue === "string") {
    return issue;
  }
  const record = asRecord(issue);
  const code = asString(record.code, "");
  const labels: Record<string, string> = {
    missing_cover_letter_body:
      "La lettre de motivation n'est pas encore renseignee.",
    missing_recipient_email:
      "Aucun email destinataire fiable n'est disponible pour cette candidature.",
    missing_sender_email:
      "Votre profil n'a pas encore d'email expediteur valide.",
    application_not_draft:
      "Cette candidature n'est plus au statut brouillon.",
    already_sent:
      "Cette candidature a deja ete envoyee par email.",
  };
  return labels[code] ?? asString(record.message ?? record.code, "Point a verifier");
}

/** Email sending: dry-run preflight first, then explicit confirmed real send. */
export function SendCard({ applicationId, onSent }: SendCardProps) {
  const { notify } = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [preflightSlow, setPreflightSlow] = useState(false);
  const [sendSlow, setSendSlow] = useState(false);

  const preflight = useAction(() => applicationsApi.send(applicationId, true));

  const send = useAction(() => applicationsApi.send(applicationId, false), {
    onSuccess: () => {
      setConfirmOpen(false);
      notify("Candidature envoyée ", "success");
      onSent();
    },
    onError: () => setConfirmOpen(false),
  });

  const draft = preflight.result ? unwrap(preflight.result) : null;
  const problems = draft
    ? asArray<unknown>(draft.problems ?? draft.issues).map(issueMessage)
    : [];
  const ready = draft?.status === "dry_run_ready" && problems.length === 0;

  useEffect(() => {
    if (!preflight.pending) {
      setPreflightSlow(false);
      return;
    }
    const timer = window.setTimeout(() => setPreflightSlow(true), 4000);
    return () => window.clearTimeout(timer);
  }, [preflight.pending]);

  useEffect(() => {
    if (!send.pending) {
      setSendSlow(false);
      return;
    }
    const timer = window.setTimeout(() => setSendSlow(true), 4000);
    return () => window.clearTimeout(timer);
  }, [send.pending]);

  return (
    <Card title="Envoi par email">
      <div className="stack">
        <p className="small muted">
          Verifiez d'abord le brouillon: destinataire, sujet et points bloquants
          eventuels. Aucun email n'est envoye pendant cette verification.
        </p>
        <div className="row-wrap">
          <Button
            variant="outline"
            busy={preflight.pending}
            onClick={() => void preflight.run()}
          >
            Verifier le brouillon
          </Button>
          <Button disabled={!ready} onClick={() => setConfirmOpen(true)}>
            Envoyer
          </Button>
        </div>
        {preflight.error && (
          <p className="small text-danger">{preflight.error.message}</p>
        )}
        {preflightSlow && (
          <RiskBanner kinds={["email"]} tone="info">
            La verification prend plus longtemps que prevu. Vous pouvez rester
            ici ou revenir au dossier; aucun email n'est envoye pendant cette
            etape.
          </RiskBanner>
        )}
        {send.error && <p className="small text-danger">{send.error.message}</p>}
        {sendSlow && (
          <RiskBanner kinds={["email"]} tone="info">
            L'envoi prend plus longtemps que prevu. Ne relancez pas l'action
            tout de suite: FastJob attend la reponse du serveur.
          </RiskBanner>
        )}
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
                A corriger avant envoi : {problems.join(" · ")}
              </RiskBanner>
            )}
            {ready && (
              <RiskBanner kinds={["email"]} tone="info">
                Brouillon pret. Vous pouvez lancer l'envoi apres validation.
              </RiskBanner>
            )}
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
              Conseil : lancez d'abord la verification pour controler le
              destinataire et le contenu.
            </p>
          </div>
        </ConfirmDialog>
      )}
    </Card>
  );
}
