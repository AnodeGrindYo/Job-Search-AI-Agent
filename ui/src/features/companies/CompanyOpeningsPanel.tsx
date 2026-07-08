import { companiesApi } from "../../api/endpoints/companies";
import { AsyncView } from "../../components/ui/AsyncView";
import { useQuery } from "../../hooks/useQuery";
import { pickList } from "../../lib/format";
import { OpeningCard } from "../openings/OpeningCard";

/** Openings linked to one company. */
export function CompanyOpeningsPanel({ companyId }: { companyId: number }) {
  const query = useQuery(() => companiesApi.openings(companyId), [companyId], {
    cacheKey: `companies.openings.${companyId}`,
  });
  const openings = pickList<Record<string, unknown>>(query.data, "openings");

  return (
    <AsyncView
      loading={query.loading}
      error={query.error}
      data={query.data}
      onRetry={query.refetch}
      isEmpty={() => openings.length === 0}
      emptyTitle="Aucune offre connue pour cette entreprise"
      emptyHint="Un recrawl de la page carrières peut en découvrir."
    >
      {() => (
        <div className="stack-sm">
          {openings.map((opening) => (
            <OpeningCard key={String(opening.id)} opening={opening} />
          ))}
        </div>
      )}
    </AsyncView>
  );
}
