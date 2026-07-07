import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { companiesApi } from "../../api/endpoints/companies";
import { profileApi } from "../../api/endpoints/profile";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useAction } from "../../hooks/useAction";
import { useDebounce } from "../../hooks/useDebounce";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString, pickList, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { BatchIntelligenceModal } from "./BatchIntelligenceModal";
import { CompanyImportModal } from "./CompanyImportModal";

const PAGE_SIZE = 25;

function hasUsableMission(payload: unknown): boolean {
  const profile = unwrap(payload);
  const remoteLevel = asString(profile.remote_level, "");
  const meaningfulRemoteLevel =
    remoteLevel && !["any", "indifferent", "none"].includes(remoteLevel);
  return (
    asArray(profile.skills_required).length > 0 ||
    asArray(profile.skills_optional).length > 0 ||
    asArray(profile.skills_nice_to_have).length > 0 ||
    asArray(profile.onsite_zones).length > 0 ||
    Boolean(asString(profile.target_title, "").trim()) ||
    Boolean(meaningfulRemoteLevel)
  );
}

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
  const profileQuery = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profileQuery.data);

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
    [debouncedSearch, hasIntelligence, minScore, sort, offset, missionReady],
    {
      enabled: missionReady,
      cacheKey: [
        "companies.list",
        debouncedSearch,
        hasIntelligence,
        minScore,
        sort,
        String(offset),
      ].join("|"),
    },
  );

  const syncDomains = useAction(() => companiesApi.syncFromOpenings(), {
    onSuccess: () => {
      notify("Domaines completes depuis les offres.", "success");
      query.refetch();
    },
  });

  const companies = pickList<Record<string, unknown>>(query.data, "companies");
  const total = asNumber(asRecord(query.data).total);

  return (
    <>
      <PageHeader
        title="Entreprises"
        subtitle="Entreprises suivies et priorisees pour votre mission."
        actions={
          <>
            <Link to="/" className="btn btn--outline">
              Retour a l'assistant
            </Link>
            {missionReady && (
              <>
                <Button variant="outline" onClick={() => setBatchOpen(true)}>
                  Analyses en lot
                </Button>
                <Button
                  variant="outline"
                  busy={syncDomains.pending}
                  onClick={() => void syncDomains.run()}
                >
                  Completer les domaines
                </Button>
                <Button onClick={() => setImportOpen(true)}>Importer une liste</Button>
              </>
            )}
          </>
        }
      />
      <div className="stack">
        <AsyncView
          loading={profileQuery.loading}
          error={profileQuery.error}
          data={profileQuery.data}
          onRetry={profileQuery.refetch}
        >
          {() =>
            missionReady ? null : (
              <Card title="Aucune entreprise a prioriser pour l'instant">
                <div className="stack-sm">
                  <p className="muted">
                    FastJob doit d'abord connaitre le poste vise, la zone et les
                    contraintes avant de chercher les entreprises vraiment utiles.
                  </p>
                  <Link className="btn" to="/">
                    Definir ma mission
                  </Link>
                </div>
              </Card>
            )
          }
        </AsyncView>

        {missionReady && (
          <>
            <div className="card" style={{ padding: 14 }}>
              <div className="form-grid">
                <TextField
                  label="Recherche"
                  placeholder="Nom d'entreprise..."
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
                  <option value="4">4 / 10 et plus</option>
                  <option value="7">7 / 10 et plus</option>
                </SelectField>
                <SelectField
                  label="Tri"
                  value={sort}
                  onChange={(event) => setSort(event.target.value)}
                >
                  <option value="priority_score">Priorite</option>
                  <option value="fit_score">Adequation</option>
                  <option value="name">Nom</option>
                  <option value="updated_at">Derniere mise a jour</option>
                </SelectField>
              </div>
            </div>

            <AsyncView
              loading={query.loading}
              error={query.error}
              data={query.data}
              onRetry={query.refetch}
              isEmpty={() => companies.length === 0}
              emptyTitle="Aucune entreprise prioritaire"
              emptyHint="Confiez une mission a FastJob pour qu'il decouvre et classe les entreprises pertinentes."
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
                                .join(" - ")}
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
                        header: "Adequation",
                        render: (row) => {
                          const fit = asNumber(row.fit_score);
                          return fit !== null ? (
                            <Badge tone={fit >= 7 ? "ok" : fit >= 4 ? "warn" : "neutral"}>
                              {fit}/10
                            </Badge>
                          ) : (
                            <span className="muted">-</span>
                          );
                        },
                      },
                      {
                        key: "intel",
                        header: "Analyse",
                        render: (row) =>
                          row.has_intelligence ? (
                            <Badge tone="ok">disponible</Badge>
                          ) : (
                            <Badge>a construire</Badge>
                          ),
                      },
                      {
                        key: "spontaneous",
                        header: "Spontanee",
                        render: (row) =>
                          row.spontaneous_application_possible ? (
                            <Badge tone="brand">possible</Badge>
                          ) : (
                            <span className="muted">-</span>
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
          </>
        )}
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
