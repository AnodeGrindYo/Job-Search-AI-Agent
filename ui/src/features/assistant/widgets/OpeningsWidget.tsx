import { qualificationApi } from "../../../api/endpoints/qualification";
import { AsyncView } from "../../../components/ui/AsyncView";
import { useQuery } from "../../../hooks/useQuery";
import { pickList } from "../../../lib/format";
import { OpeningCard } from "../../openings/OpeningCard";
import { WidgetShell } from "./WidgetShell";

/** Top compatible openings, surfaced in the conversation. */
export function OpeningsWidget() {
  const query = useQuery(() => qualificationApi.matched({ limit: 5 }), []);
  const openings = pickList<Record<string, unknown>>(query.data, "openings");

  return (
    <WidgetShell title="Offres compatibles" icon="openings" to="/openings">
      <AsyncView
        loading={query.loading}
        error={query.error}
        data={query.data}
        onRetry={query.refetch}
        isEmpty={() => openings.length === 0}
        emptyTitle="Aucune offre compatible pour l'instant"
        emptyHint="Confiez une mission à FastJob : l'agent cherchera, triera et préparera la suite."
      >
        {() => (
          <div className="stack-sm">
            {openings.map((opening) => (
              <OpeningCard key={String(opening.id)} opening={opening} />
            ))}
          </div>
        )}
      </AsyncView>
    </WidgetShell>
  );
}
