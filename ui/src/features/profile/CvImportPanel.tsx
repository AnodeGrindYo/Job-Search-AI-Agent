import { useRef, useState, type DragEvent } from "react";
import { profileApi } from "../../api/endpoints/profile";
import { ApiError } from "../../api/http";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CheckboxField, TextAreaField } from "../../components/ui/Field";
import { RiskBanner } from "../../components/ui/RiskBanner";
import { useAction } from "../../hooks/useAction";
import { invalidateQueryCache } from "../../hooks/useQuery";
import { asArray, asNumber, asRecord, asString } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { useViewMode } from "../../state/ViewModeContext";

type Phase = "source" | "review" | "done";

const ACCEPTED = ".pdf,.docx,.doc,.odt,.txt,.md,.rtf";

const FR_BY_CODE: Record<string, string> = {
  CV_FILE_CONVERSION_EMPTY:
    "Je n'ai pas reussi a extraire de texte de ce fichier. Essayez un autre fichier (PDF texte ou DOCX) ou collez le texte de votre CV.",
  CV_FILE_IS_IMAGE:
    "Ce fichier est une image : FastJob ne peut pas en lire le texte. Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_NO_TEXT_LAYER:
    "Ce PDF ne contient pas de texte selectionnable, souvent parce que c'est un scan. Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_DEPENDENCY_MISSING:
    "Un composant necessaire pour lire ce type de fichier n'est pas disponible cote serveur. Essayez un PDF texte, un DOCX, ou collez le texte de votre CV.",
  CV_FILE_CONVERSION_FAILED:
    "Je n'ai pas reussi a lire ce fichier. Essayez un autre fichier ou collez le texte de votre CV.",
  LOCAL_MODEL_UNAVAILABLE: "Le moteur IA FastJob n'est pas disponible pour le moment.",
  LOCAL_MODEL_OFFLINE:
    "Le service IA FastJob ne repond pas pour le moment.",
  LOCAL_MODEL_TIMEOUT: "Le moteur IA FastJob a mis trop de temps a repondre.",
  LOCAL_MODEL_ERROR: "Le service IA FastJob a renvoye une erreur.",
  CV_EXTRACTION_FAILED: "FastJob n'a pas reussi a analyser ce CV automatiquement.",
};

function errorCode(error: ApiError | null): string | null {
  if (!error) return null;
  const code = asRecord(error.body).code;
  return typeof code === "string" ? code : null;
}

function frenchError(error: ApiError | null): string {
  const code = errorCode(error);
  if (code && FR_BY_CODE[code]) return FR_BY_CODE[code];
  return error?.message ?? "Une erreur est survenue.";
}

function isModelIssue(error: ApiError | null): boolean {
  const code = errorCode(error);
  return Boolean(code && code.startsWith("LOCAL_MODEL"));
}

function uploadDiagnostics(error: ApiError | null): string | null {
  const code = errorCode(error);
  if (!code || !code.startsWith("CV_FILE_")) {
    return null;
  }
  const body = asRecord(error?.body);
  const filename = asString(body.filename, "");
  const contentType = asString(body.content_type, "");
  const bytes = asNumber(body.bytes_received);
  const parts = [
    filename ? `fichier: ${filename}` : "",
    contentType ? `type: ${contentType}` : "",
    bytes !== null ? `taille recue: ${bytes} octets` : "",
  ].filter(Boolean);
  return parts.length > 0 ? parts.join(" - ") : null;
}

interface CvImportPanelProps {
  onImported?: () => void;
}

/**
 * CV import that keeps the user moving:
 *   1. Drop a file or paste text.
 *   2. Review the extracted text.
 *   3. Build the profile through the FastJob AI engine, or fall back without AI.
 */
export function CvImportPanel({ onImported }: CvImportPanelProps) {
  const { notify } = useToast();
  const { advanced } = useViewMode();
  const [phase, setPhase] = useState<Phase>("source");
  const [pasted, setPasted] = useState("");
  const [reviewText, setReviewText] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [recap, setRecap] = useState<Record<string, unknown> | null>(null);
  const [dragging, setDragging] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const convertFile = useAction(
    (f: File) =>
      profileApi.importCvFile(f, { overwrite, skipLlm: true, confirm: false }),
    {
      onSuccess: (result) => {
        const text = asString(asRecord(result).cv_text, "");
        setReviewText(text);
        setPhase("review");
        notify("Fichier lu. Relisez le texte avant l'analyse.", "success");
      },
    },
  );

  const extract = useAction(
    () =>
      profileApi.importCvText({
        cv_text: reviewText,
        overwrite,
        skip_llm: false,
        confirm: true,
      }),
    {
      onSuccess: (result) => {
        setRecap(asRecord(result));
        setPhase("done");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        invalidateQueryCache("openings.");
        notify("Profil enrichi depuis le CV.", "success");
        onImported?.();
      },
    },
  );

  const degraded = useAction(
    () =>
      profileApi.importCvText({ cv_text: reviewText, overwrite, degraded: true }),
    {
      onSuccess: (result) => {
        setRecap(asRecord(result));
        setPhase("done");
        invalidateQueryCache("profile.");
        invalidateQueryCache("assistant.");
        invalidateQueryCache("openings.");
        notify("Profil exploitable cree sans IA.", "success");
        onImported?.();
      },
    },
  );

  const handleFiles = (files: FileList | null) => {
    const picked = files?.[0];
    if (!picked) return;
    setFileName(picked.name);
    void convertFile.run(picked);
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    handleFiles(event.dataTransfer.files);
  };

  const reset = () => {
    setPhase("source");
    setPasted("");
    setReviewText("");
    setRecap(null);
    setFileName(null);
    convertFile.reset();
    extract.reset();
    degraded.reset();
  };

  if (phase === "source") {
    return (
      <div className="stack">
        <Card title="Importer mon CV">
          <div className="stack">
            <div
              className={dragging ? "dropzone is-dragging" : "dropzone"}
              onDragOver={(event) => {
                event.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              onClick={() => fileInput.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  fileInput.current?.click();
                }
              }}
            >
              <input
                ref={fileInput}
                type="file"
                accept={ACCEPTED}
                hidden
                onChange={(event) => handleFiles(event.target.files)}
              />
              {convertFile.pending ? (
                <p className="dropzone__title">Lecture de {fileName}...</p>
              ) : (
                <>
                  <p className="dropzone__title">Deposez votre CV ici</p>
                  <p className="dropzone__hint">
                    ou cliquez pour choisir un fichier: PDF, DOCX, ODT, TXT.
                    Le fichier est analyse par FastJob, sans modifier votre
                    profil avant validation.
                  </p>
                </>
              )}
            </div>

            {convertFile.error && (
              <RiskBanner kinds={[]} tone="warn">
                <div className="stack-sm">
                  <strong>{frenchError(convertFile.error)}</strong>
                  <span className="small muted">
                    FastJob a essaye ses extracteurs de document et d'OCR.
                    Reessayez avec le fichier CV original, un PDF exporte avec
                    couche texte, un DOCX, ou collez le texte du CV.
                  </span>
                  {uploadDiagnostics(convertFile.error) && (
                    <span className="small muted">
                      Diagnostic: {uploadDiagnostics(convertFile.error)}
                    </span>
                  )}
                </div>
              </RiskBanner>
            )}
          </div>
        </Card>

        {advanced && (
          <details className="disclosure">
            <summary>Coller le texte du CV</summary>
            <div className="stack" style={{ marginTop: 12 }}>
              <TextAreaField
                label="Texte du CV"
                rows={10}
                placeholder="Collez ici le contenu complet de votre CV..."
                value={pasted}
                onChange={(event) => setPasted(event.target.value)}
              />
              <div>
                <Button
                  disabled={!pasted.trim()}
                  onClick={() => {
                    setReviewText(pasted);
                    setPhase("review");
                  }}
                >
                  Continuer
                </Button>
              </div>
            </div>
          </details>
        )}
      </div>
    );
  }

  if (phase === "review") {
    const modelDown = isModelIssue(extract.error);
    return (
      <Card
        title="Relisez le texte avant l'analyse"
        actions={
          <Button variant="ghost" size="sm" onClick={reset}>
            Changer de source
          </Button>
        }
      >
        <div className="stack">
          <p className="small muted">
            Corrigez le texte si besoin. A l'etape suivante, FastJob extrait
            votre profil pour pouvoir prospecter et preparer les candidatures.
          </p>
          <TextAreaField
            label="Texte du CV"
            rows={14}
            value={reviewText}
            onChange={(event) => setReviewText(event.target.value)}
          />
          <CheckboxField
            label="Remplacer les informations existantes du profil"
            checked={overwrite}
            onChange={setOverwrite}
          />
          <RiskBanner kinds={["llm"]} tone="info">
            L'analyse utilise le moteur IA configure par FastJob. Verifiez
            ensuite le resultat dans vos preferences et votre CV.
          </RiskBanner>

          {extract.pending && (
            <RiskBanner kinds={["llm"]} tone="info">
              Analyse en cours. FastJob relit le CV, extrait les champs
              structures, puis remplit le profil et le CV de reference. Cette
              etape peut prendre un moment.
            </RiskBanner>
          )}

          {extract.error && (
            <RiskBanner kinds={[]} tone="warn">
              <div className="stack-sm">
                <strong>{frenchError(extract.error)}</strong>
                {modelDown ? (
                  <span className="small muted">
                    Votre texte est conserve. FastJob peut creer un profil
                    exploitable sans IA, que vous pourrez completer ou
                    re-analyser plus tard.
                  </span>
                ) : (
                  <span className="small muted">
                    Votre texte est conserve. Vous pouvez reessayer.
                  </span>
                )}
              </div>
            </RiskBanner>
          )}

          <div className="row-wrap">
            <Button
              busy={extract.pending}
              disabled={!reviewText.trim() || degraded.pending}
              onClick={() => void extract.run()}
            >
              {extract.error ? "Reessayer l'analyse" : "Analyser et enrichir mon profil"}
            </Button>
            {(modelDown || degraded.error) && (
              <Button
                variant="outline"
                busy={degraded.pending}
                disabled={!reviewText.trim() || extract.pending}
                onClick={() => void degraded.run()}
              >
                Continuer sans IA
              </Button>
            )}
          </div>
        </div>
      </Card>
    );
  }

  const recapRecord = asRecord(recap);
  const fieldsUpdated = asArray<string>(recapRecord.fields_updated);
  const skillsFound = asNumber(recapRecord.skills_found) ?? 0;
  const warnings = asArray<string>(recapRecord.warnings);
  const wasDegraded = recapRecord.degraded === true;

  return (
    <Card
      title={wasDegraded ? "Profil exploitable cree" : "Import termine"}
      actions={
        <Button variant="outline" size="sm" onClick={reset}>
          Importer un autre CV
        </Button>
      }
    >
      <div className="stack">
        {wasDegraded && (
          <RiskBanner kinds={[]} tone="info">
            Cree sans IA a partir de ce que FastJob a pu lire. Completez-le dans
            vos preferences, ou relancez l'analyse IA quand le moteur sera de
            nouveau disponible.
          </RiskBanner>
        )}
        <div className="row-wrap">
          <Badge tone="ok">{fieldsUpdated.length} champ(s) mis a jour</Badge>
          <Badge tone="brand">{skillsFound} competence(s) trouvee(s)</Badge>
          {warnings.length > 0 && (
            <Badge tone="warn">{warnings.length} avertissement(s)</Badge>
          )}
        </div>
        {fieldsUpdated.length > 0 && (
          <div>
            <strong className="small">Champs enrichis</strong>
            <div className="tags" style={{ marginTop: 6 }}>
              {fieldsUpdated.map((field) => (
                <span key={field} className="tag" style={{ paddingRight: 10 }}>
                  {field.split("_").join(" ")}
                </span>
              ))}
            </div>
          </div>
        )}
        {warnings.length > 0 && (
          <div>
            <strong className="small text-danger">Avertissements</strong>
            <ul className="small muted" style={{ margin: "6px 0 0", paddingLeft: 18 }}>
              {warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        )}
        <p className="small muted">
          Verifiez le resultat dans l'onglet Mon CV de reference.
        </p>
      </div>
    </Card>
  );
}
