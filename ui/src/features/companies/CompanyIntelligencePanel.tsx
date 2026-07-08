import { useState } from "react";
import { companiesApi } from "../../api/endpoints/companies";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { StructuredKeyValueList } from "../../components/ui/KeyValueList";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Company intelligence: stored analysis + refresh controls. */
export function CompanyIntelligencePanel({ companyId }: { companyId: number }) {
  const { notify } = useToast();
  const query = useQuery(() => companiesApi.intelligence(companyId), [companyId], {
    cacheKey: `companies.intelligence.${companyId}`,
  });
  const [realRun, setRealRun] = useState(false);
  const [useLlm, setUseLlm] = useState(false);
  const [maxPages, setMaxPages] = useState("10");
  const [includeOpeningUrls, setIncludeOpeningUrls] = useState(true);
  const [includeSourceUrls, setIncludeSourceUrls] = useState(false);

  const recrawl = useAction(
    () =>
      companiesApi.recrawl(companyId, {
        dry_run: !realRun,
        skip_llm: !useLlm,
        max_pages_per_company: maxPages ? Number(maxPages) : undefined,
        include_opening_urls: includeOpeningUrls,
        include_source_urls: includeSourceUrls,
      }),
    {
      onSuccess: () => {
        notify(
          realRun
            ? "Mise a jour lancee. L'analyse sera rafraichie."
            : "Verification effectuee sans navigation externe.",
          "success",
        );
        query.refetch();
      },
    },
  );

  return (
    <div className="stack">
      <Card title="Mettre a jour l'analyse">
        <div className="stack-sm">
          <p className="small muted">
            Relit les pages publiques de l'entreprise puis reconstruit l'analyse.
          </p>
          <CheckboxField
            label="Naviguer sur les pages publiques"
            checked={realRun}
            onChange={setRealRun}
          />
          <div className="form-grid">
            <TextField
              label="Pages max a relire"
              type="number"
              value={maxPages}
              onChange={(event) => setMaxPages(event.target.value)}
            />
          </div>
          <CheckboxField
            label="Inclure les URLs des offres"
            checked={includeOpeningUrls}
            onChange={setIncludeOpeningUrls}
          />
          <CheckboxField
            label="Inclure les URLs des sources"
            checked={includeSourceUrls}
            onChange={setIncludeSourceUrls}
          />
          <CheckboxField
            label="Rediger l'analyse avec le moteur IA FastJob"
            checked={useLlm}
            onChange={setUseLlm}
          />
          {(realRun || useLlm) && (
            <RiskBanner
              kinds={[
                ...(realRun ? (["network"] as const) : []),
                ...(useLlm ? (["llm"] as const) : []),
              ]}
            >
              {realRun ? "Des pages externes seront visitees. " : ""}
              {useLlm ? "Le moteur IA configure par FastJob sera utilise." : ""}
            </RiskBanner>
          )}
          {recrawl.error && (
            <p className="small text-danger">{recrawl.error.message}</p>
          )}
          <div>
            <Button busy={recrawl.pending} onClick={() => void recrawl.run()}>
              {realRun ? "Mettre a jour maintenant" : "Verifier sans navigation"}
            </Button>
          </div>
        </div>
      </Card>

      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={(payload) => Object.keys(unwrap(payload)).length === 0}
        emptyTitle="Pas encore d'analyse pour cette entreprise"
        emptyHint="Lancez une mise a jour pour construire l'analyse."
      >
        {(payload) => {
          const intel = unwrap(payload);
          return (
            <Card title="Analyse enregistree">
              <StructuredKeyValueList data={intel} />
            </Card>
          );
        }}
      </AsyncView>
    </div>
  );
}
