import { useState } from "react";
import { cvApi } from "../../api/endpoints/cv";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import {
  asNumber,
  asRecord,
  asString,
  formatDateTime,
  formatScore,
  pickList,
} from "../../lib/format";
import { openBlob } from "../../lib/download";
import { useToast } from "../../state/ToastContext";

const PAGE_SIZE = 20;

/** Library of generated CV variants, filterable, with PDF preview. */
export function CvDocumentsPanel() {
  const { notify } = useToast();
  const [template, setTemplate] = useState("");
  const [language, setLanguage] = useState("");
  const [openingId, setOpeningId] = useState("");
  const [offset, setOffset] = useState(0);

  const query = useQuery(
    () =>
      cvApi.listDocuments({
        template: template || undefined,
        language: language || undefined,
        opening_id: openingId || undefined,
        limit: PAGE_SIZE,
        offset,
      }),
    [template, language, openingId, offset],
    {
      cacheKey: [
        "cv.documents",
        template || "all",
        language || "all",
        openingId || "all",
        String(offset),
      ].join("|"),
    },
  );

  const openPdf = useAction(
    async (documentId: number) => openBlob(await cvApi.documentPdf(documentId)),
    { onError: (error) => notify(`PDF indisponible : ${error.message}`, "error") },
  );

  const documents = pickList<Record<string, unknown>>(query.data, "documents");
  const total = asNumber(asRecord(query.data).total);

  return (
    <Card title="CV generes">
      <div className="stack">
        <div className="row-wrap">
          <SelectField
            label="Template"
            value={template}
            onChange={(event) => {
              setOffset(0);
              setTemplate(event.target.value);
            }}
          >
            <option value="">Tous</option>
            <option value="modern">Moderne</option>
            <option value="classic">Classique</option>
            <option value="compact">Compact</option>
          </SelectField>
          <SelectField
            label="Langue"
            value={language}
            onChange={(event) => {
              setOffset(0);
              setLanguage(event.target.value);
            }}
          >
            <option value="">Toutes</option>
            <option value="fr">Francais</option>
            <option value="en">Anglais</option>
          </SelectField>
          <TextField
            label="Offre ciblee (No)"
            type="number"
            placeholder="Toutes"
            value={openingId}
            onChange={(event) => {
              setOffset(0);
              setOpeningId(event.target.value);
            }}
          />
        </div>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => documents.length === 0}
          emptyTitle="Aucun CV genere pour l'instant"
          emptyHint='Ouvrez une offre compatible et choisissez "Generer un CV adapte".'
        >
          {() => (
            <>
              <DataTable
                rows={documents}
                rowKey={(row) => asString(row.id, String(Math.random()))}
                columns={[
                  {
                    key: "id",
                    header: "No",
                    render: (row) => asString(row.id),
                  },
                  {
                    key: "opening",
                    header: "Offre ciblee",
                    render: (row) => (
                      <span>
                        {asString(row.opening_title ?? row.opening_id, "CV generique")}
                      </span>
                    ),
                  },
                  {
                    key: "template",
                    header: "Template",
                    render: (row) => asString(row.template),
                  },
                  {
                    key: "language",
                    header: "Langue",
                    render: (row) => asString(row.language),
                  },
                  {
                    key: "ats",
                    header: "Score ATS",
                    render: (row) => formatScore(row.ats_score),
                  },
                  {
                    key: "created",
                    header: "Cree le",
                    render: (row) => formatDateTime(row.created_at),
                  },
                  {
                    key: "pdf",
                    header: "",
                    render: (row) => {
                      const id = asNumber(row.id);
                      return id !== null ? (
                        <Button
                          variant="outline"
                          size="sm"
                          busy={openPdf.pending}
                          onClick={() => void openPdf.run(id)}
                        >
                          PDF
                        </Button>
                      ) : null;
                    },
                  },
                ]}
              />
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={documents.length}
                total={total}
                onChange={setOffset}
              />
            </>
          )}
        </AsyncView>
      </div>
    </Card>
  );
}
