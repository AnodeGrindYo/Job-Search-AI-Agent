import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { profileApi } from "../../api/endpoints/profile";
import { sourcesApi } from "../../api/endpoints/sources";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { CheckboxField } from "../../components/ui/Field";
import { DataTable } from "../../components/ui/DataTable";
import { Pagination } from "../../components/ui/Pagination";
import { useQuery } from "../../hooks/useQuery";
import {
  asArray,
  asNumber,
  asRecord,
  asString,
  formatPercent,
  pickList,
} from "../../lib/format";

const PAGE_SIZE = 25;

const FAMILY_LABELS: Record<string, { label: string; coverage: string }> = {
  job_board: {
    label: "Plateformes generalistes",
    coverage: "Large volume d'offres publiees.",
  },
  company_careers: {
    label: "Pages carrieres d'entreprises",
    coverage: "Opportunites directes et candidatures mieux ciblees.",
  },
  aggregator: {
    label: "Agregateurs",
    coverage: "Couverture large et detection rapide de nouvelles pistes.",
  },
  ats: {
    label: "Plateformes ATS",
    coverage: "Preparation des dossiers avant formulaires de candidature.",
  },
  community: {
    label: "Communautes et reseaux",
    coverage: "Pistes specialisees, locales ou de niche.",
  },
  other: {
    label: "Autres familles",
    coverage: "Sources complementaires inspectables en mode avance.",
  },
};

const TECHNICAL_STATUSES = ["active", "seed", "pending", "inactive", "disabled", "broken"];
const FAMILY_PREFS_KEY = "fastjob.sourceFamilyExclusions.v1";

function familyLabel(sourceType: unknown): string {
  const key = asString(sourceType, "other");
  return FAMILY_LABELS[key]?.label || key;
}

/** Strategy facade: users tune coverage families; URLs stay in advanced detail. */
export function SourcesPage() {
  const navigate = useNavigate();
  const [offset, setOffset] = useState(0);
  const [excludedFamilies, setExcludedFamilies] = useState<string[]>([]);
  const [status, setStatus] = useState("");

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(FAMILY_PREFS_KEY);
      const parsed = raw ? JSON.parse(raw) : null;
      if (Array.isArray(parsed)) {
        setExcludedFamilies(parsed.filter((item) => typeof item === "string"));
      }
    } catch {
      setExcludedFamilies([]);
    }
  }, []);

  useEffect(() => {
    window.localStorage.setItem(FAMILY_PREFS_KEY, JSON.stringify(excludedFamilies));
  }, [excludedFamilies]);

  const query = useQuery(
    () =>
      sourcesApi.list({
        status: status || undefined,
        sort: "yield_score",
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [status, offset],
  );
  const profileQuery = useQuery(() => profileApi.get(), []);

  const sources = pickList<Record<string, unknown>>(query.data, "sources");
  const total = asNumber(asRecord(query.data).total);
  const profile = asRecord(profileQuery.data);
  const keywords = [
    ...asArray<string>(profile.skills_required),
    ...asArray<string>(profile.skills_nice_to_have),
  ].slice(0, 10);
  const zones = asArray<string>(profile.onsite_zones);
  const remoteLevel = asString(profile.remote_level, "any");
  const families = useMemo(() => {
    const counts = new Map<string, { total: number; active: number }>();
    for (const source of sources) {
      const key = asString(source.source_type, "other");
      const current = counts.get(key) || { total: 0, active: 0 };
      current.total += 1;
      if (asString(source.status) === "active") {
        current.active += 1;
      }
      counts.set(key, current);
    }
    return Object.entries(FAMILY_LABELS).map(([key, meta]) => ({
      key,
      ...meta,
      total: counts.get(key)?.total || 0,
      active: counts.get(key)?.active || 0,
      excluded: excludedFamilies.includes(key),
    }));
  }, [excludedFamilies, sources]);

  const toggleFamily = (family: string, excluded: boolean) => {
    setExcludedFamilies((current) =>
      excluded ? [...current, family] : current.filter((item) => item !== family),
    );
  };

  return (
    <>
      <PageHeader
        title="Strategie de recherche"
        subtitle="FastJob construit la prospection a partir de votre profil. Vous ajustez la couverture, pas des URLs."
      />
      <div className="stack">
        <Card title="Plan automatique de l'agent">
          <div className="stack-sm">
            <p className="muted">
              L'agent part des metiers, zones, contraintes et exclusions de votre
              profil. Il combine plateformes larges, pages carrieres, agregateurs,
              ATS et sources specialisees, puis trie et prepare les candidatures.
            </p>
            <div className="strategy-facts">
              <div>
                <span className="small muted">Mots-cles generes</span>
                <strong>{keywords.length ? keywords.join(", ") : "A completer depuis le CV"}</strong>
              </div>
              <div>
                <span className="small muted">Zones</span>
                <strong>{zones.length ? zones.join(", ") : "Remote et zones du profil"}</strong>
              </div>
              <div>
                <span className="small muted">Remote</span>
                <strong>{remoteLevel}</strong>
              </div>
              <div>
                <span className="small muted">Cadence</span>
                <strong>1 run maintenant, puis reprise manuelle ou continue</strong>
              </div>
            </div>
            <div className="grid-cards">
              {families.map((family) => (
                <div key={family.key} className="source-family">
                  <div className="row-wrap">
                    <strong>{family.label}</strong>
                    <span className="spacer" />
                    <StatusBadge status={family.excluded ? "excluded" : "covered"} />
                  </div>
                  <p className="small muted">{family.coverage}</p>
                  <p className="small">
                    {family.active} actives sur {family.total} inspectees.
                  </p>
                  <CheckboxField
                    label="Exclure cette famille de la prochaine mission"
                    checked={family.excluded}
                    onChange={(checked) => toggleFamily(family.key, checked)}
                  />
                </div>
              ))}
            </div>
            {excludedFamilies.length > 0 && (
              <p className="small muted">
                Exclusions demandees: {excludedFamilies.map((key) => FAMILY_LABELS[key]?.label || key).join(", ")}.
                FastJob les presentera comme garde-fous de mission; aucune URL n'est requise.
              </p>
            )}
          </div>
        </Card>

        <details className="disclosure">
          <summary>Detail technique inspectable</summary>
          <div className="stack" style={{ marginTop: 12 }}>
            <div className="card" style={{ padding: 14 }}>
              <label className="field">
                <span className="field__label">Statut technique</span>
                <select
                  className="select"
                  value={status}
                  onChange={(event) => {
                    setOffset(0);
                    setStatus(event.target.value);
                  }}
                >
                  <option value="">Tous</option>
                  {TECHNICAL_STATUSES.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <AsyncView
              loading={query.loading}
              error={query.error}
              data={query.data}
              onRetry={query.refetch}
              isEmpty={() => sources.length === 0}
              emptyTitle="Aucune source inspectable"
              emptyHint="FastJob ajoutera des familles de sources via la mission agent ou le mode operateur."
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
                            <span className="small muted">{familyLabel(row.source_type)}</span>
                          </div>
                        ),
                      },
                      {
                        key: "status",
                        header: "Etat",
                        render: (row) => <StatusBadge status={row.status} />,
                      },
                      {
                        key: "openings",
                        header: "Offres",
                        render: (row) => asString(row.openings_count, "0"),
                      },
                      {
                        key: "success",
                        header: "Fiabilite",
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
        </details>
      </div>
    </>
  );
}
