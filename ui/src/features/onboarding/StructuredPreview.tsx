import { asArray, asString } from "../../lib/format";

/** Human-readable rendering of the structured profile returned by a step. */
export function StructuredPreview({ structured }: { structured: Record<string, unknown> }) {
  const entries = Object.entries(structured).filter(
    ([, value]) =>
      value !== null &&
      value !== "" &&
      !(Array.isArray(value) && value.length === 0),
  );

  if (entries.length === 0) {
    return (
      <p className="muted small">
        Aucune information n'a pu être extraite. Reformulez vos réponses puis
        relancez l'analyse.
      </p>
    );
  }

  return (
    <dl className="kv">
      {entries.map(([key, value]) => (
        <div key={key} style={{ display: "contents" }}>
          <dt>{key.split("_").join(" ")}</dt>
          <dd>
            {Array.isArray(value)
              ? asArray(value)
                  .map((item) =>
                    typeof item === "object" && item !== null
                      ? Object.values(item as Record<string, unknown>)
                          .filter((part) => typeof part === "string" && part)
                          .join(" · ")
                      : String(item),
                  )
                  .join(" ; ")
              : asString(value)}
          </dd>
        </div>
      ))}
    </dl>
  );
}
