import { useState, type ReactNode } from "react";
import { adminSourcesApi } from "../../api/endpoints/adminSources";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField, TextField } from "../../components/ui/Field";
import { RiskBanner, type RiskKind } from "../../components/ui/RiskBanner";
import { useAction, type ActionState } from "../../hooks/useAction";
import { useToast } from "../../state/ToastContext";

/** Shared card frame for a discovery operation with risks + result dump. */
function OpCard({
  title,
  description,
  risks,
  showRisks,
  action,
  runLabel,
  children,
}: {
  title: string;
  description: string;
  risks: RiskKind[];
  showRisks: boolean;
  action: ActionState<[], unknown>;
  runLabel: string;
  children?: ReactNode;
}) {
  return (
    <Card title={title}>
      <div className="stack">
        <p className="small muted">{description}</p>
        {children}
        {showRisks && risks.length > 0 && (
          <RiskBanner kinds={risks}>
            Cette exécution est réelle : actions externes effectives.
          </RiskBanner>
        )}
        {action.error && <p className="small text-danger">{action.error.message}</p>}
        <div>
          <Button busy={action.pending} onClick={() => void action.run()}>
            {runLabel}
          </Button>
        </div>
        {action.result != null && (
          <details>
            <summary className="small">Résultat</summary>
            <pre className="mono prewrap small" style={{ maxHeight: 220, overflow: "auto" }}>
              {JSON.stringify(action.result, null, 2)}
            </pre>
          </details>
        )}
      </div>
    </Card>
  );
}

/** Discovery operations: seed, crawl-run, active discovery, expand, harvest. */
export function DiscoveryOpsPanel() {
  const { notify } = useToast();

  // Seed
  const seed = useAction(() => adminSourcesApi.seed(), {
    onSuccess: () => notify("Catalogue de départ installé ✓", "success"),
  });

  // Crawl run
  const [crawlDry, setCrawlDry] = useState(true);
  const [crawlLlm, setCrawlLlm] = useState(false);
  const [crawlMax, setCrawlMax] = useState("5");
  const crawlRun = useAction(() =>
    adminSourcesApi.crawlRun({
      dry_run: crawlDry,
      enable_llm_extraction: crawlLlm,
      confirm_network_access: !crawlDry,
      max_sources: crawlMax ? Number(crawlMax) : null,
    }),
  );

  // Active discovery
  const [discoveryDry, setDiscoveryDry] = useState(true);
  const [seeds, setSeeds] = useState("");
  const discover = useAction(() =>
    adminSourcesApi.discoverActive({
      dry_run: discoveryDry,
      confirm_network_access: !discoveryDry,
      confirm_llm_usage: !discoveryDry,
      query_seeds: seeds
        ? seeds
            .split("\n")
            .map((line) => line.trim())
            .filter(Boolean)
        : null,
    }),
  );

  // Expand registry
  const [expandDry, setExpandDry] = useState(true);
  const [expandLimit, setExpandLimit] = useState("5");
  const expand = useAction(() =>
    adminSourcesApi.expandRegistry({
      dry_run: expandDry,
      confirm_network_access: !expandDry,
      limit_sources: expandLimit ? Number(expandLimit) : null,
    }),
  );

  // Harvest
  const [harvestDry, setHarvestDry] = useState(true);
  const [seedUrls, setSeedUrls] = useState("");
  const harvest = useAction(() =>
    adminSourcesApi.harvestDiscovery({
      dry_run: harvestDry,
      confirm_network_access: !harvestDry,
      seed_urls: seedUrls
        ? seedUrls
            .split("\n")
            .map((line) => line.trim())
            .filter(Boolean)
        : [],
    }),
  );

  return (
    <div className="grid-2">
      <OpCard
        title="Installer le catalogue de départ"
        description="Insère les sources connues et fiables (aucun accès réseau)."
        risks={[]}
        showRisks={false}
        action={seed}
        runLabel="📦 Installer les sources de départ"
      />

      <OpCard
        title="Crawl ciblé par filtres"
        description="Lance un crawl sur une sélection de sources du catalogue."
        risks={crawlLlm ? ["network", "llm"] : ["network"]}
        showRisks={!crawlDry}
        action={crawlRun}
        runLabel={crawlDry ? "Simuler le crawl" : "🌐 Lancer le crawl"}
      >
        <div className="form-grid">
          <TextField
            label="Sources maximum"
            type="number"
            value={crawlMax}
            onChange={(event) => setCrawlMax(event.target.value)}
          />
        </div>
        <CheckboxField label="Simulation (dry-run)" checked={crawlDry} onChange={setCrawlDry} />
        <CheckboxField
          label="Extraction des offres par IA locale"
          checked={crawlLlm}
          onChange={setCrawlLlm}
        />
      </OpCard>

      <OpCard
        title="Découverte active assistée par IA"
        description="Génère des requêtes de recherche, explore le web et classe les sites trouvés."
        risks={["network", "llm"]}
        showRisks={!discoveryDry}
        action={discover}
        runLabel={discoveryDry ? "Simuler la découverte" : "🧭 Lancer la découverte"}
      >
        <TextAreaField
          label="Idées de requêtes (une par ligne, optionnel)"
          rows={3}
          placeholder={"offres emploi développeur Toulouse\njob board tech France"}
          value={seeds}
          onChange={(event) => setSeeds(event.target.value)}
        />
        <CheckboxField
          label="Simulation (dry-run)"
          checked={discoveryDry}
          onChange={setDiscoveryDry}
        />
      </OpCard>

      <OpCard
        title="Étendre depuis les sources connues"
        description="Suit les liens des sources existantes pour découvrir de nouveaux sites."
        risks={["network"]}
        showRisks={!expandDry}
        action={expand}
        runLabel={expandDry ? "Simuler l'extension" : "🔗 Étendre le catalogue"}
      >
        <div className="form-grid">
          <TextField
            label="Sources explorées max"
            type="number"
            value={expandLimit}
            onChange={(event) => setExpandLimit(event.target.value)}
          />
        </div>
        <CheckboxField label="Simulation (dry-run)" checked={expandDry} onChange={setExpandDry} />
      </OpCard>

      <OpCard
        title="Moissonner depuis des URLs"
        description="Visite des pages de départ et récolte les liens ressemblant à des sites emploi."
        risks={["network"]}
        showRisks={!harvestDry}
        action={harvest}
        runLabel={harvestDry ? "Simuler la moisson" : "🌾 Moissonner"}
      >
        <TextAreaField
          label="URLs de départ (une par ligne)"
          rows={3}
          placeholder="https://exemple.com/annuaire-entreprises"
          value={seedUrls}
          onChange={(event) => setSeedUrls(event.target.value)}
        />
        <CheckboxField label="Simulation (dry-run)" checked={harvestDry} onChange={setHarvestDry} />
      </OpCard>
    </div>
  );
}
