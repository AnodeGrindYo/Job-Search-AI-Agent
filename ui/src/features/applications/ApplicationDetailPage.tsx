import { Link, useParams } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { useQuery } from "../../hooks/useQuery";
import { asString, unwrap } from "../../lib/format";
import { ApplicationTrackingCard } from "./ApplicationTrackingCard";
import { FollowupCard } from "./FollowupCard";
import { LetterEditorCard } from "./LetterEditorCard";
import { OutcomeCard } from "./OutcomeCard";
import { SendCard } from "./SendCard";

function LoadingFallback({ onRetry }: { onRetry: () => void }) {
  return (
    <>
      <PageHeader
        title="Ouverture de la candidature"
        subtitle="FastJob recupere le dossier sans bloquer le reste de votre mission."
        actions={
          <>
            <Link to="/applications" className="btn btn--outline">
              Retour aux candidatures
            </Link>
            <Button variant="outline" onClick={onRetry}>
              Reessayer
            </Button>
          </>
        }
      />
      <Card title="Dossier en cours de chargement">
        <p className="muted">
          Si cette page tarde, revenez a la liste des candidatures ou reprenez
          depuis l'assistant. Aucun envoi reel ne part sans validation explicite.
        </p>
      </Card>
    </>
  );
}

/** Application workspace: tracking, letter, sending, follow-ups, outcome. */
export function ApplicationDetailPage() {
  const { applicationId } = useParams();
  const id = Number(applicationId);
  const validId = Number.isInteger(id) && id > 0;
  const query = useQuery(() => applicationsApi.get(id), [id], {
    enabled: validId,
    cacheKey: `applications.detail.${id}`,
  });

  if (!validId) {
    return (
      <>
        <PageHeader
          title="Candidature introuvable"
          subtitle="L'identifiant de candidature dans l'adresse n'est pas valide."
          actions={
            <Link to="/applications" className="btn btn--outline">
              Retour aux candidatures
            </Link>
          }
        />
        <Card title="Impossible d'ouvrir cette candidature">
          <p className="muted">
            Revenez a la liste des candidatures ou reprenez depuis l'assistant.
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
      emptyTitle="Candidature introuvable"
      emptyHint="Cette candidature n'est pas disponible pour ce compte."
      emptyAction={
        <Link to="/applications" className="btn btn--outline">
          Retour aux candidatures
        </Link>
      }
    >
      {(payload) => {
        const application = unwrap(payload);
        const target =
          asString(application.opening_title, "") ||
          `Candidature spontanee - ${asString(application.company_name, "?")}`;

        return (
          <>
            <PageHeader
              title={target}
              subtitle={`${asString(application.company_name, "")} - candidature ${id}`}
              actions={<StatusBadge status={application.status} />}
            />
            <div className="stack">
              {application.company_id != null && (
                <p className="small">
                  <Link to={`/companies/${application.company_id}`}>
                    Voir la fiche entreprise
                  </Link>
                  {application.job_opening_id != null && (
                    <>
                      {" - "}
                      <Link to={`/openings/${application.job_opening_id}`}>
                        Voir l'offre
                      </Link>
                    </>
                  )}
                </p>
              )}
              <div className="grid-2">
                <ApplicationTrackingCard
                  application={application}
                  applicationId={id}
                  onSaved={query.refetch}
                />
                <SendCard applicationId={id} onSent={query.refetch} />
              </div>
              <LetterEditorCard
                application={application}
                applicationId={id}
                onSaved={query.refetch}
              />
              <div className="grid-2">
                <FollowupCard
                  application={application}
                  applicationId={id}
                  onCreated={query.refetch}
                />
                <OutcomeCard applicationId={id} />
              </div>
            </div>
          </>
        );
      }}
    </AsyncView>
  );
}
