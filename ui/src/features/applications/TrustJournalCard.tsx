import { useNavigate } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { Badge, statusTone } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { useQuery } from "../../hooks/useQuery";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { asString, formatDate, pickList } from "../../lib/format";
import { isIncompleteSend, isRealSend, statusLabel } from "./applicationStatus";

const JOURNAL_LIMIT = 100;

/**
 * Trust journal: the definitive ledger of what FastJob really sent on the
 * user's behalf. Simulations and drafts never appear here; an application that
 * was sent but still carries a placeholder is shown as "incomplète", never as
 * a clean send. This is the honest counterpart to the "rien sans votre accord"
 * promise.
 */
export function TrustJournalCard() {
  const navigate = useNavigate();
  const query = useQuery(
    () =>
      applicationsApi.list({
        sort: "applied_at",
        order: "desc",
        limit: JOURNAL_LIMIT,
      }),
    [],
  );

  useRealtimeEffect(
    (event) => event.channel === "applications",
    () => query.refresh(),
  );

  const all = pickList<Record<string, unknown>>(query.data, "applications");
  const sent = all.filter(isRealSend);

  return (
    <Card title="Journal de confiance">
      <div className="stack">
        <p className="small muted">
          Voici uniquement ce que FastJob a réellement envoyé en votre nom. Les
          simulations et les brouillons n'apparaissent pas ici.
        </p>
        {sent.length === 0 ? (
          <p className="small">
            Aucun envoi réel pour l'instant. Tant que vous ne validez pas un
            envoi, rien ne part.
          </p>
        ) : (
          <DataTable
            rows={sent}
            rowKey={(row) => asString(row.id, "?")}
            onRowClick={(row) => navigate(`/applications/${row.id}`)}
            columns={[
              {
                key: "target",
                header: "Cible",
                render: (row) => (
                  <div className="stack-sm" style={{ gap: 2 }}>
                    <strong>
                      {asString(row.opening_title, "") ||
                        `Spontanée - ${asString(row.company_name, "?")}`}
                    </strong>
                    <span className="small muted">
                      {asString(row.company_name, "")}
                    </span>
                  </div>
                ),
              },
              {
                key: "channel",
                header: "Canal",
                render: (row) =>
                  asString(row.application_type ?? row.channel, "email"),
              },
              {
                key: "sent_at",
                header: "Envoyée le",
                render: (row) => formatDate(row.applied_at ?? row.application_date),
              },
              {
                key: "state",
                header: "État",
                render: (row) =>
                  isIncompleteSend(row) ? (
                    <Badge tone="danger">Incomplète</Badge>
                  ) : (
                    <Badge tone={statusTone(row.status)}>
                      {statusLabel(row.status)}
                    </Badge>
                  ),
              },
            ]}
          />
        )}
      </div>
    </Card>
  );
}
