import { useState } from "react";
import { candidatesApi } from "../../api/endpoints/candidates";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { DataTable } from "../../components/ui/DataTable";
import { SelectField, TextField } from "../../components/ui/Field";
import { Pagination } from "../../components/ui/Pagination";
import { useAction } from "../../hooks/useAction";
import { useDebounce } from "../../hooks/useDebounce";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asRecord, asString, formatScore, pickList } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { BulkPromoteModal } from "./BulkPromoteModal";

const PAGE_SIZE = 25;

/** Review queue for discovered source candidates: keep, reject, promote. */
export function CandidatesPanel() {
  const { notify } = useToast();
  const [reviewStatus, setReviewStatus] = useState("");
  const [promoted, setPromoted] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [domain, setDomain] = useState("");
  const [minConfidence, setMinConfidence] = useState("");
  const [minLlmScore, setMinLlmScore] = useState("");
  const [offset, setOffset] = useState(0);
  const [bulkOpen, setBulkOpen] = useState(false);
  const debouncedDomain = useDebounce(domain);

  const query = useQuery(
    () =>
      candidatesApi.list({
        review_status: reviewStatus || undefined,
        promoted: promoted || undefined,
        source_type: sourceType || undefined,
        domain: debouncedDomain || undefined,
        min_confidence: minConfidence || undefined,
        min_llm_score: minLlmScore || undefined,
        sort: "confidence_score",
        order: "desc",
        limit: PAGE_SIZE,
        offset,
      }),
    [reviewStatus, promoted, sourceType, debouncedDomain, minConfidence, minLlmScore, offset],
  );

  const review = useAction(
    (candidateId: number, status: string) =>
      candidatesApi.review(candidateId, { review_status: status }),
    {
      onSuccess: () => {
        notify("Revue enregistrée ✓", "success");
        query.refresh();
      },
    },
  );

  const promote = useAction(
    (candidateId: number) => candidatesApi.promote(candidateId),
    {
      onSuccess: () => {
        notify("Source promue au catalogue ✓", "success");
        query.refresh();
      },
    },
  );

  const candidates = pickList<Record<string, unknown>>(query.data, "candidates");
  const total = asNumber(asRecord(query.data).total);

  return (
    <div className="stack">
      <div className="card" style={{ padding: 14 }}>
        <div className="form-grid">
          <SelectField
            label="Statut de revue"
            value={reviewStatus}
            onChange={(event) => {
              setOffset(0);
              setReviewStatus(event.target.value);
            }}
          >
            <option value="">Tous</option>
            <option value="pending">À examiner</option>
            <option value="accepted">Gardés</option>
            <option value="rejected">Rejetés</option>
          </SelectField>
          <SelectField
            label="Promotion"
            value={promoted}
            onChange={(event) => {
              setOffset(0);
              setPromoted(event.target.value);
            }}
          >
            <option value="">Tous</option>
            <option value="true">Déjà promus</option>
            <option value="false">Non promus</option>
          </SelectField>
          <SelectField
            label="Type"
            value={sourceType}
            onChange={(event) => {
              setOffset(0);
              setSourceType(event.target.value);
            }}
          >
            <option value="">Tous types</option>
            <option value="job_board">Job board</option>
            <option value="company_careers">Page carrières</option>
            <option value="ats">ATS</option>
            <option value="aggregator">Agrégateur</option>
          </SelectField>
          <TextField
            label="Domaine"
            placeholder="ex. : exemple.com"
            value={domain}
            onChange={(event) => {
              setOffset(0);
              setDomain(event.target.value);
            }}
          />
          <SelectField
            label="Confiance min."
            value={minConfidence}
            onChange={(event) => {
              setOffset(0);
              setMinConfidence(event.target.value);
            }}
          >
            <option value="">Toutes</option>
            <option value="0.5">≥ 50 %</option>
            <option value="0.7">≥ 70 %</option>
            <option value="0.9">≥ 90 %</option>
          </SelectField>
          <SelectField
            label="Score IA min."
            value={minLlmScore}
            onChange={(event) => {
              setOffset(0);
              setMinLlmScore(event.target.value);
            }}
          >
            <option value="">Tous</option>
            <option value="0.5">≥ 50 %</option>
            <option value="0.7">≥ 70 %</option>
          </SelectField>
          <div className="field" style={{ justifyContent: "flex-end" }}>
            <Button variant="outline" onClick={() => setBulkOpen(true)}>
              🚀 Promotion en lot…
            </Button>
          </div>
        </div>
      </div>

      {(review.error || promote.error) && (
        <p className="small text-danger" role="alert">
          {(review.error ?? promote.error)?.message}
        </p>
      )}

      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => candidates.length === 0}
        emptyTitle="Aucune source candidate"
        emptyHint="Lancez une opération de découverte pour en trouver."
      >
        {() => (
          <div className="card" style={{ padding: 8 }}>
            <DataTable
              rows={candidates}
              rowKey={(row) => asString(row.id, "?")}
              columns={[
                {
                  key: "domain",
                  header: "Site",
                  render: (row) => (
                    <div className="stack-sm" style={{ gap: 2 }}>
                      <strong>{asString(row.domain ?? row.url)}</strong>
                      <span className="small muted">
                        {asString(row.source_type_candidate, "")}
                      </span>
                    </div>
                  ),
                },
                {
                  key: "confidence",
                  header: "Confiance",
                  render: (row) => formatScore(row.confidence),
                },
                {
                  key: "llm",
                  header: "Score IA",
                  render: (row) => formatScore(row.llm_score),
                },
                {
                  key: "review",
                  header: "Revue",
                  render: (row) => <StatusBadge status={row.review_status} />,
                },
                {
                  key: "promoted",
                  header: "Promu",
                  render: (row) =>
                    row.promoted_source_id || row.promoted ? (
                      <Badge tone="ok">✓</Badge>
                    ) : (
                      <span className="muted">—</span>
                    ),
                },
                {
                  key: "actions",
                  header: "",
                  render: (row) => {
                    const candidateId = asNumber(row.id);
                    if (candidateId === null) {
                      return null;
                    }
                    return (
                      <div className="row" style={{ gap: 6 }}>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void review.run(candidateId, "accepted")}
                        >
                          Garder
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => void review.run(candidateId, "rejected")}
                        >
                          Rejeter
                        </Button>
                        <Button
                          size="sm"
                          onClick={() => void promote.run(candidateId)}
                        >
                          Promouvoir
                        </Button>
                      </div>
                    );
                  },
                },
              ]}
            />
            <Pagination
              offset={offset}
              limit={PAGE_SIZE}
              count={candidates.length}
              total={total}
              onChange={setOffset}
            />
          </div>
        )}
      </AsyncView>

      {bulkOpen && (
        <BulkPromoteModal
          onClose={() => setBulkOpen(false)}
          onDone={() => {
            setBulkOpen(false);
            query.refetch();
          }}
        />
      )}
    </div>
  );
}
