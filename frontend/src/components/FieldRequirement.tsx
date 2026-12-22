import type { ReactNode } from "react";

import { useI18n } from "../i18n";

export type FieldRequirementKind = "required" | "optional";

const REQUIREMENT_KEYS = {
  required: "form.required",
  optional: "form.optional",
} as const;

export function RequirementTag({ kind }: { kind: FieldRequirementKind }) {
  const { t } = useI18n();
  return (
    <span className={`field-requirement is-${kind}`}>
      {t(REQUIREMENT_KEYS[kind])}
    </span>
  );
}

export function FieldLabel({
  label,
  requirement,
  htmlFor,
  id,
}: {
  label: ReactNode;
  requirement?: FieldRequirementKind;
  htmlFor?: string;
  id?: string;
}) {
  const content = (
    <>
      <span>{label}</span>
      {requirement ? (
        <>
          {" "}
          <RequirementTag kind={requirement} />
        </>
      ) : null}
    </>
  );
  if (htmlFor) {
    return (
      <label className="field-label" htmlFor={htmlFor} id={id}>
        {content}
      </label>
    );
  }
  return (
    <span className="field-label" id={id}>
      {content}
    </span>
  );
}
