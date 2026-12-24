import {
  useId,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";

import {
  FieldLabel,
  type FieldRequirementKind,
} from "./FieldRequirement";

export type SelectOption = {
  value: string;
  label: ReactNode;
  disabled?: boolean;
  title?: string;
};

type NativeSelectProps = Omit<
  SelectHTMLAttributes<HTMLSelectElement>,
  | "id"
  | "required"
  | "aria-required"
  | "aria-invalid"
  | "aria-describedby"
  | "aria-label"
  | "children"
>;

export type SelectFieldProps = NativeSelectProps & {
  id?: string;
  label?: ReactNode;
  requirement?: FieldRequirementKind;
  help?: ReactNode;
  error?: string | null;
  errorId?: string;
  helpId?: string;
  options?: readonly SelectOption[];
  children?: ReactNode;
  wrapperClassName?: string;
  ariaLabel?: string;
  required?: boolean;
};

export function SelectField({
  id,
  label,
  requirement,
  help,
  error,
  errorId,
  helpId,
  options,
  children,
  wrapperClassName = "select-field",
  ariaLabel,
  required,
  disabled,
  ...selectProps
}: SelectFieldProps) {
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const isRequired = requirement === "required" || required === true;
  const resolvedHelpId = help ? (helpId ?? `${fieldId}-help`) : undefined;
  const resolvedErrorId = error ? (errorId ?? `${fieldId}-error`) : undefined;
  const describedBy =
    [resolvedHelpId, resolvedErrorId].filter(Boolean).join(" ") || undefined;
  const control = (
    <select
      {...selectProps}
      id={fieldId}
      required={isRequired}
      disabled={disabled}
      aria-required={isRequired ? true : undefined}
      aria-invalid={error ? true : undefined}
      aria-describedby={describedBy}
      aria-label={ariaLabel}
    >
      {options?.map((option) => (
        <option
          key={option.value}
          value={option.value}
          disabled={option.disabled}
          title={option.title}
        >
          {option.label}
        </option>
      ))}
      {children}
    </select>
  );
  return (
    <div className={wrapperClassName}>
      {label ? (
        <FieldLabel
          label={label}
          requirement={requirement}
          htmlFor={fieldId}
        />
      ) : null}
      {control}
      {help ? (
        <span className="field-help" id={resolvedHelpId}>
          {help}
        </span>
      ) : null}
      {error && resolvedErrorId ? (
        <span className="field-error" id={resolvedErrorId}>
          {error}
        </span>
      ) : null}
    </div>
  );
}
