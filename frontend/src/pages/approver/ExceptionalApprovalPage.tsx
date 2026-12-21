import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ConfirmDialog } from "../../components/ConfirmDialog";
import { FileDownloadButton } from "../../components/FileDownloadButton";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import {
  approveSubmissionExceptionally,
  getEvaluationScheme,
  getExceptionalReviewContext,
  listEvaluationSchemes,
  type ApprovalResultRead,
  type DegreeLevel,
  type ExceptionalApprovalReasonCategory,
} from "../../features/reviews/api";
import { downloadSubmissionFile, getAttempt } from "../../features/submissions/api";
import { useThesis } from "../../features/tfe/queries";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { statusKey } from "../../i18n/labels";
import {
  ApprovalTextAreaField,
  CheckDeclarationCard,
  CheckNotesField,
  FieldLabel,
  ReadOnlyNote,
  RubricScoreRow,
} from "./ApprovalFields";
import {
  EXCEPTIONAL_REASON_MAX_CHARS,
  PRIVATE_NOTICE_MAX_CHARS,
  collectScores,
  expectedOutcome,
  rowsFromEvaluation,
  scoreErrorKey,
  scoreInputError,
  type ScoreFailure,
} from "./approvalRules";

const REASON_CATEGORIES: readonly ExceptionalApprovalReasonCategory[] = [
  "APPROVER_UNAVAILABLE",
  "CONFLICT_OF_INTEREST",
  "ADMINISTRATIVE_CONTINGENCY",
  "OTHER",
];

type ExceptionalValidation = {
  reasonError?: string;
  checkErrors: Record<string, string>;
  scoreErrors: Record<string, string>;
  details: string[];
  scoresPayload: { dimension_id: string; score: string }[] | null;
};

export function ExceptionalApprovalPage() {
  const { versionId = "" } = useParams();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [error, setError] = useState<Error | null>(null);
  const [errorDetails, setErrorDetails] = useState<string[]>([]);
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [checkErrors, setCheckErrors] = useState<Record<string, string>>({});
  const [scoreErrors, setScoreErrors] = useState<Record<string, string>>({});
  const [acknowledgedChecks, setAcknowledgedChecks] = useState<Record<string, boolean>>({});
  const [notice, setNotice] = useState<string | null>(null);
  const [result, setResult] = useState<ApprovalResultRead | null>(null);
  const [checkNotes, setCheckNotes] = useState<Record<string, string>>({});
  const [scores, setScores] = useState<Record<string, string>>({});
  const [privateNotice, setPrivateNotice] = useState("");
  const [reasonCategory, setReasonCategory] =
    useState<ExceptionalApprovalReasonCategory>("APPROVER_UNAVAILABLE");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);

  const reviewQuery = useQuery({
    queryKey: ["reviews", "exceptional", versionId],
    queryFn: () => getExceptionalReviewContext(versionId),
    enabled: Boolean(versionId),
    refetchOnMount: "always",
  });
  const review = reviewQuery.data;
  const attemptQuery = useQuery({
    queryKey: ["attempts", review?.attempt_id],
    queryFn: () => getAttempt(review!.attempt_id),
    enabled: Boolean(review),
  });
  const thesisQuery = useThesis(attemptQuery.data?.thesis_id ?? "", {
    enabled: Boolean(attemptQuery.data?.thesis_id),
  });
  const primaryDegree = thesisQuery.data?.degrees.find(
    (degree) => degree.kind === "PRIMARY",
  );
  const level = (primaryDegree?.level ?? thesisQuery.data?.degrees[0]?.level) as
    | DegreeLevel
    | undefined;
  const activeSchemesQuery = useQuery({
    queryKey: ["evaluation-schemes", "active", level],
    queryFn: () =>
      listEvaluationSchemes({ level, status: "ACTIVE", limit: 1 }),
    enabled: Boolean(level) && Boolean(review && !review.evaluation_reusable && !review.evaluation),
  });
  const activeSchemeId = activeSchemesQuery.data?.items[0]?.id;
  const schemeDetailQuery = useQuery({
    queryKey: ["evaluation-schemes", "detail", activeSchemeId],
    queryFn: () => getEvaluationScheme(activeSchemeId!),
    enabled: Boolean(activeSchemeId),
  });

  const dimensions = useMemo(
    () => rowsFromEvaluation(review?.evaluation, schemeDetailQuery.data),
    [review?.evaluation, schemeDetailQuery.data],
  );

  useEffect(() => {
    const next: Record<string, string> = {};
    for (const row of dimensions) {
      next[row.dimension_id] = row.score ?? "";
    }
    setScores(next);
    setScoreErrors({});
  }, [versionId, review?.evaluation?.version, schemeDetailQuery.data?.id, dimensions]);

  useEffect(() => {
    setPrivateNotice(review?.private_notice?.content ?? "");
  }, [versionId, review?.private_notice?.version, review?.private_notice?.content]);

  useEffect(() => {
    setAcknowledgedChecks({});
    setCheckErrors({});
  }, [versionId, review?.attempt_version]);

  async function reload() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["reviews", "review"] }),
      queryClient.invalidateQueries({ queryKey: ["attempts"] }),
      queryClient.invalidateQueries({ queryKey: ["tfe"] }),
      queryClient.invalidateQueries({ queryKey: ["approver", "submissions"] }),
    ]);
  }

  function validateExceptionalForm(): ExceptionalValidation {
    const details: string[] = [];
    const nextCheckErrors: Record<string, string> = {};
    const nextScoreErrors: Record<string, string> = {};
    let nextReasonError: string | undefined;

    if (!reason.trim()) {
      nextReasonError = t("p35.exceptional.reasonRequired");
      details.push(t("p35.exceptional.reasonSummary"));
    }

    for (const checkType of review?.missing_check_types ?? []) {
      if (!acknowledgedChecks[checkType]) {
        nextCheckErrors[checkType] = t("p35.exceptional.ackRequired");
        details.push(
          t("p35.exceptional.ackSummary", {
            check: t(`p35.approver.check.${checkType}`),
          }),
        );
      }
    }

    let scoresPayload: { dimension_id: string; score: string }[] | null = null;
    if (review && !review.evaluation_reusable) {
      const collected = collectScores(dimensions, scores, { requireAll: true });
      for (const [dimensionId, failure] of Object.entries(collected.errors) as [
        string,
        ScoreFailure,
      ][]) {
        const message = t(scoreErrorKey(failure));
        nextScoreErrors[dimensionId] = message;
        const row = dimensions.find((item) => item.dimension_id === dimensionId);
        const dimensionLabel = row
          ? t("p35.approver.dimensionLabel", {
              position: row.position,
              title: row.title,
            })
          : dimensionId;
        details.push(
          t("p35.approver.scoreErrorSummary", {
            dimension: dimensionLabel,
            message,
          }),
        );
      }
      scoresPayload = collected.scores;
    }

    return {
      reasonError: nextReasonError,
      checkErrors: nextCheckErrors,
      scoreErrors: nextScoreErrors,
      details,
      scoresPayload,
    };
  }

  function validateScoreField(dimensionId: string, value: string) {
    const failure = scoreInputError(value);
    setScoreErrors((current) => {
      const next = { ...current };
      if (failure) {
        next[dimensionId] = t(scoreErrorKey(failure));
      } else {
        delete next[dimensionId];
      }
      return next;
    });
  }

  function requestApproval() {
    if (!review) return;
    setError(null);
    setErrorDetails([]);
    if (!review.evaluation_reusable && dimensions.length === 0) {
      setReasonError(null);
      setCheckErrors({});
      setScoreErrors({});
      setError(new LocalizedError(t("p35.approver.noScheme")));
      return;
    }
    const validation = validateExceptionalForm();
    setReasonError(validation.reasonError ?? null);
    setCheckErrors(validation.checkErrors);
    setScoreErrors(validation.scoreErrors);
    if (validation.details.length > 0) {
      setConfirming(false);
      setError(new LocalizedError(t("p35.exceptional.submitFailed")));
      setErrorDetails(validation.details);
      return;
    }
    setConfirming(true);
  }

  async function submit() {
    if (!review) return;
    setError(null);
    setErrorDetails([]);
    if (!review.evaluation_reusable && dimensions.length === 0) {
      setConfirming(false);
      setError(new LocalizedError(t("p35.approver.noScheme")));
      return;
    }
    const validation = validateExceptionalForm();
    setReasonError(validation.reasonError ?? null);
    setCheckErrors(validation.checkErrors);
    setScoreErrors(validation.scoreErrors);
    if (validation.details.length > 0) {
      setConfirming(false);
      setError(new LocalizedError(t("p35.exceptional.submitFailed")));
      setErrorDetails(validation.details);
      return;
    }
    setBusy(true);
    try {
      const response = await approveSubmissionExceptionally(versionId, {
        reason_category: reasonCategory,
        reason: reason.trim(),
        expected_attempt_version: review.attempt_version,
        checks: (review.missing_check_types ?? []).map((checkType) => ({
          check_type: checkType,
          outcome: expectedOutcome(checkType),
          notes: checkNotes[checkType]?.trim() || null,
        })),
        evaluation: review.evaluation_reusable
          ? null
          : { scores: validation.scoresPayload ?? [] },
        private_notice:
          review.private_notice_reusable
            ? null
            : privateNotice.trim() || null,
      });
      setConfirming(false);
      setResult(response);
      setNotice(t("p35.exceptional.approved"));
      await reload();
    } catch (caught) {
      setConfirming(false);
      setErrorDetails([]);
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.exceptional.submitFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    return (
      <div className="page-stack exceptional-approval-page">
        <div className="link-row">
          <Link
            className="button button-small button-secondary"
            to={
              attemptQuery.data?.thesis_id
                ? `/theses/${attemptQuery.data.thesis_id}?from=overview`
                : "/overview"
            }
          >
            {t("p35.exceptional.backToThesis")}
          </Link>
        </div>
        <section className="panel" aria-labelledby="exceptional-result-title">
          <p className="panel-kicker">{t("p35.exceptional.resultTitle")}</p>
          <h2 id="exceptional-result-title">{t("p35.exceptional.resultTitle")}</h2>
          <p className="panel-note-copy">{t("p35.exceptional.resultDescription")}</p>
          {notice ? <p className="form-success" role="status">{notice}</p> : null}
          {result.exceptional_approval ? (
            <dl className="facts-tight">
              <div>
                <dt>{t("p35.exceptional.exceptionId")}</dt>
                <dd>{result.exceptional_approval.id}</dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.categoryLabel")}</dt>
                <dd>
                  {t(
                    `p35.exceptional.reasonCategory.${result.exceptional_approval.reason_category}`,
                  )}
                </dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.reasonLabel")}</dt>
                <dd>{result.exceptional_approval.reason}</dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.previousStatus")}</dt>
                <dd>
                  {t(statusKey(result.exceptional_approval.previous_attempt_status))}
                </dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.previousEligibility")}</dt>
                <dd>
                  {result.exceptional_approval.previous_additional_call_eligible_at
                    ? formatSchoolDateTime(
                        result.exceptional_approval.previous_additional_call_eligible_at,
                        locale,
                      )
                    : "—"}
                </dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.deadlineOverride")}</dt>
                <dd>
                  {result.exceptional_approval.deadline_override
                    ? t("p35.common.yes")
                    : t("p35.common.no")}
                </dd>
              </div>
              <div>
                <dt>{t("p35.exceptional.approvedAt")}</dt>
                <dd>{formatSchoolDateTime(result.approved_at, locale)}</dd>
              </div>
            </dl>
          ) : null}
        </section>
      </div>
    );
  }

  if (reviewQuery.isPending) {
    return (
      <div className="page-stack">
        <p className="loading-line">{t("common.loading")}</p>
      </div>
    );
  }
  if (reviewQuery.isError) {
    return (
      <div className="page-stack">
        <ProblemAlert
          error={reviewQuery.error as Error}
          message={t("p35.exceptional.loadFailed")}
        />
        <Link className="button button-secondary" to="/overview">
          {t("p35.exceptional.backToThesis")}
        </Link>
      </div>
    );
  }
  if (!review) {
    return (
      <div className="page-stack">
        <p className="empty-state">{t("notFound.title")}</p>
      </div>
    );
  }

  const backHref = attemptQuery.data?.thesis_id
    ? `/theses/${attemptQuery.data.thesis_id}?from=overview`
    : "/overview";

  return (
    <div className="page-stack exceptional-approval-page">
      <div className="link-row">
        <Link className="button button-small button-secondary" to={backHref}>
          {t("p35.exceptional.backToThesis")}
        </Link>
      </div>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.exceptional.kicker")}</p>
            <h2>{t("p35.exceptional.title")}</h2>
            <p className="panel-note-copy">{t("p35.exceptional.description")}</p>
          </div>
        </div>
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {error ? (
          <ProblemAlert
            error={error}
            details={errorDetails}
            message={
              error instanceof LocalizedError
                ? undefined
                : t("p35.exceptional.submitFailed")
            }
          />
        ) : null}
        {review.deadline_override ? (
          <p className="form-warning" role="status">
            <strong>{t("p35.exceptional.deadlineOverride")}:</strong>{" "}
            {t("p35.exceptional.deadlineOverrideNote")}
          </p>
        ) : null}
        <dl className="facts-tight">
          <div>
            <dt>{t("p35.approver.deadline")}</dt>
            <dd>
              {formatSchoolDateTime(review.submission_deadline, locale)}
              {" · "}
              {t(statusKey(review.attempt_status))}
            </dd>
          </div>
          <div>
            <dt>{t("p35.approver.versionDetails")}</dt>
            <dd>v{review.version.version_number}</dd>
          </div>
          <div>
            <dt>{t("p35.exceptional.originalApprover")}</dt>
            <dd>
              {review.original_approver_display_name ??
                t("p35.exceptional.originalApproverMissing")}
            </dd>
          </div>
        </dl>
        <div className="approval-files-block">
          <h3>{t("p35.approver.files")}</h3>
          <ul className="submission-file-list">
            {(review.version.files ?? []).map((file) => {
              const filename = file.display_filename || file.original_filename;
              return (
                <li key={file.id}>
                  <span className="submission-file-meta">
                    <strong>{t(`p35.common.kind.${file.file_kind}`)}</strong>{" "}
                    {filename}
                  </span>
                  <FileDownloadButton
                    ariaLabel={t("p35.submission.downloadFile", {
                      filename,
                    })}
                    onDownload={() =>
                      downloadSubmissionFile(
                        review.version.id,
                        file.file_kind,
                        filename,
                      )
                    }
                  />
                </li>
              );
            })}
          </ul>
        </div>
      </section>

      {(review.checks ?? []).length > 0 ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.approver.checksKicker")}</p>
              <h2>{t("p35.exceptional.reusableChecks")}</h2>
            </div>
          </div>
          <ul className="approval-record-list">
            {(review.checks ?? []).map((check) => (
              <li key={check.id}>
                <div className="approval-record-head">
                  <span>
                    <strong>{t(`p35.approver.check.${check.check_type}`)}</strong>
                    {" · "}
                    {t(`p35.approver.outcome.${check.outcome}`)}
                  </span>
                  <span className="status-badge status-badge-neutral">
                    {t(`p35.approver.mode.${check.recording_mode}`)}
                  </span>
                </div>
                {check.notes ? (
                  <ReadOnlyNote content={check.notes} label={null} />
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {(review.missing_check_types ?? []).length > 0 ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.approver.checksKicker")}</p>
              <h2>{t("p35.exceptional.missingChecks")}</h2>
              <p className="panel-note-copy">
                {t("p35.exceptional.missingChecksDescription")}
              </p>
            </div>
            <span className="req-tag">{t("p35.common.allRequired")}</span>
          </div>
          <div className="review-check-grid">
            {(review.missing_check_types ?? []).map((checkType) => {
              const acknowledgementError = checkErrors[checkType];
              const errorId = `exceptional-ack-${checkType}-error`;
              return (
                <CheckDeclarationCard key={checkType} checkType={checkType}>
                  <label
                    className={`approval-checkbox ${
                      acknowledgementError ? "is-invalid" : ""
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={Boolean(acknowledgedChecks[checkType])}
                      disabled={!review.can_approve}
                      aria-invalid={acknowledgementError ? true : undefined}
                      aria-describedby={
                        acknowledgementError ? errorId : undefined
                      }
                      onChange={(event) => {
                        const checked = event.target.checked;
                        setAcknowledgedChecks((current) => ({
                          ...current,
                          [checkType]: checked,
                        }));
                        if (checked && checkErrors[checkType]) {
                          setCheckErrors((current) => {
                            const next = { ...current };
                            delete next[checkType];
                            return next;
                          });
                        }
                      }}
                    />
                    <span>
                      <strong>
                        {t(`p35.exceptional.ack.${checkType}`)}
                      </strong>
                      <small
                        id={errorId}
                        className={
                          acknowledgementError ? "field-error" : "field-help"
                        }
                      >
                        {acknowledgementError ??
                          t("p35.exceptional.ackHelp")}
                      </small>
                    </span>
                  </label>
                  <CheckNotesField
                    id={`exception-check-notes-${checkType}`}
                    checkType={checkType}
                    disabled={!review.can_approve}
                    value={checkNotes[checkType] ?? ""}
                    onChange={(value) =>
                      setCheckNotes((current) => ({
                        ...current,
                        [checkType]: value,
                      }))
                    }
                  />
                </CheckDeclarationCard>
              );
            })}
          </div>
        </section>
      ) : null}

      {review.evaluation_reusable && review.evaluation ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.approver.evaluationKicker")}</p>
              <h2>{t("p35.exceptional.reusableEvaluation")}</h2>
              <p className="panel-note-copy">
                {t("p35.approver.evaluationScore")}:{" "}
                {review.evaluation.score ?? "—"}
              </p>
            </div>
          </div>
          <div className="rubric-grid">
            {rowsFromEvaluation(review.evaluation, undefined).map((row) => (
              <div className="rubric-row" key={row.dimension_id}>
                <div className="rubric-copy">
                  <strong>
                    {t("p35.approver.dimensionLabel", {
                      position: row.position,
                      title: row.title,
                    })}
                  </strong>
                  <span className="cell-subtitle">{row.description}</span>
                </div>
                <strong>{row.score ?? "—"}</strong>
              </div>
            ))}
          </div>
        </section>
      ) : (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.approver.evaluationKicker")}</p>
              <h2>{t("p35.exceptional.missingEvaluation")}</h2>
              <p className="panel-note-copy">
                {t("p35.approver.evaluationDescription")}
              </p>
            </div>
          </div>
          {dimensions.length === 0 ? (
            <p className="panel-note-copy">{t("p35.approver.noScheme")}</p>
          ) : null}
          <div className="rubric-grid">
            {dimensions.map((row) => (
              <RubricScoreRow
                key={row.dimension_id}
                row={row}
                disabled={!review.can_approve}
                value={scores[row.dimension_id] ?? ""}
                error={scoreErrors[row.dimension_id]}
                onChange={(value) => {
                  setScores((current) => ({
                    ...current,
                    [row.dimension_id]: value,
                  }));
                  validateScoreField(row.dimension_id, value);
                }}
                onBlur={(value) =>
                  validateScoreField(row.dimension_id, value)
                }
              />
            ))}
          </div>
        </section>
      )}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.noticeKicker")}</p>
            <h2>{t("p35.approver.noticeTitle")}</h2>
            <p className="panel-note-copy">
              {review.private_notice_reusable
                ? t("p35.exceptional.noticeReusableNote")
                : t("p35.approver.noticeDescription")}
            </p>
          </div>
        </div>
        {review.private_notice_reusable ? (
          <ReadOnlyNote content={review.private_notice?.content} />
        ) : (
          <div className="form-stack">
            <ApprovalTextAreaField
              id="exceptional-notice"
              label={t("p35.approver.noticeField")}
              ariaLabel={t("p35.approver.noticeField")}
              requirement="optional"
              value={privateNotice}
              onChange={setPrivateNotice}
              maxLength={PRIVATE_NOTICE_MAX_CHARS}
              help={t("p35.approver.noticeHelp")}
              placeholder={t("p35.approver.noticePlaceholder")}
              rows={3}
              disabled={!review.can_approve}
            />
          </div>
        )}
      </section>

      {review.can_approve ? (
        <section className="panel" aria-labelledby="exceptional-submit-title">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.exceptional.decisionKicker")}</p>
              <h2 id="exceptional-submit-title">
                {t("p35.exceptional.decisionTitle")}
              </h2>
              <p className="panel-note-copy">
                {t("p35.exceptional.decisionDescription")}
              </p>
            </div>
          </div>
          <div className="form-stack">
            <label className="approval-field">
              <FieldLabel
                label={t("p35.exceptional.reasonCategory")}
                requirement="required"
              />
              <select
                aria-label={t("p35.exceptional.reasonCategory")}
                value={reasonCategory}
                onChange={(event) =>
                  setReasonCategory(
                    event.target.value as ExceptionalApprovalReasonCategory,
                  )
                }
              >
                {REASON_CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {t(`p35.exceptional.reasonCategory.${category}`)}
                  </option>
                ))}
              </select>
            </label>
            <ApprovalTextAreaField
              id="exceptional-reason"
              label={t("p35.exceptional.reason")}
              ariaLabel={t("p35.exceptional.reason")}
              requirement="required"
              value={reason}
              onChange={(value) => {
                setReason(value);
                if (reasonError) setReasonError(null);
              }}
              maxLength={EXCEPTIONAL_REASON_MAX_CHARS}
              help={t("p35.exceptional.reasonHelp")}
              placeholder={t("p35.exceptional.reasonPlaceholder")}
              rows={3}
              error={reasonError}
              errorId="exceptional-reason-error"
            />
            <div className="form-actions">
              <button
                type="button"
                className="button"
                disabled={busy}
                onClick={requestApproval}
              >
                {busy
                  ? t("p35.exceptional.submitting")
                  : t("p35.exceptional.submit")}
              </button>
            </div>
          </div>
        </section>
      ) : (
        <section className="panel">
          <p className="panel-note-copy">
            {t("p35.exceptional.notAvailable")}
          </p>
        </section>
      )}

      {confirming ? (
        <ConfirmDialog
          kicker={t("p35.exceptional.kicker")}
          title={t("p35.exceptional.confirmTitle")}
          description={t("p35.exceptional.confirmDescription")}
          confirmLabel={t("p35.exceptional.submit")}
          tone="primary"
          busy={busy}
          onConfirm={() => void submit()}
          onCancel={() => setConfirming(false)}
        />
      ) : null}
    </div>
  );
}
