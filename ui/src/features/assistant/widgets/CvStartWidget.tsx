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
        {mode === "import" ? (
          <>
            <CvImportPanel onImported={() => onRefreshContext?.()} />
            <div>
              <Button variant="outline" size="sm" onClick={() => setMode("build")}>
                Je n'ai pas de fichier CV
              </Button>
            </div>
          </>
        ) : (
          <>
            <CvChatBuilder
              onProfileBuilt={() => onRefreshContext?.()}
              onReviewManually={() => onRefreshContext?.()}
            />
            <div>
              <Button variant="outline" size="sm" onClick={() => setMode("import")}>
                Importer un fichier a la place
              </Button>
            </div>
          </>
        )}
      </div>
    </WidgetShell>
  );
}
