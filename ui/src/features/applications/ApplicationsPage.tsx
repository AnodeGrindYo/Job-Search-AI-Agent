import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import { useRealtimeEffect } from "../../state/RealtimeContext";
import { asNumber, asRecord, asString, formatDate, pickList } from "../../lib/format";
import { APPLICATION_STATUSES, statusLabel } from "./applicationStatus";
import { LetterBatchModal } from "./LetterBatchModal";

const PAGE_SIZE = 25;

export function ApplicationsPage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [batchOpen, setBatchOpen] = useState(false);

  const query = useQuery(
    () =>
      applicationsApi.list({
        status: status || undefined,
        sort: "id",
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [status, offset],
  );

  useRealtimeEffect(
    (event) => event.channel === "applications",
    () => query.refresh(),
  );

  const applications = pickList<Record<string, unknown>>(query.data, "applications");
  const total = asNumber(asRecord(query.data).total);

  return (
    <>
      <PageHeader
        title="Candidatures"
        subtitle="Votre pipeline complet: brouillons, envois, relances et reponses."
        actions={
          <>
            <Link to="/" className="btn btn--outline">
              Retour a l'assistant
            </Link>
            <Button variant="outline" onClick={() => setBatchOpen(true)}>
              Generer les lettres en lot
            </Button>
          </>
        }
      />
      <div className="stack">
        <div className="card" style={{ padding: 14 }}>
          <div className="form-grid">
            <SelectField
              label="Statut"
              value={status}
              onChange={(event) => {
                setOffset(0);
                setStatus(event.target.value);
              }}
            >
              <option value="">Tous</option>
              {APPLICATION_STATUSES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </SelectField>
          </div>
        </div>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => applications.length === 0}
          emptyTitle="Aucune candidature pour ce filtre"
          emptyHint="Postulez depuis une offre compatible ou lancez l'auto-pilote."
        >
          {() => (
            <div className="card" style={{ padding: 8 }}>
              <DataTable
                rows={applications}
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
                            `Spontanee - ${asString(row.company_name, "?")}`}
                        </strong>
                        <span className="small muted">
                          {asString(row.company_name, "")}
                        </span>
                      </div>
                    ),
                  },
                  {
                    key: "status",
                    header: "Statut",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "type",
                    header: "Canal",
                    render: (row) => asString(row.application_type ?? row.channel, "-"),
                  },
                  {
                    key: "letter",
                    header: "Lettre",
                    render: (row) => (asString(row.cover_letter_body, "") ? "Oui" : "-"),
                  },
                  {
                    key: "followups",
                    header: "Relances",
                    render: (row) => asString(row.followup_count, "0"),
                  },
                  {
                    key: "applied",
                    header: "Envoyee le",
                    render: (row) => formatDate(row.applied_at),
                  },
                  {
                    key: "result",
                    header: "Resultat",
                    render: (row) =>
                      asString(row.result, "") ? (
                        <StatusBadge status={row.result} />
                      ) : (
                        <span className="muted">-</span>
                      ),
                  },
                ]}
              />
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={applications.length}
                total={total}
                onChange={setOffset}
              />
            </div>
          )}
        </AsyncView>
      </div>
      {batchOpen && <LetterBatchModal onClose={() => setBatchOpen(false)} />}
    </>
  );
}

export { statusLabel };
