import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { sourcesApi } from "../../api/endpoints/sources";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, asString, formatPercent, pickList } from "../../lib/format";
import { SourceFormModal } from "./SourceFormModal";

const PAGE_SIZE = 25;

export const SOURCE_TYPES = [
  "job_board",
  "company_careers",
  "aggregator",
  "ats",
  "community",
  "other",
];

export const SOURCE_STATUSES = [
  "active",
  "seed",
  "pending",
  "inactive",
  "disabled",
  "broken",
];

const TYPE_LABELS: Record<string, string> = {
  job_board: "Plateformes emploi",
  company_careers: "Pages carrières",
  aggregator: "Agrégateurs",
  ats: "ATS",
  community: "Communautés",
  other: "Autres",
};

function sourceTypeLabel(type: unknown): string {
  return TYPE_LABELS[asString(type)] ?? asString(type, "Autres");
}

/** User-facing search strategy, with technical source details kept inspectable. */
export function SourcesPage() {
  const navigate = useNavigate();
  const [sourceType, setSourceType] = useState("");
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);

  const query = useQuery(
    () =>
      sourcesApi.list({
        source_type: sourceType || undefined,
        status: status || undefined,
        sort: "yield_score",
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [sourceType, status, offset],
  );

  const sources = pickList<Record<string, unknown>>(query.data, "sources");
  const total = asNumber(asRecord(query.data).total);
  const familyCounts = sources.reduce<Record<string, number>>((acc, source) => {
    const label = sourceTypeLabel(source.source_type);
    acc[label] = (acc[label] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <>
      <PageHeader
        title="Stratégie de recherche"
        subtitle="FastJob couvre plusieurs familles de plateformes, pages carrières et canaux spécialisés. Vous inspectez la couverture ; l'agent se charge de chercher."
        actions={<Button onClick={() => navigate("/autopilot")}>Confier ma recherche</Button>}
      />
      <div className="stack">
        <div className="grid-cards">
          {Object.entries(familyCounts).length > 0 ? (
            Object.entries(familyCounts).map(([label, count]) => (
              <div key={label} className="card" style={{ padding: 16 }}>
                <strong>{label}</strong>
                <p className="small muted">
                  {count} source(s) que l'agent peut utiliser dans son plan.
                </p>
              </div>
            ))
          ) : (
            <div className="card" style={{ padding: 16 }}>
              <strong>Couverture à initialiser</strong>
              <p className="small muted">
                Lancez une mission : FastJob préparera une stratégie large sans
                vous demander de saisir des URLs une par une.
              </p>
            </div>
          )}
        </div>

        <details className="disclosure">
          <summary>Détails techniques des sources</summary>
          <div className="card" style={{ padding: 14, marginTop: 12 }}>
            <div className="form-grid">
              <SelectField
                label="Famille"
                value={sourceType}
                onChange={(event) => {
                  setOffset(0);
                  setSourceType(event.target.value);
                }}
              >
                <option value="">Toutes</option>
                {SOURCE_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {sourceTypeLabel(type)}
                  </option>
                ))}
              </SelectField>
              <SelectField
                label="État technique"
                value={status}
                onChange={(event) => {
                  setOffset(0);
                  setStatus(event.target.value);
                }}
              >
                <option value="">Tous</option>
                {SOURCE_STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </SelectField>
            </div>
            <div style={{ marginTop: 12 }}>
              <Button variant="outline" onClick={() => setCreateOpen(true)}>
                Ajouter une source technique
              </Button>
            </div>
          </div>
        </details>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => sources.length === 0}
          emptyTitle="Aucune couverture inspectable"
          emptyHint="Vous pouvez quand même confier une mission : l'agent proposera le prochain essai."
        >
          {() => (
            <div className="card" style={{ padding: 8 }}>
              <DataTable
                rows={sources}
                rowKey={(row) => asString(row.id, "?")}
                onRowClick={(row) => navigate(`/sources/${row.id}`)}
                columns={[
                  {
                    key: "name",
                    header: "Source inspectable",
                    render: (row) => (
                      <div className="stack-sm" style={{ gap: 2 }}>
                        <strong>{asString(row.source_name)}</strong>
                        <span className="small muted truncate" style={{ maxWidth: 280 }}>
                          {asString(row.root_url, "")}
                        </span>
                      </div>
                    ),
                  },
                  {
                    key: "type",
                    header: "Famille",
                    render: (row) => sourceTypeLabel(row.source_type),
                  },
                  {
                    key: "status",
                    header: "État technique",
                    render: (row) => <StatusBadge status={row.status} />,
                  },
                  {
                    key: "openings",
                    header: "Offres",
                    render: (row) => asString(row.openings_count, "0"),
                  },
                  {
                    key: "success",
                    header: "Fiabilité",
                    render: (row) => formatPercent(row.success_rate),
                  },
                ]}
              />
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={sources.length}
                total={total}
                onChange={setOffset}
              />
            </div>
          )}
        </AsyncView>
      </div>

      {createOpen && (
        <SourceFormModal
          onClose={() => setCreateOpen(false)}
          onSaved={() => {
            setCreateOpen(false);
            query.refetch();
          }}
        />
      )}
    </>
  );
}
