import type { ReactNode } from "react";

import type { SubmissionCheckType } from "../../features/reviews/api";
import { FieldLabel } from "../../components/FieldRequirement";
import { ReadOnlyNote as SharedReadOnlyNote, ReadOnlyText } from "../../components/ReadOnlyText";
import { TextAreaField } from "../../components/TextAreaField";
import { useI18n } from "../../i18n";
import { formatDecimal } from "../../i18n/format";
import {
  CHECK_NOTES_MAX_CHARS,
  type RubricRow,
} from "./approvalRules";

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
}: {
  id?: string;
  label: string;
  requirement: "required" | "optional";
  value: string;
  onChange: (value: string) => void;
  maxLength: number;
  help?: string;
  ariaLabel?: string;
  placeholder?: string;
  rows?: number;
  disabled?: boolean;
  error?: string | null;
  errorId?: string;
}) {
  return (
    <TextAreaField
      id={id}
      className="approval-field textarea-field"
      label={label}
      requirement={requirement}
      value={value}
      onChange={onChange}
      maxLength={maxLength}
      help={help}
      ariaLabel={ariaLabel}
      placeholder={placeholder}
      rows={rows}
      disabled={disabled}
      error={error}
      errorId={errorId}
    />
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
    <SharedReadOnlyNote
      content={content}
      label={label === null ? undefined : (label ?? t("p35.approver.savedNotice"))}
      fallback={t("p35.approver.noNotice")}
    />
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
        aria-required="true"
        aria-invalid={error ? true : undefined}
        aria-describedby={errorId}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>
        <FieldLabel
          label={<strong>{t(`p35.common.ack.${checkType}`)}</strong>}
          requirement="required"
        />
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
        <ReadOnlyText className="cell-subtitle readonly-text">{row.description}</ReadOnlyText>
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
        <ReadOnlyText className="cell-subtitle readonly-text">{row.description}</ReadOnlyText>
      </div>
      <div className="approval-score-input">
        <FieldLabel
          label={t("p35.approver.score")}
          requirement="required"
          htmlFor={inputId}
        />
        <input
          id={inputId}
          type="text"
          inputMode="decimal"
          autoComplete="off"
          disabled={disabled}
          aria-required="true"
          aria-label={`${row.title} ${t("p35.approver.score")} · ${t("form.required")}`}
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
