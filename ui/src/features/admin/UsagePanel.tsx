import { useState } from "react";
import { adminUsageApi, type UsageScope } from "../../api/endpoints/adminUsage";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { DataTable } from "../../components/ui/DataTable";
import { StatCard } from "../../components/ui/StatCard";
import { Tabs } from "../../components/ui/Tabs";
import { useQuery } from "../../hooks/useQuery";
import {
  asArray,
  asNumber,
  asRecord,
  asString,
  formatDateTime,
  formatNumber,
  unwrap,
} from "../../lib/format";

const SCOPES: { id: UsageScope; label: string }[] = [
  { id: "all", label: "Tout" },
  { id: "human", label: "Testeurs humains" },
  { id: "synthetic", label: "Tests synthétiques" },
];

function usd(value: unknown): string {
  const num = asNumber(value);
  if (num === null) {
    return "—";
  }
  return `$${num.toFixed(num < 1 ? 4 : 2)}`;
}

/** Admin usage & cost console — token consumption per user/model for pricing. */
export function UsagePanel() {
  const [scope, setScope] = useState<UsageScope>("all");
  const summaryQuery = useQuery(() => adminUsageApi.summary(scope), [scope]);

  return (
    <div className="stack">
      <Card title="Consommation de tokens & coût estimé">
        <div className="stack">
          <p className="small muted">
            Coûts <strong>estimés</strong> (tarif équivalent hébergé) pour
            dimensionner le modèle économique — l'inférence locale n'est pas
            facturée au token. Séparez le trafic des testeurs humains de celui
            des tests automatisés.
          </p>
          <Tabs
            items={SCOPES.map((s) => ({ id: s.id, label: s.label }))}
            active={scope}
            onChange={(id) => setScope(id as UsageScope)}
          />
          <AsyncView
            loading={summaryQuery.loading}
            error={summaryQuery.error}
            data={summaryQuery.data}
            onRetry={summaryQuery.refetch}
          >
            {(payload) => {
              const summary = unwrap(payload);
              const totals = asRecord(summary.totals);
              const byUser = asArray<Record<string, unknown>>(summary.by_user);
              const byModel = asArray<Record<string, unknown>>(summary.by_model);
              const users = asNumber(totals.distinct_users) ?? 0;
              const cost = asNumber(totals.estimated_cost_usd) ?? 0;
              const totalTokens = asNumber(totals.total_tokens) ?? 0;
              return (
                <div className="stack">
                  <div className="grid-cards">
                    <StatCard label="Tokens consommés" value={formatNumber(totalTokens)} />
                    <StatCard label="Appels LLM" value={formatNumber(asNumber(totals.events) ?? 0)} />
                    <StatCard label="Utilisateurs" value={formatNumber(users)} />
                    <StatCard label="Coût estimé" value={usd(cost)} />
                    <StatCard
                      label="Coût moyen / utilisateur"
                      value={users > 0 ? usd(cost / users) : "—"}
                    />
                  </div>

                  <Card title="Par utilisateur">
                    {byUser.length === 0 ? (
                      <p className="muted small">Aucune consommation enregistrée.</p>
                    ) : (
                      <DataTable
                        rows={byUser}
                        rowKey={(row) => asString(row.user_id, "?")}
                        columns={[
                          {
                            key: "user",
                            header: "Utilisateur",
                            render: (row) => (
                              <div className="stack-sm" style={{ gap: 2 }}>
                                <strong>{asString(row.display_name ?? row.email, `#${asString(row.user_id)}`)}</strong>
                                <span className="small muted">{asString(row.email, "")}</span>
                              </div>
                            ),
                          },
                          {
                            key: "kind",
                            header: "Type",
                            render: (row) => {
                              const kind = asString(row.account_kind, "tester");
                              return (
                                <Badge tone={kind === "synthetic" ? "info" : kind === "operator" ? "warn" : "ok"}>
                                  {kind === "synthetic" ? "synthétique" : kind === "operator" ? "opérateur" : "testeur"}
                                </Badge>
                              );
                            },
                          },
                          { key: "events", header: "Appels", render: (row) => formatNumber(asNumber(row.events) ?? 0) },
                          { key: "tokens", header: "Tokens", render: (row) => formatNumber(asNumber(row.total_tokens) ?? 0) },
                          { key: "cost", header: "Coût est.", render: (row) => usd(row.estimated_cost_usd) },
                          { key: "last", header: "Dernier", render: (row) => formatDateTime(row.last_at) },
                        ]}
                      />
                    )}
                  </Card>

                  <Card title="Par modèle">
                    {byModel.length === 0 ? (
                      <p className="muted small">Aucun appel enregistré.</p>
                    ) : (
                      <DataTable
                        rows={byModel}
                        rowKey={(row) => asString(row.model, "?")}
                        columns={[
                          { key: "model", header: "Modèle", render: (row) => <strong>{asString(row.model)}</strong> },
                          { key: "events", header: "Appels", render: (row) => formatNumber(asNumber(row.events) ?? 0) },
                          { key: "prompt", header: "Tokens entrée", render: (row) => formatNumber(asNumber(row.prompt_tokens) ?? 0) },
                          { key: "completion", header: "Tokens sortie", render: (row) => formatNumber(asNumber(row.completion_tokens) ?? 0) },
                          { key: "cost", header: "Coût est.", render: (row) => usd(row.estimated_cost_usd) },
                        ]}
                      />
                    )}
                  </Card>
                </div>
              );
            }}
          </AsyncView>
        </div>
      </Card>
    </div>
  );
}
