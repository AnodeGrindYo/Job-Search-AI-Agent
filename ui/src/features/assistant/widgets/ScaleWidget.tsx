import { Link } from "react-router-dom";
import { dashboardApi } from "../../../api/endpoints/dashboard";
import { AsyncView } from "../../../components/ui/AsyncView";
import { useQuery } from "../../../hooks/useQuery";
import { asNumber, asRecord, formatNumber, unwrap } from "../../../lib/format";

/** Demonstrates the industrial scale of the automation through real figures. */
export function ScaleWidget() {
  const query = useQuery(() => dashboardApi.get(), []);

  return (
    <section className="card scale-widget">
      <div className="card__body">
        <AsyncView
          loading={query.loading}
          error={query.error}
          data={query.data}
          onRetry={query.refetch}
        >
          {(payload) => {
            const counts = asRecord(unwrap(payload).counts);
            const figures = [
              { label: "Offres analysées", key: "openings" },
              { label: "Compatibles retenues", key: "qualified" },
              { label: "Candidatures préparées", key: "applied" },
              { label: "Réponses reçues", key: "responses" },
            ];
            return (
              <div className="scale-widget__grid">
                {figures.map((figure) => (
                  <div key={figure.key} className="scale-widget__figure">
                    <span className="scale-widget__value">
                      {formatNumber(asNumber(counts[figure.key]) ?? 0)}
                    </span>
                    <span className="scale-widget__label">{figure.label}</span>
                  </div>
                ))}
              </div>
            );
          }}
        </AsyncView>
        <p className="scale-widget__note">
          Chaque candidature est rédigée et ciblée individuellement - à un volume
          qu'aucune recherche manuelle ne peut atteindre.{" "}
          <Link to="/autopilot">Ouvrir l'auto-pilote</Link>
        </p>
      </div>
    </section>
  );
}
