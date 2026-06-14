import { Link, useParams } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { StatusBadge } from "../../components/ui/Badge";
import { useQuery } from "../../hooks/useQuery";
import { asString, unwrap } from "../../lib/format";
import { ApplicationTrackingCard } from "./ApplicationTrackingCard";
import { LetterEditorCard } from "./LetterEditorCard";
import { SendCard } from "./SendCard";
import { FollowupCard } from "./FollowupCard";
import { OutcomeCard } from "./OutcomeCard";

/** Application workspace: tracking, letter, sending, follow-ups, outcome. */
export function ApplicationDetailPage() {
  const { applicationId } = useParams();
  const id = Number(applicationId);
  const query = useQuery(() => applicationsApi.get(id), [id]);

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {(payload) => {
        const application = unwrap(payload);
        const target =
          asString(application.opening_title, "") ||
          `Candidature spontanée — ${asString(application.company_name, "?")}`;

        return (
          <>
            <PageHeader
              title={target}
              subtitle={`${asString(application.company_name, "")} · candidature n°${id}`}
              actions={<StatusBadge status={application.status} />}
            />
            <div className="stack">
              {application.company_id != null && (
                <p className="small">
                  <Link to={`/companies/${application.company_id}`}>
                    Voir la fiche entreprise →
                  </Link>
                  {application.job_opening_id != null && (
                    <>
                      {" · "}
                      <Link to={`/openings/${application.job_opening_id}`}>
                        Voir l'offre →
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
                <SendCard
                  application={application}
                  applicationId={id}
                  onSent={query.refetch}
                />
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
