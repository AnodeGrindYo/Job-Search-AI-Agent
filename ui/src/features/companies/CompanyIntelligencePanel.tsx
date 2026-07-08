import { useState } from "react";
import { companiesApi } from "../../api/endpoints/companies";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";

/** Company intelligence: stored analysis + refresh (recrawl) controls. */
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
            ? "Mise à jour lancée — l'analyse sera rafraîchie."
            : "Simulation effectuée (aucun accès réseau).",
          "success",
        );
        query.refetch();
      },
    },
  );

  return (
    <div className="stack">
      <Card title="Mettre à jour l'analyse">
        <div className="stack-sm">
          <p className="small muted">
            Recollecte les pages publiques de l'entreprise puis reconstruit
            l'analyse.
          </p>
          <CheckboxField
            label="Exécution réelle (sinon simulation)"
            checked={realRun}
            onChange={setRealRun}
          />
          <div className="form-grid">
            <TextField
              label="Pages max à recollecter"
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
            label="Rédiger l'analyse avec le moteur IA FastJob"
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
              {realRun ? "Des pages externes seront visitées. " : ""}
              {useLlm ? "Le moteur IA configure par FastJob sera utilise." : ""}
            </RiskBanner>
          )}
          {recrawl.error && (
            <p className="small text-danger">{recrawl.error.message}</p>
          )}
          <div>
            <Button busy={recrawl.pending} onClick={() => void recrawl.run()}>
              {realRun ? "Mettre à jour maintenant" : "Simuler la mise à jour"}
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
        emptyHint="Lancez une mise à jour pour construire l'analyse."
      >
        {(payload) => {
          const intel = unwrap(payload);
          const sections = Object.entries(intel).filter(
            ([, value]) => value !== null && value !== "",
          );
          return (
            <Card title="Analyse stockée">
              <dl className="kv">
                {sections.map(([key, value]) => (
                  <div key={key} style={{ display: "contents" }}>
                    <dt>{key.split("_").join(" ")}</dt>
                    <dd className="prewrap">
                      {typeof value === "object"
                        ? JSON.stringify(value, null, 1)
                        : asString(value)}
                    </dd>
                  </div>
                ))}
              </dl>
            </Card>
          );
        }}
      </AsyncView>
    </div>
  );
}
