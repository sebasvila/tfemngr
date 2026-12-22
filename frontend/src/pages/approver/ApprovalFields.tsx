import type { ReactNode } from "react";

import type { TranslationKey } from "../../i18n/resources";
import type { SubmissionCheckType } from "../../features/reviews/api";
import { useI18n } from "../../i18n";
import { formatDecimal } from "../../i18n/format";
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

export function CheckAcknowledgement({
  checkType,
  checked,
  onChange,
  disabled = false,
  error,
  errorId,
  help,
}: {
  checkType: SubmissionCheckType;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  error?: string | null;
  errorId?: string;
  help: string;
}) {
  const { t } = useI18n();
  return (
    <label className={`approval-checkbox ${error ? "is-invalid" : ""}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        aria-invalid={error ? true : undefined}
        aria-describedby={error && errorId ? errorId : undefined}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>
        <strong>{t(`p35.common.ack.${checkType}`)}</strong>
        <small
          id={errorId}
          className={error ? "field-error" : "field-help"}
        >
          {error ?? help}
        </small>
      </span>
    </label>
  );
}

export function CheckDeclarationCard({
  checkType,
  children,
}: {
  checkType: SubmissionCheckType;
  children: ReactNode;
}) {
  const { t } = useI18n();
  return (
    <article className="review-check-card">
      <div className="approval-check-card-head">
        <h3>{t(`p35.approver.check.${checkType}`)}</h3>
      </div>
      <div className="form-stack">{children}</div>
    </article>
  );
}

export function ReadOnlyRubricRow({ row }: { row: RubricRow }) {
  const { t, locale } = useI18n();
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
      <strong>
        {row.score ? formatDecimal(row.score, locale, 2) : "—"}
      </strong>
    </div>
  );
}

export function RubricScoreRow({
  row,
  value,
  onChange,
  onBlur,
  disabled = false,
  error,
}: {
  row: RubricRow;
  value: string;
  onChange: (value: string) => void;
  onBlur?: (value: string) => void;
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
          type="text"
          inputMode="decimal"
          autoComplete="off"
          disabled={disabled}
          aria-label={`${row.title} ${t("p35.approver.score")}`}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onBlur={(event) => onBlur?.(event.target.value)}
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
