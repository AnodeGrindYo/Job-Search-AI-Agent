import { useEffect, useRef, useState } from "react";
import { Icon, type IconName } from "../../components/ui/Icon";
import { useRealtime } from "../../state/RealtimeContext";
import { formatActivity } from "./activityFormat";

interface ActivityEntry {
  id: number;
  icon: IconName;
  text: string;
  at: Date;
}

const MAX_ENTRIES = 80;

/** Live, human-readable feed of what the automation agent is doing. */
export function ActivityFeed({ max = MAX_ENTRIES }: { max?: number }) {
  const { subscribe, status } = useRealtime();
  const [entries, setEntries] = useState<ActivityEntry[]>([]);
  const seq = useRef(0);

  useEffect(
    () =>
      subscribe((event) => {
        const line = formatActivity(event);
        if (!line) {
          return;
        }
        setEntries((current) =>
          [{ id: ++seq.current, ...line, at: new Date() }, ...current].slice(0, max),
        );
      }),
    [subscribe, max],
  );

  if (entries.length === 0) {
    return (
      <div className="state-block">
        <Icon name="autopilot" size={26} />
        <span className="state-block__title">
          {status === "open" ? "En écoute…" : "Temps réel déconnecté"}
        </span>
        <span className="small">
          {status === "open"
            ? "Les actions de l'agent apparaîtront ici en direct dès qu'il travaille."
            : "Reconnexion automatique en cours."}
        </span>
      </div>
    );
  }

  return (
    <div className="activity">
      {entries.map((entry) => (
        <div key={entry.id} className="activity__item">
          <span className="activity__icon">
            <Icon name={entry.icon} size={16} />
          </span>
          <div className="activity__body">
            <div className="activity__text">{entry.text}</div>
          </div>
          <span className="activity__time">
            {entry.at.toLocaleTimeString("fr-FR", {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </span>
        </div>
      ))}
    </div>
  );
}
