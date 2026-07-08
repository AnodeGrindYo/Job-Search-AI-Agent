import { useState } from "react";
import { Link } from "react-router-dom";
import { openingsApi } from "../../api/endpoints/openings";
import { profileApi } from "../../api/endpoints/profile";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Card } from "../../components/ui/Card";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useDebounce } from "../../hooks/useDebounce";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString, pickList, unwrap } from "../../lib/format";
import { OpeningCard } from "./OpeningCard";

const PAGE_SIZE = 20;

function hasUsableProfile(payload: unknown): boolean {
  const profile = unwrap(payload);
  const skillSignals =
    asArray(profile.skills_required).length +
    asArray(profile.skills_optional).length +
    asArray(profile.experience_keywords).length;
  const remoteLevel = asString(profile.remote_level, "");
  const meaningfulRemoteLevel =
    remoteLevel && !["any", "indifferent", "none"].includes(remoteLevel);
  const textSignals = [
    asString(profile.target_title, ""),
    meaningfulRemoteLevel ? remoteLevel : "",
    asString(profile.salary_expectation, ""),
  ].filter((value) => value.trim()).length;

  return skillSignals > 0 || textSignals > 0 || asArray(profile.onsite_zones).length > 0;
}

/** Collected job openings, shown only once the account has a usable profile. */
export function OpeningsPage() {
  const [search, setSearch] = useState("");
  const [remoteType, setRemoteType] = useState("");
  const [contractType, setContractType] = useState("");
  const [status, setStatus] = useState("");
  const [minRelevance, setMinRelevance] = useState("");
  const [sort, setSort] = useState("relevance_score");
  const [offset, setOffset] = useState(0);
  const debouncedSearch = useDebounce(search);
  const profileQuery = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const profileReady = hasUsableProfile(profileQuery.data);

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
    [
      debouncedSearch,
      remoteType,
      contractType,
      status,
      minRelevance,
      sort,
      offset,
      profileReady,
    ],
    {
      enabled: profileReady,
      cacheKey: [
        "openings.list",
        debouncedSearch,
        remoteType,
        contractType,
        status,
        minRelevance,
        sort,
        String(offset),
      ].join("|"),
    },
  );

  const openings = pickList<Record<string, unknown>>(query.data);
  const total = asNumber(asRecord(query.data).total);

  return (
    <>
      <PageHeader
        title="Offres trouvees"
        subtitle="FastJob affiche ici les opportunites rattachees a votre profil et a votre mission."
        actions={
          <Link to="/" className="btn btn--outline">
            Retour a l'assistant
          </Link>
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
            profileReady ? null : (
              <Card title="Importez votre CV avant les offres">
                <div className="stack-sm">
                  <p className="muted">
                    Ce compte n'a pas encore de profil exploitable. FastJob ne
                    doit pas vous montrer un catalogue global ni vous demander
                    de filtrer des offres a la main avant de connaitre votre CV,
                    vos criteres et vos limites.
                  </p>
                  <div className="row-wrap">
                    <Link className="btn" to="/cv?tab=import">
                      Importer mon CV
                    </Link>
                    <Link className="btn btn--outline" to="/profile">
                      Completer mes preferences
                    </Link>
                  </div>
                </div>
              </Card>
            )
          }
        </AsyncView>

        {profileReady && (
          <>
            <div className="card" style={{ padding: 14 }}>
              <div className="form-grid">
                <TextField
                  label="Recherche"
                  placeholder="Titre, entreprise, mot-cle..."
                  value={search}
                  onChange={(event) => {
                    setOffset(0);
                    setSearch(event.target.value);
                  }}
                />
                <SelectField
                  label="Teletravail"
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
                  <option value="temporary">Interim</option>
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
                  <option value="discovered">A trier</option>
                  <option value="qualified">Compatible</option>
                  <option value="rejected">Ecartee</option>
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
                  <option value="0.5">50 % et plus</option>
                  <option value="0.7">70 % et plus</option>
                  <option value="0.9">90 % et plus</option>
                </SelectField>
                <SelectField
                  label="Tri"
                  value={sort}
                  onChange={(event) => setSort(event.target.value)}
                >
                  <option value="relevance_score">Pertinence</option>
                  <option value="created_at">Date de decouverte</option>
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
              emptyTitle="Aucune offre ne correspond a ces criteres"
              emptyHint="FastJob peut chercher plus largement et preparer les candidatures pertinentes sans vous demander de filtrer a la main."
              emptyAction={
                <Link className="btn" to="/autopilot">
                  Confier ma recherche a FastJob
                </Link>
              }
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
          </>
        )}
      </div>
    </>
  );
}
