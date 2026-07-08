import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { cvApi } from "../../api/endpoints/cv";
import { ApiError } from "../../api/http";
import { Button } from "../ui/Button";
import { Icon } from "../ui/Icon";
import { useAuth } from "../../state/AuthContext";
import { ASSISTANT_CONVERSATION_CHANGED } from "../../features/assistant/conversationStore";
import {
  loadCvBuilderProgress,
  type CvBuilderProgress,
} from "../../features/cv/cvBuilderProgress";
import { asArray, asRecord, asString } from "../../lib/format";

interface CvLivePreviewPanelProps {
  open: boolean;
  onClose: () => void;
}

function previewText(value: string): string {
  const normalized = value.replace(/\s+/g, " ").trim();
  return normalized.length > 120 ? `${normalized.slice(0, 119)}...` : normalized;
}

function profileHasContent(profile: unknown): boolean {
  const record = asRecord(profile);
  return Boolean(
    asString(record.headline, "") ||
      asString(record.summary, "") ||
      asArray(record.target_roles).length > 0 ||
      asArray(record.core_skills).length > 0 ||
      asArray(record.experiences).length > 0,
  );
}

export function CvLivePreviewPanel({ open, onClose }: CvLivePreviewPanelProps) {
  const { me } = useAuth();
  const navigate = useNavigate();
  const userId = me?.user_id ?? null;
  const [progress, setProgress] = useState<CvBuilderProgress>(() =>
    loadCvBuilderProgress(userId),
  );
  const [profileReady, setProfileReady] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  const ratio = progress.total > 0 ? progress.collected / progress.total : 0;
  const percent = Math.round(ratio * 100);

  useEffect(() => {
    const refresh = () => setProgress(loadCvBuilderProgress(userId));
    refresh();
    window.addEventListener(ASSISTANT_CONVERSATION_CHANGED, refresh);
    window.addEventListener("storage", refresh);
    return () => {
      window.removeEventListener(ASSISTANT_CONVERSATION_CHANGED, refresh);
      window.removeEventListener("storage", refresh);
    };
  }, [userId]);

  useEffect(() => {
    let active = true;
    if (!open) {
      return () => {
        active = false;
      };
    }
    void cvApi
      .getProfile()
      .then((profile) => {
        if (active) {
          setProfileReady(profileHasContent(profile));
        }
      })
      .catch(() => {
        if (active) {
          setProfileReady(false);
        }
      });
    return () => {
      active = false;
    };
  }, [open, progress.collected]);

  useEffect(() => {
    return () => {
      if (pdfUrl) {
        URL.revokeObjectURL(pdfUrl);
      }
    };
  }, [pdfUrl]);

  const nextLabel = useMemo(() => {
    if (profileReady) {
      return "CV general disponible";
    }
    if (progress.collected === 0) {
      return "Aucun element collecte";
    }
    if (progress.complete) {
      return "Generation du CV en cours";
    }
    return `${progress.total - progress.collected} element(s) restant(s)`;
  }, [profileReady, progress.collected, progress.complete, progress.total]);

  const requestCorrection = (label?: string) => {
    const text = label
      ? `Je veux corriger la partie ${label} de mon CV.`
      : "Je veux corriger mon CV.";
    const dispatchPrefill = () => {
      window.dispatchEvent(
        new CustomEvent("fastjob:chat-prefill", {
          detail: { text },
        }),
      );
    };
    navigate("/");
    window.setTimeout(dispatchPrefill, 80);
    window.setTimeout(dispatchPrefill, 300);
    onClose();
  };

  const showPdf = useCallback(async () => {
    setPdfLoading(true);
    setPdfError(null);
    try {
      const blob = await cvApi.profilePdf();
      if (pdfUrl) {
        URL.revokeObjectURL(pdfUrl);
      }
      setPdfUrl(URL.createObjectURL(blob));
    } catch (error) {
      setPdfError(
        error instanceof ApiError
          ? error.message
          : "Apercu PDF indisponible pour le moment.",
      );
    } finally {
      setPdfLoading(false);
    }
  }, [pdfUrl]);

  useEffect(() => {
    if (!open || !profileReady || !progress.complete || pdfUrl || pdfLoading) {
      return;
    }
    void showPdf();
  }, [open, pdfLoading, pdfUrl, profileReady, progress.complete, showPdf]);

  if (!open) {
    return null;
  }

  return (
    <aside className="cv-preview-panel" aria-label="CV en construction">
      <div className="cv-preview-panel__header">
        <div>
          <strong>CV en construction</strong>
          <div className="small muted">{nextLabel}</div>
        </div>
        <button
          type="button"
          className="cv-preview-panel__close"
          onClick={onClose}
          aria-label="Fermer l'apercu CV"
        >
          x
        </button>
      </div>

      <div className="cv-preview-meter" aria-label={`${percent}% du CV collecte`}>
        <span style={{ width: `${percent}%` }} />
      </div>

      {progress.sections.length === 0 ? (
        <div className="cv-preview-empty">
          <Icon name="cv" size={22} />
          <span>Les elements du CV apparaitront ici pendant la discussion.</span>
        </div>
      ) : (
        <div className="cv-preview-sections">
          {progress.sections.map((section) => (
            <section key={section.id} className="cv-preview-section">
              <div className="cv-preview-section__title">
                <span>{section.label}</span>
                <button
                  type="button"
                  onClick={() => requestCorrection(section.label)}
                >
                  Corriger
                </button>
              </div>
              <div className="cv-preview-items">
                {section.items.map((item) => (
                  <div key={item.key} className="cv-preview-item">
                    <span>{item.label}</span>
                    <strong>{previewText(item.answer)}</strong>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      <div className="cv-preview-panel__actions">
        <Button variant="outline" size="sm" onClick={() => requestCorrection()}>
          Corriger dans le chat
        </Button>
        <Button
          size="sm"
          busy={pdfLoading}
          disabled={!profileReady}
          onClick={() => void showPdf()}
        >
          Voir le PDF
        </Button>
      </div>

      {!profileReady && progress.collected > 0 && (
        <p className="small muted">
          Le PDF apparaitra ici des que la premiere version du CV sera generee.
        </p>
      )}
      {pdfError && <p className="small text-danger">{pdfError}</p>}
      {pdfUrl && (
        <iframe
          className="cv-preview-pdf"
          src={pdfUrl}
          title="Apercu PDF du CV"
        />
      )}
    </aside>
  );
}
