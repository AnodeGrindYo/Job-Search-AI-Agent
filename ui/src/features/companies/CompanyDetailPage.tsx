import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { applicationsApi } from "../../api/endpoints/applications";
import { companiesApi } from "../../api/endpoints/companies";
import { PageHeader } from "../../components/layout/PageHeader";
import { AsyncView } from "../../components/ui/AsyncView";
import { Button } from "../../components/ui/Button";
import { Tabs } from "../../components/ui/Tabs";
import { useAction } from "../../hooks/useAction";
import { useQuery } from "../../hooks/useQuery";
import { asNumber, asString, unwrap } from "../../lib/format";
import { useToast } from "../../state/ToastContext";
import { CompanyEditForm } from "./CompanyEditForm";
import { CompanyIntelligencePanel } from "./CompanyIntelligencePanel";
import { CompanyOpeningsPanel } from "./CompanyOpeningsPanel";
import { CompanyApplicationsPanel } from "./CompanyApplicationsPanel";

const TABS = [
  { id: "overview", label: "Fiche & édition" },
  { id: "openings", label: "Offres" },
  { id: "applications", label: "Candidatures" },
  { id: "intelligence", label: "Analyse" },
];

/** Company sheet: CRM data, linked openings/applications, intelligence. */
export function CompanyDetailPage() {
  const { companyId } = useParams();
  const id = Number(companyId);
  const navigate = useNavigate();
  const { notify } = useToast();
  const [tab, setTab] = useState("overview");

  const validId = Number.isInteger(id) && id > 0;
  const query = useQuery(() => companiesApi.get(id), [id], {
    enabled: validId,
    cacheKey: `companies.detail.${id}`,
  });

  const applySpontaneous = useAction(
    () =>
      applicationsApi.create({
        company_id: id,
        status: "draft",
        channel: "spontaneous",
      }),
    {
      onSuccess: (result) => {
        const applicationId = asNumber(unwrap(result).id);
        notify("Candidature spontanée créée ", "success");
        navigate(applicationId ? `/applications/${applicationId}` : "/applications");
      },
    },
  );

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
    >
      {(payload) => {
        const company = unwrap(payload);
        return (
          <>
            <PageHeader
              title={asString(company.name, "Entreprise")}
              subtitle={[
                asString(company.sector, ""),
                asString(company.headquarters_city, ""),
                asString(company.domain, ""),
              ]
                .filter(Boolean)
                .join(" · ")}
              actions={
                <Button
                  busy={applySpontaneous.pending}
                  onClick={() => void applySpontaneous.run()}
                >
                  Candidature spontanée
                </Button>
              }
            />
            {applySpontaneous.error && (
              <p className="small text-danger" role="alert">
                {applySpontaneous.error.message}
              </p>
            )}
            <div className="stack">
              <Tabs items={TABS} active={tab} onChange={setTab} />
              {tab === "overview" && (
                <CompanyEditForm company={company} onSaved={query.refetch} />
              )}
              {tab === "openings" && <CompanyOpeningsPanel companyId={id} />}
              {tab === "applications" && <CompanyApplicationsPanel companyId={id} />}
              {tab === "intelligence" && <CompanyIntelligencePanel companyId={id} />}
            </div>
          </>
        );
      }}
    </AsyncView>
  );
}
