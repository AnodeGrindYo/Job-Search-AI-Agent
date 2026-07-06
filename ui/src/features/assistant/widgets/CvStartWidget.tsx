import { useState } from "react";
import { Button } from "../../../components/ui/Button";
import { CvImportPanel } from "../../profile/CvImportPanel";
import { CvChatBuilder } from "../../cv/CvChatBuilder";
import { WidgetShell } from "./WidgetShell";

type CvStartMode = "import" | "build";

export function CvStartWidget({
  initialMode = "import",
  onRefreshContext,
}: {
  initialMode?: CvStartMode;
  onRefreshContext?: () => void;
}) {
  const [mode, setMode] = useState<CvStartMode>(initialMode);

  return (
    <WidgetShell title="Votre CV de depart" icon="cv" to="/cv">
      <div className="stack">
        <p className="small muted">
          Choisissez le chemin le plus simple maintenant. FastJob garde ce fil
          comme historique de construction du dossier.
        </p>
        <div className="row-wrap">
          <Button
            variant={mode === "import" ? "primary" : "outline"}
            size="sm"
            onClick={() => setMode("import")}
          >
            Importer un fichier
          </Button>
          <Button
            variant={mode === "build" ? "primary" : "outline"}
            size="sm"
            onClick={() => setMode("build")}
          >
            Construire en discutant
          </Button>
        </div>
        {mode === "import" ? (
          <CvImportPanel onImported={() => onRefreshContext?.()} />
        ) : (
          <CvChatBuilder
            onProfileBuilt={() => onRefreshContext?.()}
            onReviewManually={() => onRefreshContext?.()}
          />
        )}
      </div>
    </WidgetShell>
  );
}
