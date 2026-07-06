import { useState } from "react";
import { sourcesApi } from "../../api/endpoints/sources";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

/** "Scan this source now" with safe defaults (dry-run, bounded pages). */
export function SourceCrawlCard({ sourceId }: { sourceId: number }) {
  const { notify } = useToast();
  const [dryRun, setDryRun] = useState(true);
  const [useLlm, setUseLlm] = useState(false);
  const [pageLimit, setPageLimit] = useState("5");

  const crawl = useAction(
    () =>
      sourcesApi.crawl(sourceId, {
        dry_run: dryRun,
        enable_llm_extraction: useLlm,
        page_limit: pageLimit ? Number(pageLimit) : null,
      }),
    {
      onSuccess: () =>
        notify(
          dryRun ? "Scan simulé (dry-run) " : "Scan lancé ",
          "success",
        ),
    },
  );

  return (
    <Card title="Scanner cette source">
      <div className="stack">
        <div className="form-grid">
          <TextField
            label="Pages maximum"
            type="number"
            value={pageLimit}
            onChange={(event) => setPageLimit(event.target.value)}
          />
        </div>
        <CheckboxField
          label="Simulation (dry-run)"
          checked={dryRun}
          onChange={setDryRun}
        />
        <CheckboxField
          label="Extraction des offres par le moteur IA FastJob"
          checked={useLlm}
          onChange={setUseLlm}
        />
        {(!dryRun || useLlm) && (
          <RiskBanner
            kinds={[
              ...(!dryRun ? (["network"] as const) : []),
              ...(useLlm ? (["llm"] as const) : []),
            ]}
          >
            {!dryRun ? "Le site sera réellement visité. " : ""}
            {useLlm ? "Le moteur IA configure par FastJob analysera les pages." : ""}
          </RiskBanner>
        )}
        {crawl.error && <p className="small text-danger">{crawl.error.message}</p>}
        <div>
          <Button busy={crawl.pending} onClick={() => void crawl.run()}>
            {dryRun ? "Simuler le scan" : "Scanner maintenant"}
          </Button>
        </div>
        {crawl.result != null && (
          <details>
            <summary className="small">Résultat du scan</summary>
            <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
              {JSON.stringify(crawl.result, null, 2)}
            </pre>
          </details>
        )}
      </div>
    </Card>
  );
}
