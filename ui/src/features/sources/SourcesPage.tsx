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

/** Source catalog: every site FastJob crawls for openings. */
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

  return (
    <>
      <PageHeader
        title="Sources d'offres"
        subtitle="Job boards, pages carrières et agrégateurs surveillés par FastJob."
        actions={<Button onClick={() => setCreateOpen(true)}>＋ Ajouter une source</Button>}
      />
      <div className="stack">
        <div className="card" style={{ padding: 14 }}>
          <div className="form-grid">
            <SelectField
              label="Type"
              value={sourceType}
              onChange={(event) => {
                setOffset(0);
                setSourceType(event.target.value);
              }}
            >
              <option value="">Tous</option>
              {SOURCE_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </SelectField>
            <SelectField
              label="Statut"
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
        </div>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => sources.length === 0}
          emptyTitle="Aucune source"
          emptyHint="Ajoutez une source ou installez le catalogue de départ (page Découverte)."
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
                    header: "Source",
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
                    header: "Type",
                    render: (row) => asString(row.source_type),
                  },
                  {
                    key: "status",
                    header: "Statut",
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
