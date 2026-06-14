import { useState } from "react";
import { sourcesApi } from "../../api/endpoints/sources";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

/** Search this source now with safe defaults (simulation, bounded pages). */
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
          dryRun ? "Recherche simulée : rien n'a été importé." : "Recherche lancée.",
          "success",
        ),
    },
  );

  return (
    <Card title="Chercher sur cette source">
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
          label="Simulation : rien ne sera importé"
          checked={dryRun}
          onChange={setDryRun}
        />
        <CheckboxField
          label="Analyse des offres par IA locale"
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
            {useLlm ? "Le modèle local analysera les pages." : ""}
          </RiskBanner>
        )}
        {crawl.error && <p className="small text-danger">{crawl.error.message}</p>}
        <div>
          <Button busy={crawl.pending} onClick={() => void crawl.run()}>
            {dryRun ? "Simuler la recherche" : "Chercher maintenant"}
          </Button>
        </div>
        {crawl.result != null && (
          <details>
            <summary className="small">Résultat de la recherche</summary>
            <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
              {JSON.stringify(crawl.result, null, 2)}
            </pre>
          </details>
        )}
      </div>
    </Card>
  );
}
