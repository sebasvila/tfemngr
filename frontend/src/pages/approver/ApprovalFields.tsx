import type { ReactNode } from "react";

import type { TranslationKey } from "../../i18n/resources";
import type {
  CheckOutcome,
  SubmissionCheckType,
} from "../../features/reviews/api";
import { useI18n } from "../../i18n";
import {
  CHECK_NOTES_MAX_CHARS,
  type RubricRow,
} from "./approvalRules";

type Requirement = "required" | "optional";

const REQUIREMENT_KEYS: Record<Requirement, TranslationKey> = {
  required: "p35.common.required",
  optional: "p35.common.optional",
};

export function RequirementTag({ kind }: { kind: Requirement }) {
  const { t } = useI18n();
  return (
    <span className={kind === "required" ? "req-tag" : "opt-tag"}>
      {t(REQUIREMENT_KEYS[kind])}
    </span>
  );
}

export function FieldLabel({
  label,
  requirement,
}: {
  label: string;
  requirement?: Requirement;
}) {
  return (
    <span className="approval-field-label">
      {label}
      {requirement ? <RequirementTag kind={requirement} /> : null}
    </span>
  );
}

type TextAreaFieldProps = {
  id?: string;
  label: string;
  requirement: Requirement;
  value: string;
  onChange: (value: string) => void;
  maxLength: number;
  help: string;
  ariaLabel?: string;
  placeholder?: string;
  rows?: number;
  disabled?: boolean;
  error?: string | null;
  errorId?: string;
};

export function ApprovalTextAreaField({
  id,
  label,
  requirement,
  value,
  onChange,
  maxLength,
  help,
  ariaLabel,
  placeholder,
  rows = 2,
  disabled = false,
  error,
  errorId,
}: TextAreaFieldProps) {
  return (
    <label className="approval-field" htmlFor={id}>
      <FieldLabel label={label} requirement={requirement} />
      <textarea
        id={id}
        rows={rows}
        maxLength={maxLength}
        disabled={disabled}
        aria-label={ariaLabel}
        aria-invalid={error ? true : undefined}
        aria-describedby={error && errorId ? errorId : undefined}
        placeholder={placeholder}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
      {error && errorId ? (
        <span className="field-error" id={errorId}>
          {error}
        </span>
      ) : null}
      <span className="field-help">{help}</span>
    </label>
  );
}

export function CheckNotesField({
  checkType,
  value,
  onChange,
  disabled = false,
  id,
}: {
  checkType: SubmissionCheckType;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  id?: string;
}) {
  const { t } = useI18n();
  return (
    <ApprovalTextAreaField
      id={id}
      label={t("p35.approver.notes")}
      requirement="optional"
      ariaLabel={`${t("p35.approver.notes")} · ${t(`p35.approver.check.${checkType}`)}`}
      value={value}
      onChange={onChange}
      maxLength={CHECK_NOTES_MAX_CHARS}
      help={t("p35.approver.notesHelp")}
      rows={2}
      disabled={disabled}
    />
  );
}

export function ReadOnlyNote({
  content,
  label,
}: {
  content: string | null | undefined;
  label?: string | null;
}) {
  const { t } = useI18n();
  return (
    <div className="approval-readonly">
      {label !== null ? (
        <p className="readonly-label">
          {label ?? t("p35.approver.savedNotice")}
        </p>
      ) : null}
      <p className="readonly-note">
        {content?.length ? content : t("p35.approver.noNotice")}
      </p>
    </div>
  );
}

export function CheckDeclarationCard({
  checkType,
  outcome,
  children,
}: {
  checkType: SubmissionCheckType;
  outcome: CheckOutcome;
  children: ReactNode;
}) {
  const { t } = useI18n();
  return (
    <article className="review-check-card">
      <div className="approval-check-card-head">
        <h3>{t(`p35.approver.check.${checkType}`)}</h3>
        <span className="status-badge status-badge-ok">
          {t(`p35.approver.outcome.${outcome}`)}
        </span>
      </div>
      {children}
    </article>
  );
}

export function RubricScoreRow({
  row,
  value,
  onChange,
  disabled = false,
  error,
}: {
  row: RubricRow;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  error?: string | null;
}) {
  const { t } = useI18n();
  const inputId = `rubric-score-${row.dimension_id}`;
  const errorId = `${inputId}-error`;
  return (
    <div className="rubric-row">
      <div className="rubric-copy">
        <div className="approval-rubric-title">
          <strong>
            {t("p35.approver.dimensionLabel", {
              position: row.position,
              title: row.title,
            })}
          </strong>
          <small>{t("p35.approver.weight", { weight: row.weight_percent })}</small>
        </div>
        <span className="cell-subtitle">{row.description}</span>
      </div>
      <div className="approval-score-input">
        <label className="approval-field-label" htmlFor={inputId}>
          {t("p35.approver.score")}
          <RequirementTag kind="required" />
        </label>
        <input
          id={inputId}
          type="number"
          min={0}
          max={10}
          step="0.01"
          disabled={disabled}
          aria-label={`${row.title} ${t("p35.approver.score")}`}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
        {error ? (
          <span className="field-error" id={errorId}>
            {error}
          </span>
        ) : null}
      </div>
    </div>
  );
}
