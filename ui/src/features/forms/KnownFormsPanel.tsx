import { useState } from "react";
import { formsApi } from "../../api/endpoints/forms";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, asString, formatDateTime, pickList } from "../../lib/format";

const PAGE_SIZE = 25;

/** Library of already-analyzed ATS form templates. */
export function KnownFormsPanel() {
  const [offset, setOffset] = useState(0);
  const query = useQuery(
    () => formsApi.known({ limit: PAGE_SIZE, offset }),
    [offset],
  );

  const forms = pickList<Record<string, unknown>>(query.data, "templates", "forms");
  const total = asNumber(asRecord(query.data).total);

  return (
    <Card title="Formulaires appris">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => forms.length === 0}
        emptyTitle="Aucun formulaire appris"
        emptyHint="Analysez un formulaire pour enrichir la bibliothèque."
      >
        {() => (
          <>
            <DataTable
              rows={forms}
              rowKey={(row) => asString(row.id, "?")}
              columns={[
                { key: "id", header: "N°", render: (row) => asString(row.id) },
                {
                  key: "platform",
                  header: "Plateforme",
                  render: (row) => asString(row.platform),
                },
                {
                  key: "name",
                  header: "Nom",
                  render: (row) => asString(row.form_name ?? row.name),
                },
                {
                  key: "fields",
                  header: "Champs",
                  render: (row) =>
                    asString(row.field_count ?? row.fields_count, "—"),
                },
                {
                  key: "confidence",
                  header: "Confiance",
                  render: (row) => asString(row.confidence, "—"),
                },
                {
                  key: "date",
                  header: "Appris le",
                  render: (row) => formatDateTime(row.created_at),
                },
              ]}
            />
            <Pagination
              offset={offset}
              limit={PAGE_SIZE}
              count={forms.length}
              total={total}
              onChange={setOffset}
            />
          </>
        )}
      </AsyncView>
    </Card>
  );
}
