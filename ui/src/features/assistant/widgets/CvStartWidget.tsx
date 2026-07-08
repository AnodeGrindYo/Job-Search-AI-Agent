import { useEffect, useRef, useState } from "react";
import { Button } from "../../../components/ui/Button";
import { CvImportPanel } from "../../profile/CvImportPanel";
import { WidgetShell } from "./WidgetShell";

type CvStartMode = "import" | "build";

export function CvStartWidget({
  initialMode = "import",
  onRefreshContext,
  onStartBuild,
}: {
  initialMode?: CvStartMode;
  onRefreshContext?: () => void;
  onStartBuild?: () => void;
}) {
  const [mode, setMode] = useState<CvStartMode>(initialMode);
  const [importActive, setImportActive] = useState(false);
  const startedBuild = useRef(false);

  const startBuild = () => {
    setMode("build");
    if (startedBuild.current) {
      return;
    }
    startedBuild.current = true;
    onStartBuild?.();
  };

  useEffect(() => {
    if (initialMode === "build") {
      startBuild();
    }
  }, [initialMode]);

  return (
    <WidgetShell title="Votre CV de depart" icon="cv" to="/cv">
      <div className="stack">
        {mode === "import" ? (
          <>
            <CvImportPanel
              onImported={() => onRefreshContext?.()}
              onImportStateChange={setImportActive}
            />
            {!importActive && (
              <div>
                <Button variant="outline" size="sm" onClick={startBuild}>
                  Je n'ai pas de fichier CV
                </Button>
              </div>
            )}
          </>
        ) : (
          <p className="small muted">
            Repondez dans la zone de saisie principale du chat. Je garde les
            questions et vos reponses dans ce fil.
          </p>
        )}
      </div>
    </WidgetShell>
  );
}
