import { useState, type KeyboardEvent } from "react";
import { FieldWrap } from "./Field";

interface TagInputProps {
  label: string;
  hint?: string;
  full?: boolean;
  values: string[];
  onChange: (values: string[]) => void;
  placeholder?: string;
}

/** Free-text list editor: type a value, press Entrée to add it as a chip. */
export function TagInput({
  label,
  hint,
  full,
  values,
  onChange,
  placeholder = "Saisir puis Entrée",
}: TagInputProps) {
  const [draft, setDraft] = useState("");

  const commitDraft = () => {
    const value = draft.trim();
    if (value && !values.includes(value)) {
      onChange([...values, value]);
    }
    setDraft("");
  };

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      commitDraft();
    } else if (event.key === "Backspace" && !draft && values.length > 0) {
      onChange(values.slice(0, -1));
    }
  };

  return (
    <FieldWrap label={label} hint={hint} full={full}>
      <div className="stack-sm">
        {values.length > 0 && (
          <div className="tags">
            {values.map((value) => (
              <span key={value} className="tag">
                {value}
                <button
                  type="button"
                  aria-label={`Retirer ${value}`}
                  onClick={() => onChange(values.filter((item) => item !== value))}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}
        <input
          className="input"
          value={draft}
          placeholder={placeholder}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={onKeyDown}
          onBlur={commitDraft}
        />
      </div>
    </FieldWrap>
  );
}
