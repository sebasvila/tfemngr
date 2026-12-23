import { useId, type ReactNode } from "react";

import { useI18n } from "../i18n";
import {
  FieldLabel,
  type FieldRequirementKind,
} from "./FieldRequirement";

export function TextAreaField({
  id,
  label,
  requirement,
  value,
  onChange,
  onBlur,
  maxLength,
  minLength,
  rows = 4,
  help,
  error,
  errorId,
  helpId,
  disabled = false,
  placeholder,
  ariaLabel,
  showCounter = true,
  name,
  className = "textarea-field",
}: {
  id?: string;
  label: ReactNode;
  requirement: FieldRequirementKind;
  value: string;
  onChange: (value: string) => void;
  onBlur?: (value: string) => void;
  maxLength: number;
  minLength?: number;
  rows?: number;
  help?: ReactNode;
  error?: string | null;
  errorId?: string;
  helpId?: string;
  disabled?: boolean;
  placeholder?: string;
  ariaLabel?: string;
  showCounter?: boolean;
  name?: string;
  className?: string;
}) {
  const { t } = useI18n();
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const resolvedErrorId = error && errorId ? errorId : undefined;
  const resolvedHelpId = help ? (helpId ?? `${fieldId}-help`) : undefined;
  const counterId = showCounter ? `${fieldId}-count` : undefined;
  const describedBy = [resolvedHelpId, resolvedErrorId, counterId]
    .filter(Boolean)
    .join(" ") || undefined;

  return (
    <div className={className}>
      <FieldLabel label={label} requirement={requirement} htmlFor={fieldId} />
      <textarea
        id={fieldId}
        name={name}
        rows={rows}
        maxLength={maxLength}
        minLength={minLength}
        disabled={disabled}
        required={requirement === "required"}
        aria-required={requirement === "required" ? true : undefined}
        aria-label={
          ariaLabel
            ? `${ariaLabel} · ${t(`form.${requirement}`)}`
            : undefined
        }
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        placeholder={placeholder}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onBlur={(event) => onBlur?.(event.target.value)}
      />
      <span className="field-meta">
        {help ? (
          <span className="field-help" id={resolvedHelpId}>
            {help}
          </span>
        ) : (
          <span />
        )}
        {showCounter ? (
          <span className="field-counter" id={counterId} aria-live="polite">
            {t("form.characterCount", {
              used: value.length,
              max: maxLength,
            })}
          </span>
        ) : null}
      </span>
      {error && resolvedErrorId ? (
        <span className="field-error" id={resolvedErrorId}>
          {error}
        </span>
      ) : null}
    </div>
  );
}
