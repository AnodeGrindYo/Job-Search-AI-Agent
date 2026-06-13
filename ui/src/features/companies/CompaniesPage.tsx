import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { companiesApi } from "../../api/endpoints/companies";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useAction } from "../../hooks/useAction";
import { useDebounce } from "../../hooks/useDebounce";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, asString, pickList } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { CompanyImportModal } from "./CompanyImportModal";
import { BatchIntelligenceModal } from "./BatchIntelligenceModal";

const PAGE_SIZE = 25;

/** Company CRM: search, scores, intelligence coverage, batch actions. */
export function CompaniesPage() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const [search, setSearch] = useState("");
  const [hasIntelligence, setHasIntelligence] = useState("");
  const [minScore, setMinScore] = useState("");
  const [sort, setSort] = useState("priority_score");
  const [offset, setOffset] = useState(0);
  const [importOpen, setImportOpen] = useState(false);
  const [batchOpen, setBatchOpen] = useState(false);
  const debouncedSearch = useDebounce(search);

  const query = useQuery(
    () =>
      companiesApi.list({
        search: debouncedSearch || undefined,
        has_intelligence: hasIntelligence || undefined,
        min_score: minScore || undefined,
        sort,
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [debouncedSearch, hasIntelligence, minScore, sort, offset],
  );

  const syncDomains = useAction(() => companiesApi.syncFromOpenings(), {
    onSuccess: () => {
      notify("Domaines complétés depuis les offres ✓", "success");
      query.refetch();
    },
  });

  const companies = pickList<Record<string, unknown>>(query.data, "companies");
  const total = asNumber(asRecord(query.data).total);

  return (
    <>
      <PageHeader
        title="Entreprises"
        subtitle="Toutes les entreprises suivies, avec leur potentiel pour votre profil."
        actions={
          <>
            <Button variant="outline" onClick={() => setBatchOpen(true)}>
              🧠 Analyses en lot
            </Button>
            <Button
              variant="outline"
              busy={syncDomains.pending}
              onClick={() => void syncDomains.run()}
            >
              🔗 Compléter les domaines
            </Button>
            <Button onClick={() => setImportOpen(true)}>＋ Importer une liste</Button>
          </>
        }
      />
      <div className="stack">
        <div className="card" style={{ padding: 14 }}>
          <div className="form-grid">
            <TextField
              label="Recherche"
              placeholder="Nom d'entreprise…"
              value={search}
              onChange={(event) => {
                setOffset(0);
                setSearch(event.target.value);
              }}
            />
            <SelectField
              label="Analyse entreprise"
              value={hasIntelligence}
              onChange={(event) => {
                setOffset(0);
                setHasIntelligence(event.target.value);
              }}
            >
              <option value="">Toutes</option>
              <option value="true">Avec analyse</option>
              <option value="false">Sans analyse</option>
            </SelectField>
            <SelectField
              label="Score minimal"
              value={minScore}
              onChange={(event) => {
                setOffset(0);
                setMinScore(event.target.value);
              }}
            >
              <option value="">Tous</option>
              <option value="4">≥ 4 / 10</option>
              <option value="7">≥ 7 / 10</option>
            </SelectField>
            <SelectField
              label="Tri"
              value={sort}
              onChange={(event) => setSort(event.target.value)}
            >
              <option value="priority_score">Priorité</option>
              <option value="fit_score">Adéquation</option>
              <option value="name">Nom</option>
              <option value="updated_at">Dernière mise à jour</option>
            </SelectField>
          </div>
        </div>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => companies.length === 0}
          emptyTitle="Aucune entreprise"
          emptyHint="Importez une liste ou laissez l'auto-pilote en découvrir."
        >
          {() => (
            <div className="card" style={{ padding: 8 }}>
              <DataTable
                rows={companies}
                rowKey={(row) => asString(row.id, "?")}
                onRowClick={(row) => navigate(`/companies/${row.id}`)}
                columns={[
                  {
                    key: "name",
                    header: "Entreprise",
                    render: (row) => (
                      <div className="stack-sm" style={{ gap: 2 }}>
                        <strong>{asString(row.name)}</strong>
                        <span className="small muted">
                          {[asString(row.sector, ""), asString(row.headquarters_city, "")]
                            .filter(Boolean)
                            .join(" · ")}
                        </span>
                      </div>
                    ),
                  },
                  {
                    key: "offers",
                    header: "Offres",
                    render: (row) => asString(row.openings_count, "0"),
                  },
                  {
                    key: "applications",
                    header: "Candidatures",
                    render: (row) => asString(row.applications_count, "0"),
                  },
                  {
                    key: "fit",
                    header: "Adéquation",
                    render: (row) => {
                      const fit = asNumber(row.fit_score);
                      return fit !== null ? (
                        <Badge tone={fit >= 7 ? "ok" : fit >= 4 ? "warn" : "neutral"}>
                          {fit}/10
                        </Badge>
                      ) : (
                        <span className="muted">—</span>
                      );
                    },
                  },
                  {
                    key: "intel",
                    header: "Analyse",
                    render: (row) =>
                      row.has_intelligence ? (
                        <Badge tone="ok">✓ disponible</Badge>
                      ) : (
                        <Badge>à construire</Badge>
                      ),
                  },
                  {
                    key: "spontaneous",
                    header: "Spontanée",
                    render: (row) =>
                      row.spontaneous_application_possible ? (
                        <Badge tone="brand">possible</Badge>
                      ) : (
                        <span className="muted">—</span>
                      ),
                  },
                ]}
              />
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={companies.length}
                total={total}
                onChange={setOffset}
              />
            </div>
          )}
        </AsyncView>
      </div>

      {importOpen && (
        <CompanyImportModal
          onClose={() => setImportOpen(false)}
          onImported={() => {
            setImportOpen(false);
            query.refetch();
          }}
        />
      )}
      {batchOpen && <BatchIntelligenceModal onClose={() => setBatchOpen(false)} />}
    </>
  );
}
