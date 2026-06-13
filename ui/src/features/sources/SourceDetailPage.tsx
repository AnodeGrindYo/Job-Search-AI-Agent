import { useState } from "react";
import { useParams } from "react-router-dom";
import { sourcesApi } from "../../api/endpoints/sources";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { SelectField } from "../../components/ui/Field";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asString, formatDateTime, formatPercent, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { SourceFormModal } from "./SourceFormModal";
import { SourceCrawlCard } from "./SourceCrawlCard";
import { SourcePlanningCard } from "./SourcePlanningCard";

/** Source sheet: configuration, status, crawl trigger, planning override. */
export function SourceDetailPage() {
  const { sourceId } = useParams();
  const id = Number(sourceId);
  const { notify } = useToast();
  const [editOpen, setEditOpen] = useState(false);

  const query = useQuery(() => sourcesApi.get(id), [id]);

  const setStatus = useAction(
    (status: string) => sourcesApi.setStatus(id, status),
    {
      onSuccess: () => {
        notify("Statut mis à jour ✓", "success");
        query.refetch();
      },
    },
  );

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {(payload) => {
        const source = unwrap(payload);
        return (
          <>
            <PageHeader
              title={asString(source.source_name, "Source")}
              subtitle={asString(source.root_url, "")}
              actions={
                <Button variant="outline" onClick={() => setEditOpen(true)}>
                  ✏️ Modifier
                </Button>
              }
            />
            <div className="stack">
              <div className="grid-2">
                <Card
                  title="Configuration"
                  actions={<StatusBadge status={source.status} />}
                >
                  <div className="stack">
                    <KeyValueList
                      items={[
                        { label: "Type", value: asString(source.source_type) },
                        { label: "Accès", value: asString(source.access_mode) },
                        { label: "Parser", value: asString(source.parser_name) },
                        {
                          label: "Fiabilité",
                          value: formatPercent(source.success_rate),
                        },
                        {
                          label: "Offres collectées",
                          value: asString(source.openings_count, "0"),
                        },
                        {
                          label: "Dernier contrôle",
                          value: formatDateTime(source.last_checked_at),
                        },
                        { label: "Notes", value: asString(source.notes) },
                      ]}
                    />
                    <SelectField
                      label="Changer le statut"
                      value={asString(source.status, "pending")}
                      onChange={(event) => void setStatus.run(event.target.value)}
                    >
                      <option value="active">Active</option>
                      <option value="pending">En attente</option>
                      <option value="seed">Seed (catalogue initial)</option>
                      <option value="inactive">Inactive</option>
                      <option value="disabled">Désactivée</option>
                      <option value="broken">Cassée</option>
                    </SelectField>
                    {setStatus.error && (
                      <p className="small text-danger">{setStatus.error.message}</p>
                    )}
                  </div>
                </Card>
                <SourceCrawlCard sourceId={id} />
              </div>
              <SourcePlanningCard
                sourceId={id}
                planning={source.planning}
                onChanged={query.refetch}
              />
            </div>

            {editOpen && (
              <SourceFormModal
                source={source}
                onClose={() => setEditOpen(false)}
                onSaved={() => {
                  setEditOpen(false);
                  query.refetch();
                }}
              />
            )}
          </>
        );
      }}
    </AsyncView>
  );
}
