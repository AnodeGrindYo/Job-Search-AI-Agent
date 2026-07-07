import { useState } from "react";
import { Link } from "react-router-dom";
import { analyticsApi } from "../../api/endpoints/analytics";
import { profileApi } from "../../api/endpoints/profile";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { BarChart } from "../../components/ui/BarChart";
import { Card } from "../../components/ui/Card";
import { SelectField } from "../../components/ui/Field";
import { StatCard } from "../../components/ui/StatCard";
import { DataTable } from "../../components/ui/DataTable";
import { useQuery } from "../../hooks/useQuery";
import {
  asArray,
  asNumber,
  asRecord,
  asString,
  formatNumber,
  formatPercent,
  unwrap,
} from "../../lib/format";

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

/** Product analytics: funnel, pipeline health, discovery volumes, top sources. */
export function AnalyticsPage() {
  const [days, setDays] = useState(30);
  const profileQuery = useQuery(() => profileApi.get(), [], { cacheKey: "profile.current" });
  const missionReady = hasUsableMission(profileQuery.data);

  const funnelQuery = useQuery(() => analyticsApi.funnel(), [missionReady], {
    enabled: missionReady,
    cacheKey: "analytics.funnel",
  });
  const pipelineQuery = useQuery(() => analyticsApi.pipeline(days), [days, missionReady], {
    enabled: missionReady,
    cacheKey: `analytics.pipeline.${days}`,
  });
  const discoveryQuery = useQuery(() => analyticsApi.discovery(days), [days, missionReady], {
    enabled: missionReady,
    cacheKey: `analytics.discovery.${days}`,
  });
  const sourcesQuery = useQuery(() => analyticsApi.sources(15), [missionReady], {
    enabled: missionReady,
    cacheKey: "analytics.sources.15",
  });
  const machineQuery = useQuery(() => analyticsApi.machine(), [missionReady], {
    enabled: missionReady,
    cacheKey: "analytics.machine",
  });
  const monitoringQuery = useQuery(() => analyticsApi.discoveryMonitoring(5), [missionReady], {
    enabled: missionReady,
    cacheKey: "analytics.discovery-monitoring.5",
  });

  const funnel = unwrap(funnelQuery.data ?? {});
  const rates = asRecord(funnel.conversion_rates);
  const machine = unwrap(machineQuery.data ?? {});

  return (
    <>
      <PageHeader
        title="Statistiques"
        subtitle="Mesurez ce que FastJob accomplit et ce qui convertit le mieux."
        actions={
          <SelectField
            label="Periode"
            value={String(days)}
            onChange={(event) => setDays(Number(event.target.value))}
          >
            <option value="7">7 jours</option>
            <option value="30">30 jours</option>
            <option value="90">90 jours</option>
          </SelectField>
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
              <Card title="Les statistiques apparaitront apres une premiere mission">
                <div className="stack-sm">
                  <p className="muted">
                    FastJob affichera ici les offres trouvees, candidatures
                    preparees, envois et retours quand une mission aura demarre.
                  </p>
                  <Link className="btn" to="/">
                    Demarrer dans l'assistant
                  </Link>
                </div>
              </Card>
            )
          }
        </AsyncView>
        {missionReady && (
          <>
        <div className="grid-cards">
          <StatCard
            label="Offres collectees"
            value={formatNumber(asNumber(funnel.openings_total) ?? 0)}
          />
          <StatCard
            label="Qualifiees"
            value={formatNumber(asNumber(funnel.qualified_openings) ?? 0)}
            hint={`Taux : ${formatPercent(rates.qualification_rate)}`}
          />
          <StatCard
            label="Candidatures"
            value={formatNumber(asNumber(funnel.applications_total) ?? 0)}
            hint={`Taux : ${formatPercent(rates.application_rate)}`}
          />
          <StatCard
            label="Reponses"
            value={formatNumber(asNumber(funnel.responses_total) ?? 0)}
            hint={`Taux : ${formatPercent(rates.response_rate)}`}
          />
          <StatCard
            label="Entretiens"
            value={formatNumber(asNumber(funnel.interviews_total) ?? 0)}
            hint={`Taux : ${formatPercent(rates.interview_rate)}`}
          />
        </div>

        <div className="grid-2">
          <Card title="Entonnoir de conversion">
            <AsyncView
              loading={funnelQuery.loading}
              error={funnelQuery.error}
              data={funnelQuery.data}
              onRetry={funnelQuery.refetch}
            >
              {() => (
                <BarChart
                  format={formatNumber}
                  items={[
                    {
                      label: "Offres collectees",
                      value: asNumber(funnel.openings_total) ?? 0,
                    },
                    {
                      label: "Offres qualifiees",
                      value: asNumber(funnel.qualified_openings) ?? 0,
                    },
                    {
                      label: "Candidatures lancees",
                      value: asNumber(funnel.applications_total) ?? 0,
                    },
                    {
                      label: "Reponses recues",
                      value: asNumber(funnel.responses_total) ?? 0,
                    },
                    {
                      label: "Entretiens",
                      value: asNumber(funnel.interviews_total) ?? 0,
                    },
                  ]}
                />
              )}
            </AsyncView>
          </Card>

          <Card title="Candidatures par statut">
            <AsyncView
              loading={funnelQuery.loading}
              error={funnelQuery.error}
              data={funnelQuery.data}
              onRetry={funnelQuery.refetch}
            >
              {() => (
                <BarChart
                  format={formatNumber}
                  items={asArray<Record<string, unknown>>(funnel.by_status).map(
                    (row) => ({
                      label: asString(row.status),
                      value: asNumber(row.count) ?? 0,
                    }),
                  )}
                />
              )}
            </AsyncView>
          </Card>
        </div>

        <div className="grid-2">
          <Card title={`Decouverte (${days} jours)`}>
            <AsyncView
              loading={discoveryQuery.loading}
              error={discoveryQuery.error}
              data={discoveryQuery.data}
              onRetry={discoveryQuery.refetch}
            >
              {(payload) => {
                const totals = asRecord(unwrap(payload).totals);
                return (
                  <BarChart
                    format={formatNumber}
                    items={[
                      {
                        label: "Sites candidats decouverts",
                        value: asNumber(totals.candidates_discovered) ?? 0,
                      },
                      {
                        label: "Sources promues",
                        value: asNumber(totals.candidates_promoted) ?? 0,
                      },
                      {
                        label: "Offres decouvertes",
                        value: asNumber(totals.openings_discovered) ?? 0,
                      },
                      {
                        label: "Entreprises creees",
                        value: asNumber(totals.companies_created) ?? 0,
                      },
                    ]}
                  />
                );
              }}
            </AsyncView>
          </Card>

          <Card title="Moteur">
            <AsyncView
              loading={machineQuery.loading}
              error={machineQuery.error}
              data={machineQuery.data}
              onRetry={machineQuery.refetch}
            >
              {() => (
                <BarChart
                  format={formatNumber}
                  items={[
                    {
                      label: "Offres qualifiees",
                      value: asNumber(machine.qualified_openings) ?? 0,
                    },
                    {
                      label: "Candidatures lancees",
                      value: asNumber(machine.applications_started) ?? 0,
                    },
                    {
                      label: "Sources totales",
                      value: asNumber(machine.sources_total) ?? 0,
                    },
                    {
                      label: "Sites candidats",
                      value: asNumber(machine.candidates_total) ?? 0,
                    },
                  ]}
                />
              )}
            </AsyncView>
          </Card>
        </div>

        <Card title={`Performance des etapes du moteur (${days} jours)`}>
          <AsyncView
            loading={pipelineQuery.loading}
            error={pipelineQuery.error}
            data={pipelineQuery.data}
            onRetry={pipelineQuery.refetch}
            isEmpty={(payload) => asArray(unwrap(payload).steps).length === 0}
            emptyTitle="Aucune execution sur la periode"
          >
            {(payload) => (
              <DataTable
                rows={asArray<Record<string, unknown>>(unwrap(payload).steps)}
                rowKey={(row) => asString(row.step_name, "?")}
                columns={[
                  {
                    key: "step",
                    header: "Etape",
                    render: (row) => asString(row.step_name),
                  },
                  {
                    key: "runs",
                    header: "Executions",
                    render: (row) => asString(row.total_count, "0"),
                  },
                  {
                    key: "ok",
                    header: "OK",
                    render: (row) => asString(row.ok_count, "0"),
                  },
                  {
                    key: "errors",
                    header: "Erreurs",
                    render: (row) => (
                      <span className={asNumber(row.error_count) ? "text-danger" : ""}>
                        {asString(row.error_count, "0")}
                      </span>
                    ),
                  },
                  {
                    key: "avg",
                    header: "Duree moy. (s)",
                    render: (row) => asString(row.avg_duration_seconds, "-"),
                  },
                ]}
              />
            )}
          </AsyncView>
        </Card>

        <div className="grid-2">
          <Card title="Meilleures sources">
            <AsyncView
              loading={sourcesQuery.loading}
              error={sourcesQuery.error}
              data={sourcesQuery.data}
              onRetry={sourcesQuery.refetch}
              isEmpty={(payload) => asArray(unwrap(payload).sources).length === 0}
              emptyTitle="Aucune source mesuree"
            >
              {(payload) => (
                <BarChart
                  format={formatNumber}
                  items={asArray<Record<string, unknown>>(unwrap(payload).sources)
                    .slice(0, 10)
                    .map((row) => ({
                      label: asString(row.source_name),
                      value: asNumber(row.current_openings_count) ?? 0,
                    }))}
                />
              )}
            </AsyncView>
          </Card>

          <Card title="Suivi des sessions de decouverte">
            <AsyncView
              loading={monitoringQuery.loading}
              error={monitoringQuery.error}
              data={monitoringQuery.data}
              onRetry={monitoringQuery.refetch}
            >
              {(payload) => {
                const snapshot = unwrap(payload);
                return (
                  <dl className="kv">
                    {Object.entries(snapshot)
                      .filter(([, value]) => typeof value !== "object")
                      .map(([key, value]) => (
                        <div key={key} style={{ display: "contents" }}>
                          <dt>{key.split("_").join(" ")}</dt>
                          <dd>{String(value ?? "-")}</dd>
                        </div>
                      ))}
                  </dl>
                );
              }}
            </AsyncView>
          </Card>
        </div>
          </>
        )}
      </div>
    </>
  );
}
