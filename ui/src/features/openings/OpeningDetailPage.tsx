import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { openingsApi } from "../../api/endpoints/openings";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Badge, StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { KeyValueList } from "../../components/ui/KeyValueList";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import {
  asArray,
  asNumber,
  asString,
  formatDate,
  unwrap,
} from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { GenerateCvModal } from "./GenerateCvModal";
import { REMOTE_LABELS } from "./OpeningCard";

function parseReasons(raw: unknown): string[] {
  if (Array.isArray(raw)) {
    return raw.map(String);
  }
  if (typeof raw === "string" && raw.startsWith("[")) {
    try {
      return asArray<string>(JSON.parse(raw)).map(String);
    } catch {
      return raw ? [raw] : [];
    }
  }
  return typeof raw === "string" && raw ? [raw] : [];
}

function LoadingFallback({ onRetry }: { onRetry: () => void }) {
  return (
    <>
      <PageHeader
        title="Ouverture de l'offre"
        subtitle="FastJob recupere le detail de l'offre sans bloquer le reste du dossier."
        actions={
          <>
            <Link to="/openings" className="btn btn--outline">
              Retour aux offres
            </Link>
            <Button variant="outline" onClick={onRetry}>
              Reessayer
            </Button>
          </>
        }
      />
      <Card title="Detail en cours de chargement">
        <p className="muted">
          Si cette page tarde, vous pouvez revenir aux offres ou continuer dans
          l'assistant pendant que FastJob garde votre mission.
        </p>
      </Card>
    </>
  );
}

/** Full opening sheet: description, scoring evidence, apply / CV actions. */
export function OpeningDetailPage() {
  const { openingId } = useParams();
  const navigate = useNavigate();
  const { notify } = useToast();
  const id = Number(openingId);
  const validId = Number.isInteger(id) && id > 0;
  const [cvModalOpen, setCvModalOpen] = useState(false);

  const query = useQuery(() => openingsApi.get(id), [id], {
    enabled: validId,
    cacheKey: `openings.detail.${id}`,
  });

  const apply = useAction(
    () => applicationsApi.create({ opening_id: id, status: "draft" }),
    {
      onSuccess: (result) => {
        const record = unwrap(result);
        notify("Candidature creee. Preparez votre dossier.", "success");
        const applicationId = asNumber(record.id);
        navigate(applicationId ? `/applications/${applicationId}` : "/applications");
      },
    },
  );

  if (!validId) {
    return (
      <>
        <PageHeader
          title="Offre introuvable"
          subtitle="L'identifiant d'offre dans l'adresse n'est pas valide."
          actions={
            <Link to="/openings" className="btn btn--outline">
              Retour aux offres
            </Link>
          }
        />
        <Card title="Impossible d'ouvrir cette offre">
          <p className="muted">
            Revenez a la liste des offres ou reprenez la mission dans l'assistant.
          </p>
        </Card>
      </>
    );
  }

  if (query.loading) {
    return <LoadingFallback onRetry={query.refetch} />;
  }

  return (
    <AsyncView
      loading={false}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
      emptyTitle="Offre introuvable"
      emptyHint="Cette offre n'est pas disponible pour ce compte."
      emptyAction={
        <Link to="/openings" className="btn btn--outline">
          Retour aux offres
        </Link>
      }
    >
      {(payload) => {
        const opening = unwrap(payload);
        const title = asString(opening.normalized_title ?? opening.raw_title, "Offre");
        const url = asString(opening.canonical_url ?? opening.posting_url ?? opening.opening_url, "");
        const relevance = asNumber(opening.relevance_score);
        const reasons = parseReasons(opening.relevance_reasons);
        const rejections = parseReasons(opening.rejection_reasons);

        return (
          <>
            <PageHeader
              title={title}
              subtitle={`${asString(opening.company_name, "Entreprise inconnue")} - ${asString(
                opening.normalized_location ?? opening.raw_location,
                "Lieu non precise",
              )}`}
              actions={
                <>
                  <Button variant="outline" onClick={() => setCvModalOpen(true)}>
                    Generer un CV adapte
                  </Button>
                  <Button busy={apply.pending} onClick={() => void apply.run()}>
                    Preparer une candidature
                  </Button>
                </>
              }
            />
            {apply.error && (
              <p className="small text-danger" role="alert">
                {apply.error.message}
              </p>
            )}
            <div className="stack">
              <div className="grid-2">
                <Card title="L'offre" actions={<StatusBadge status={opening.status} />}>
                  <KeyValueList
                    items={[
                      {
                        label: "Entreprise",
                        value: opening.company_id ? (
                          <Link to={`/companies/${opening.company_id}`}>
                            {asString(opening.company_name)}
                          </Link>
                        ) : (
                          asString(opening.company_name)
                        ),
                      },
                      {
                        label: "Teletravail",
                        value:
                          REMOTE_LABELS[asString(opening.remote_type, "")] ??
                          asString(opening.remote_type),
                      },
                      { label: "Contrat", value: asString(opening.contract_type) },
                      { label: "Salaire", value: asString(opening.salary_raw) },
                      { label: "Seniorite", value: asString(opening.seniority_hint) },
                      { label: "Source", value: asString(opening.source_name) },
                      { label: "Publiee", value: asString(opening.published_at) },
                      { label: "Decouverte le", value: formatDate(opening.created_at) },
                      {
                        label: "Candidatures",
                        value: asString(opening.applications_count, "0"),
                      },
                      {
                        label: "Annonce",
                        value: url ? (
                          <a href={url} target="_blank" rel="noreferrer">
                            Voir l'annonce d'origine
                          </a>
                        ) : (
                          "-"
                        ),
                      },
                    ]}
                  />
                </Card>

                <Card
                  title="Compatibilite avec votre profil"
                  actions={
                    relevance !== null ? (
                      <Badge tone={relevance >= 0.7 ? "ok" : relevance >= 0.4 ? "warn" : "danger"}>
                        {Math.round(relevance * 100)} %
                      </Badge>
                    ) : undefined
                  }
                >
                  <div className="stack-sm">
                    {reasons.length > 0 && (
                      <>
                        <strong className="small">Points forts detectes</strong>
                        <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
                          {reasons.map((reason) => (
                            <li key={reason}>{reason}</li>
                          ))}
                        </ul>
                      </>
                    )}
                    {rejections.length > 0 && (
                      <>
                        <strong className="small text-danger">Points de blocage</strong>
                        <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
                          {rejections.map((reason) => (
                            <li key={reason}>{reason}</li>
                          ))}
                        </ul>
                      </>
                    )}
                    {reasons.length === 0 && rejections.length === 0 && (
                      <p className="muted small">
                        Pas encore d'analyse de compatibilite. Lancez le tri des
                        offres pour evaluer celle-ci.
                      </p>
                    )}
                  </div>
                </Card>
              </div>

              <Card title="Description">
                {asString(opening.description_text, "") ? (
                  <p className="prewrap small">{asString(opening.description_text)}</p>
                ) : (
                  <p className="muted small">
                    Description non collectee. Consultez l'annonce d'origine via
                    le lien ci-dessus.
                  </p>
                )}
              </Card>
            </div>

            {cvModalOpen && (
              <GenerateCvModal openingId={id} onClose={() => setCvModalOpen(false)} />
            )}
          </>
        );
      }}
    </AsyncView>
  );
}
