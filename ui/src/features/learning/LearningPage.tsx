import { useState } from "react";
import { learningApi } from "../../api/endpoints/learning";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { StatCard } from "../../components/ui/StatCard";
import { useQuery } from "../../hooks/useQuery";
import {
  asNumber,
  asRecord,
  asString,
  formatDateTime,
  formatPercent,
  pickList,
  unwrap,
} from "../../lib/format";
import { OUTCOMES } from "../applications/OutcomeCard";

const PAGE_SIZE = 25;

/** Learning hub: outcome history + what works best (channels, CV, templates). */
export function LearningPage() {
  const [outcome, setOutcome] = useState("");
  const [source, setSource] = useState("");
  const [offset, setOffset] = useState(0);

  const listQuery = useQuery(
    () =>
      learningApi.list({
        outcome: outcome || undefined,
        source: source || undefined,
        limit: PAGE_SIZE,
        offset,
      }),
    [outcome, source, offset],
  );
  const summaryQuery = useQuery(() => learningApi.summary(), []);

  const feedbacks = pickList<Record<string, unknown>>(listQuery.data, "feedback");
  const total = asNumber(asRecord(listQuery.data).total);
  const summary = unwrap(summaryQuery.data ?? {});
  const rates = asRecord(summary.rates);
  const dimensions = asRecord(summary.dimensions);

  return (
    <>
      <PageHeader
        title="Retours & apprentissage"
        subtitle="FastJob analyse vos résultats pour améliorer chaque future candidature."
      />
      <div className="stack">
        <div className="grid-cards">
          <StatCard
            label="Retours enregistrés"
            value={asNumber(summary.total_feedback) ?? 0}
          />
          <StatCard
            label="Taux de réponse"
            value={formatPercent(rates.response_rate)}
          />
          <StatCard
            label="Taux d'entretien"
            value={formatPercent(rates.interview_rate)}
          />
          <StatCard label="Taux d'offre" value={formatPercent(rates.offer_rate)} />
        </div>

        <Card title="Ce qui marche le mieux">
          <AsyncView
            loading={summaryQuery.loading}
            error={summaryQuery.error}
            data={summaryQuery.data}
            onRetry={summaryQuery.refetch}
            isEmpty={() =>
              Object.values(dimensions).every(
                (value) => !Array.isArray(value) || value.length === 0,
              )
            }
            emptyTitle="Pas encore assez de retours"
            emptyHint="Enregistrez les résultats de vos candidatures pour voir les tendances."
          >
            {() => (
              <div className="grid-2">
                {Object.entries(dimensions).map(([dimension, values]) =>
                  Array.isArray(values) && values.length > 0 ? (
                    <div key={dimension} className="stack-sm">
                      <strong className="small">
                        Par {dimension.split("_").join(" ")}
                      </strong>
                      <DataTable
                        rows={values as Record<string, unknown>[]}
                        rowKey={(row) => asString(row.value ?? row.key, "?")}
                        columns={[
                          {
                            key: "value",
                            header: "Valeur",
                            render: (row) => asString(row.value ?? row.key),
                          },
                          {
                            key: "count",
                            header: "Essais",
                            render: (row) => asString(row.count ?? row.total, "0"),
                          },
                          {
                            key: "rate",
                            header: "Réponses",
                            render: (row) =>
                              formatPercent(row.response_rate ?? row.rate),
                          },
                        ]}
                      />
                    </div>
                  ) : null,
                )}
              </div>
            )}
          </AsyncView>
        </Card>

        <Card title="Historique des retours">
          <div className="stack">
            <div className="row-wrap">
              <SelectField
                label="Filtrer par résultat"
                value={outcome}
                onChange={(event) => {
                  setOffset(0);
                  setOutcome(event.target.value);
                }}
              >
                <option value="">Tous</option>
                {OUTCOMES.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.label}
                  </option>
                ))}
              </SelectField>
              <SelectField
                label="Origine"
                value={source}
                onChange={(event) => {
                  setOffset(0);
                  setSource(event.target.value);
                }}
              >
                <option value="">Toutes</option>
                <option value="manual">Saisie manuelle</option>
                <option value="auto">Détection automatique</option>
              </SelectField>
            </div>
            <AsyncView
              loading={listQuery.loading}
              error={listQuery.error}
              data={listQuery.data}
              onRetry={listQuery.refetch}
              isEmpty={() => feedbacks.length === 0}
              emptyTitle="Aucun retour enregistré"
              emptyHint="Depuis une candidature, utilisez « Enregistrer le résultat »."
            >
              {() => (
                <>
                  <DataTable
                    rows={feedbacks}
                    rowKey={(row) => asString(row.id, "?")}
                    columns={[
                      {
                        key: "application",
                        header: "Candidature",
                        render: (row) => `n°${asString(row.application_id)}`,
                      },
                      {
                        key: "outcome",
                        header: "Résultat",
                        render: (row) => <StatusBadge status={row.outcome} />,
                      },
                      {
                        key: "channel",
                        header: "Canal",
                        render: (row) => asString(row.channel),
                      },
                      {
                        key: "score",
                        header: "Score",
                        render: (row) => asString(row.score),
                      },
                      {
                        key: "date",
                        header: "Date",
                        render: (row) =>
                          formatDateTime(row.outcome_at ?? row.created_at),
                      },
                      {
                        key: "notes",
                        header: "Notes",
                        render: (row) => (
                          <span className="muted small">{asString(row.notes, "")}</span>
                        ),
                      },
                    ]}
                  />
                  <Pagination
                    offset={offset}
                    limit={PAGE_SIZE}
                    count={feedbacks.length}
                    total={total}
                    onChange={setOffset}
                  />
                </>
              )}
            </AsyncView>
          </div>
        </Card>
      </div>
    </>
  );
}
