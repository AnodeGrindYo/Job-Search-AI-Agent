import { useState } from "react";
import { interviewApi } from "../../api/endpoints/interview";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { Modal } from "../../components/ui/Modal";
import { useQuery } from "../../hooks/useQuery";
import { asArray, asString, pickList, unwrap } from "../../lib/format";

/** Interview technique library with per-technique detail. */
export function TechniquesPanel() {
  const query = useQuery(() => interviewApi.techniques(), [], {
    cacheKey: "interviews.techniques",
  });
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const detailQuery = useQuery(
    () =>
      selectedId
        ? interviewApi.technique(selectedId)
        : Promise.resolve({} as Record<string, unknown>),
    [selectedId],
    {
      enabled: Boolean(selectedId),
      cacheKey: `interviews.technique.${selectedId ?? "none"}`,
    },
  );

  const techniques = pickList<Record<string, unknown>>(query.data, "techniques");
  const detail = unwrap(detailQuery.data ?? {});

  return (
    <Card title="Bibliothèque de techniques">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => techniques.length === 0}
        emptyTitle="Aucune technique disponible"
      >
        {() => (
          <div className="grid-cards">
            {techniques.map((technique) => (
              <button
                key={asString(technique.id)}
                type="button"
                className="stat"
                style={{ cursor: "pointer", textAlign: "left", border: "1px solid var(--ink-200)" }}
                onClick={() => setSelectedId(asString(technique.id))}
              >
                <span className="row" style={{ justifyContent: "space-between" }}>
                  <strong className="small">{asString(technique.title)}</strong>
                  <Badge tone="info">{asString(technique.category)}</Badge>
                </span>
                <span className="small muted">{asString(technique.goal, "")}</span>
              </button>
            ))}
          </div>
        )}
      </AsyncView>

      {selectedId && (
        <Modal title={asString(detail.title, "Technique")} onClose={() => setSelectedId(null)}>
          {detailQuery.loading ? (
            <p className="muted small">Chargement…</p>
          ) : (
            <div className="stack-sm">
              <p className="small">{asString(detail.goal, "")}</p>
              {asArray<string>(detail.when_to_use).length > 0 && (
                <>
                  <strong className="small">Quand l'utiliser</strong>
                  <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
                    {asArray<string>(detail.when_to_use).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </>
              )}
              {asArray<string>(detail.steps).length > 0 && (
                <>
                  <strong className="small">Étapes</strong>
                  <ol className="small" style={{ margin: 0, paddingLeft: 18 }}>
                    {asArray<string>(detail.steps).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ol>
                </>
              )}
              {asArray<string>(detail.tips).length > 0 && (
                <>
                  <strong className="small">Conseils</strong>
                  <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
                    {asArray<string>(detail.tips).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          )}
        </Modal>
      )}
    </Card>
  );
}
