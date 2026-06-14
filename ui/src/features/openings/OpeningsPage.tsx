import { useState } from "react";
import { openingsApi } from "../../api/endpoints/openings";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useDebounce } from "../../hooks/useDebounce";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, pickList } from "../../lib/format";
import { OpeningCard } from "./OpeningCard";

const PAGE_SIZE = 20;

/** Collected job openings: search, filters, pagination. */
export function OpeningsPage() {
  const [search, setSearch] = useState("");
  const [remoteType, setRemoteType] = useState("");
  const [contractType, setContractType] = useState("");
  const [status, setStatus] = useState("");
  const [minRelevance, setMinRelevance] = useState("");
  const [sort, setSort] = useState("relevance_score");
  const [offset, setOffset] = useState(0);
  const debouncedSearch = useDebounce(search);

  const query = useQuery(
    () =>
      openingsApi.list({
        search: debouncedSearch || undefined,
        remote_type: remoteType || undefined,
        contract_type: contractType || undefined,
        status: status || undefined,
        min_relevance: minRelevance || undefined,
        sort,
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [debouncedSearch, remoteType, contractType, status, minRelevance, sort, offset],
  );

  const openings = pickList<Record<string, unknown>>(query.data);
  const total = asNumber(asRecord(query.data).total);

  return (
    <>
      <PageHeader
        title="Offres collectées"
        subtitle="Toutes les offres trouvées par vos sources, triées par pertinence."
      />
      <div className="stack">
        <div className="card" style={{ padding: 14 }}>
          <div className="form-grid">
            <TextField
              label="Recherche"
              placeholder="Titre, entreprise, mot-clé…"
              value={search}
              onChange={(event) => {
                setOffset(0);
                setSearch(event.target.value);
              }}
            />
            <SelectField
              label="Télétravail"
              value={remoteType}
              onChange={(event) => {
                setOffset(0);
                setRemoteType(event.target.value);
              }}
            >
              <option value="">Tous</option>
              <option value="full">Full remote</option>
              <option value="hybrid">Hybride</option>
              <option value="onsite">Sur site</option>
            </SelectField>
            <SelectField
              label="Contrat"
              value={contractType}
              onChange={(event) => {
                setOffset(0);
                setContractType(event.target.value);
              }}
            >
              <option value="">Tous</option>
              <option value="CDI">CDI</option>
              <option value="CDD">CDD</option>
              <option value="freelance">Freelance</option>
              <option value="internship">Stage</option>
              <option value="apprenticeship">Alternance</option>
              <option value="temporary">Intérim</option>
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
              <option value="discovered">À trier</option>
              <option value="qualified">Compatible</option>
              <option value="rejected">Écartée</option>
            </SelectField>
            <SelectField
              label="Pertinence minimale"
              value={minRelevance}
              onChange={(event) => {
                setOffset(0);
                setMinRelevance(event.target.value);
              }}
            >
              <option value="">Toutes</option>
              <option value="0.5">≥ 50 %</option>
              <option value="0.7">≥ 70 %</option>
              <option value="0.9">≥ 90 %</option>
            </SelectField>
            <SelectField
              label="Tri"
              value={sort}
              onChange={(event) => setSort(event.target.value)}
            >
              <option value="relevance_score">Pertinence</option>
              <option value="created_at">Date de découverte</option>
              <option value="title">Titre</option>
            </SelectField>
          </div>
        </div>

        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
          isEmpty={() => openings.length === 0}
          emptyTitle="Aucune offre ne correspond à ces critères"
          emptyHint="Élargissez vos critères ou confiez une mission à FastJob depuis l'agent."
        >
          {() => (
            <>
              <div className="stack-sm">
                {openings.map((opening) => (
                  <OpeningCard key={String(opening.id)} opening={opening} />
                ))}
              </div>
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                count={openings.length}
                total={total}
                onChange={setOffset}
              />
            </>
          )}
        </AsyncView>
      </div>
    </>
  );
}
