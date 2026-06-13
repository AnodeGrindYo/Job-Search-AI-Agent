import type {
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from "react";

interface FieldWrapProps {
  label: string;
  hint?: string;
  /** Spans both columns inside a .form-grid. */
  full?: boolean;
  children: ReactNode;
}

export function FieldWrap({ label, hint, full, children }: FieldWrapProps) {
  return (
    <label className={full ? "field field--full" : "field"}>
      <span className="field__label">{label}</span>
      {children}
      {hint && <span className="field__hint">{hint}</span>}
    </label>
  );
}

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  full?: boolean;
}

export function TextField({ label, hint, full, ...rest }: TextFieldProps) {
  return (
    <FieldWrap label={label} hint={hint} full={full}>
      <input className="input" {...rest} />
    </FieldWrap>
  );
}

interface TextAreaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hint?: string;
  full?: boolean;
}

export function TextAreaField({ label, hint, full, ...rest }: TextAreaFieldProps) {
  return (
    <FieldWrap label={label} hint={hint} full={full}>
      <textarea className="textarea" {...rest} />
    </FieldWrap>
  );
}

interface SelectFieldProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  hint?: string;
  full?: boolean;
  children: ReactNode;
}

export function SelectField({ label, hint, full, children, ...rest }: SelectFieldProps) {
  return (
    <FieldWrap label={label} hint={hint} full={full}>
      <select className="select" {...rest}>
        {children}
      </select>
    </FieldWrap>
  );
}

interface CheckboxFieldProps {
  label: ReactNode;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

export function CheckboxField({ label, checked, onChange, disabled }: CheckboxFieldProps) {
  return (
    <label className="checkbox-row">
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{label}</span>
    </label>
  );
}

interface ToggleFieldProps {
  label: ReactNode;
  hint?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

export function ToggleField({ label, hint, checked, onChange, disabled }: ToggleFieldProps) {
  return (
    <div className="row" style={{ alignItems: "flex-start" }}>
      <span className="toggle">
        <input
          type="checkbox"
          checked={checked}
          disabled={disabled}
          onChange={(event) => onChange(event.target.checked)}
        />
        <span className="toggle__track" />
      </span>
      <span className="stack-sm" style={{ gap: 0 }}>
        <span className="small" style={{ fontWeight: 600 }}>
          {label}
        </span>
        {hint && <span className="field__hint">{hint}</span>}
      </span>
    </div>
  );
}
