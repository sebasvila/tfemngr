import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ConfirmDialog } from "../../components/ConfirmDialog";
import { FileDownloadButton } from "../../components/FileDownloadButton";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import {
  approveSubmission,
  getEvaluationScheme,
  getReviewContext,
  listEvaluationSchemes,
  saveEvaluation,
  submitEvaluation,
  updatePrivateNotice,
  upsertCheck,
  type CheckOutcome,
  type CheckResultRead,
  type DegreeLevel,
  type SubmissionCheckType,
} from "../../features/reviews/api";
import { downloadSubmissionFile, getAttempt } from "../../features/submissions/api";
import { useThesis } from "../../features/tfe/queries";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { statusKey } from "../../i18n/labels";
import {
  ApprovalTextAreaField,
  CheckAcknowledgement,
  CheckDeclarationCard,
  CheckNotesField,
  ReadOnlyNote,
  ReadOnlyRubricRow,
  RubricScoreRow,
} from "./ApprovalFields";
import {
  PRIVATE_NOTICE_MAX_CHARS,
  REQUIRED_CHECKS,
  collectScores,
  rowsFromEvaluation,
  scoreErrorKey,
  scoreInputError,
  type ScoreFailure,
} from "./approvalRules";

export function ApproverReviewPage() {
  const { versionId = "" } = useParams();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [error, setError] = useState<Error | null>(null);
  const [errorDetails, setErrorDetails] = useState<string[]>([]);
  const [errorMessageKey, setErrorMessageKey] = useState<
    "p35.approver.reviewLoadFailed" | "p35.approver.checkFailed" | "p35.approver.checkAckFailed" | "p35.approver.evaluationFailed" | "p35.approver.noticeFailed" | "p35.approver.approveFailed" | "p35.approver.cannotApprove" | "p35.approver.invalidScore" | "p35.approver.evaluationRequired" | "p35.approver.noScheme"
  >("p35.approver.reviewLoadFailed");
  const [notice, setNotice] = useState<string | null>(null);
  const [checkNotes, setCheckNotes] = useState<Record<string, string>>({});
  const [acknowledgedChecks, setAcknowledgedChecks] = useState<
    Record<string, boolean>
  >({});
  const [checkErrors, setCheckErrors] = useState<Record<string, string>>({});
  const [scores, setScores] = useState<Record<string, string>>({});
  const [scoreErrors, setScoreErrors] = useState<Record<string, string>>({});
  const [noticeContent, setNoticeContent] = useState("");
  const [busyCheck, setBusyCheck] = useState<string | null>(null);
  const [evaluationBusy, setEvaluationBusy] = useState<"draft" | "submit" | null>(
    null,
  );
  const [noticeBusy, setNoticeBusy] = useState<"save" | "clear" | null>(null);
  const [approveBusy, setApproveBusy] = useState(false);
  const [confirmingApprove, setConfirmingApprove] = useState(false);

  const reviewQuery = useQuery({
    queryKey: ["reviews", "review", versionId],
    queryFn: () => getReviewContext(versionId),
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
      listEvaluationSchemes({
        level,
        status: "ACTIVE",
        limit: 1,
      }),
    enabled: Boolean(level) && !review?.evaluation,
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
  const evaluationReference = review?.evaluation?.version;
  const schemeReference = schemeDetailQuery.data?.id;

  useEffect(() => {
    const next: Record<string, string> = {};
    for (const row of dimensions) {
      next[row.dimension_id] = row.score ?? "";
    }
    setScores(next);
    setScoreErrors({});
  }, [versionId, evaluationReference, schemeReference, dimensions]);

  useEffect(() => {
    const next: Record<string, string> = {};
    for (const check of review?.checks ?? []) {
      next[check.check_type] = check.notes ?? "";
    }
    setCheckNotes(next);
    const nextAcknowledged: Record<string, boolean> = {};
    for (const { checkType, outcome } of REQUIRED_CHECKS) {
      const existing = review?.checks?.find(
        (check) => check.check_type === checkType,
      );
      nextAcknowledged[checkType] = existing?.outcome === outcome;
    }
    setAcknowledgedChecks(nextAcknowledged);
    setCheckErrors({});
  }, [versionId, review?.checks]);

  useEffect(() => {
    setNoticeContent(review?.private_notice?.content ?? "");
  }, [review?.private_notice?.version, review?.private_notice?.content, versionId]);

  async function reload() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["reviews", "review", versionId] }),
      queryClient.invalidateQueries({ queryKey: ["approver", "submissions"] }),
      queryClient.invalidateQueries({ queryKey: ["attempts"] }),
      queryClient.invalidateQueries({ queryKey: ["tfe"] }),
    ]);
  }

  function existingCheck(checkType: SubmissionCheckType): CheckResultRead | undefined {
    return review?.checks?.find((check) => check.check_type === checkType);
  }

  function scoreErrorMap(failures: Record<string, ScoreFailure>): Record<string, string> {
    const localized: Record<string, string> = {};
    for (const [dimensionId, failure] of Object.entries(failures) as [
      string,
      ScoreFailure,
    ][]) {
      localized[dimensionId] = t(scoreErrorKey(failure));
    }
    return localized;
  }

  function scoreSummaryDetails(failures: Record<string, ScoreFailure>): string[] {
    return dimensions.flatMap((row) => {
      const failure = failures[row.dimension_id];
      if (!failure) return [];
      return [
        t("p35.approver.scoreErrorSummary", {
          dimension: t("p35.approver.dimensionLabel", {
            position: row.position,
            title: row.title,
          }),
          message: t(scoreErrorKey(failure)),
        }),
      ];
    });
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

  async function saveCheck(checkType: SubmissionCheckType, outcome: CheckOutcome) {
    setError(null);
    setErrorDetails([]);
    setErrorMessageKey("p35.approver.checkFailed");
    setNotice(null);
    if (!acknowledgedChecks[checkType]) {
      setCheckErrors((current) => ({
        ...current,
        [checkType]: t("p35.approver.ackRequired"),
      }));
      setErrorMessageKey("p35.approver.checkAckFailed");
      setError(new LocalizedError(t("p35.approver.checkAckFailed")));
      setErrorDetails([
        t("p35.approver.ackSummary", {
          check: t(`p35.approver.check.${checkType}`),
        }),
      ]);
      return;
    }
    setCheckErrors((current) => {
      if (!current[checkType]) return current;
      const next = { ...current };
      delete next[checkType];
      return next;
    });
    setBusyCheck(checkType);
    try {
      const existing = existingCheck(checkType);
      await upsertCheck(versionId, {
        check_type: checkType,
        outcome,
        notes: checkNotes[checkType]?.trim() || null,
        expected_version: existing?.version ?? null,
      });
      setNotice(t("p35.approver.checkSaved"));
      await reload();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.approver.checkFailed")),
      );
    } finally {
      setBusyCheck(null);
    }
  }

  async function saveDraft() {
    setError(null);
    setErrorDetails([]);
    setErrorMessageKey("p35.approver.invalidScore");
    setNotice(null);
    const collected = collectScores(dimensions, scores, { requireAll: false });
    if (Object.keys(collected.errors).length > 0) {
      setScoreErrors(scoreErrorMap(collected.errors));
      setError(new LocalizedError(t("p35.approver.invalidScore")));
      setErrorDetails(scoreSummaryDetails(collected.errors));
      return;
    }
    setScoreErrors({});
    setErrorMessageKey("p35.approver.evaluationFailed");
    setEvaluationBusy("draft");
    try {
      await saveEvaluation(versionId, {
        expected_version: review?.evaluation?.version ?? null,
        scores: collected.scores,
      });
      setNotice(t("p35.approver.evaluationSaved"));
      await reload();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.approver.evaluationFailed")),
      );
    } finally {
      setEvaluationBusy(null);
    }
  }

  async function submitAdvisorEvaluation() {
    setError(null);
    setErrorDetails([]);
    setErrorMessageKey("p35.approver.evaluationRequired");
    setNotice(null);
    if (dimensions.length === 0) {
      setErrorMessageKey("p35.approver.noScheme");
      setError(new LocalizedError(t("p35.approver.noScheme")));
      return;
    }
    const collected = collectScores(dimensions, scores, { requireAll: true });
    if (Object.keys(collected.errors).length > 0) {
      const hasNonRequired = Object.values(collected.errors).some(
        (failure) => failure !== "required",
      );
      const key = hasNonRequired
        ? "p35.approver.invalidScore"
        : "p35.approver.evaluationRequired";
      setScoreErrors(scoreErrorMap(collected.errors));
      setErrorMessageKey(key);
      setError(new LocalizedError(t(key)));
      setErrorDetails(scoreSummaryDetails(collected.errors));
      return;
    }
    setScoreErrors({});
    setErrorMessageKey("p35.approver.evaluationFailed");
    setEvaluationBusy("submit");
    let savedVersion: number | null = null;
    try {
      const saved = await saveEvaluation(versionId, {
        expected_version: review?.evaluation?.version ?? null,
        scores: collected.scores,
      });
      savedVersion = saved.version;
      await submitEvaluation(versionId, { expected_version: saved.version });
      setNotice(t("p35.approver.evaluationSubmitted"));
      await reload();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.approver.evaluationFailed")),
      );
      if (savedVersion !== null) {
        await reload();
      }
    } finally {
      setEvaluationBusy(null);
    }
  }

  async function saveNotice(clear: boolean) {
    setError(null);
    setErrorDetails([]);
    setErrorMessageKey("p35.approver.noticeFailed");
    setNotice(null);
    setNoticeBusy(clear ? "clear" : "save");
    try {
      const content = clear ? null : noticeContent.trim() || null;
      const result = await updatePrivateNotice(versionId, {
        expected_version: review?.private_notice?.version ?? null,
        content,
      });
      setNoticeContent(result.notice?.content ?? "");
      setNotice(
        clear
          ? t("p35.approver.noticeCleared")
          : t("p35.approver.noticeSaved"),
      );
      await reload();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.approver.noticeFailed")),
      );
    } finally {
      setNoticeBusy(null);
    }
  }

  function requestApproval() {
    if (!review) return;
    setError(null);
    setErrorDetails([]);
    setNotice(null);
    const details: string[] = [];
    for (const { checkType, outcome } of REQUIRED_CHECKS) {
      const existing = existingCheck(checkType);
      if (!existing || existing.outcome !== outcome) {
        details.push(
          t("p35.approver.missingCheckSummary", {
            check: t(`p35.approver.check.${checkType}`),
          }),
        );
      }
    }
    if (review.evaluation?.status !== "COMPLETED") {
      details.push(t("p35.approver.evaluationRequired"));
    }
    if (!review.can_approve || details.length > 0) {
      setErrorMessageKey("p35.approver.cannotApprove");
      setError(new LocalizedError(t("p35.approver.cannotApprove")));
      setErrorDetails(
        details.length > 0 ? details : [t("p35.approver.cannotApprove")],
      );
      return;
    }
    if (!attemptQuery.data) {
      setErrorMessageKey("p35.approver.approveFailed");
      setError(new LocalizedError(t("p35.approver.approveFailed")));
      return;
    }
    setConfirmingApprove(true);
  }

  async function approve() {
    setError(null);
    setErrorDetails([]);
    setErrorMessageKey("p35.approver.approveFailed");
    setNotice(null);
    const attempt = attemptQuery.data;
    if (!attempt) {
      setError(new LocalizedError(t("p35.approver.approveFailed")));
      return;
    }
    setApproveBusy(true);
    try {
      await approveSubmission(versionId, {
        expected_attempt_version: attempt.version,
      });
      setConfirmingApprove(false);
      setNotice(t("p35.approver.approved"));
      await reload();
    } catch (caught) {
      setConfirmingApprove(false);
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.approver.approveFailed")),
      );
    } finally {
      setApproveBusy(false);
    }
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
          message={t("p35.approver.reviewLoadFailed")}
        />
        <Link className="button button-secondary" to="/approver/submissions">
          {t("p35.approver.backToQueue")}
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

  const canEdit = review.can_edit;
  const deadlinePassed =
    new Date(review.submission_deadline).getTime() <= Date.now();
  const isFrozen =
    review.evaluation?.status === "FROZEN" || review.submission_status === "LOCKED";
  const dimensionsReadOnly = !canEdit || isFrozen;
  const noticeReadOnly =
    !canEdit || Boolean(review.private_notice?.frozen_at);
  const canEditEvaluation = canEdit && !isFrozen;

  return (
    <div className="page-stack approver-review-page">
      <div className="link-row">
        <Link className="button button-small button-secondary" to="/approver/submissions">
          {t("p35.approver.backToQueue")}
        </Link>
      </div>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.reviewKicker")}</p>
            <h2>{t("p35.approver.reviewTitle")}</h2>
            <p className="panel-note-copy">
              {thesisQuery.data?.title ?? t("p35.approver.reviewKicker")} ·{" "}
              {t(statusKey(review.attempt_status))} · v
              {review.version.version_number}
            </p>
          </div>
        </div>
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {error ? (
          <ProblemAlert
            error={error}
            message={t(errorMessageKey)}
            details={errorDetails}
          />
        ) : null}
        {!canEdit ? (
          <p className="panel-note-copy">
            {review.submission_status === "LOCKED" || isFrozen
              ? t("p35.approver.submissionLocked")
              : deadlinePassed
                ? t("p35.approver.deadlinePassed")
                : t("p35.approver.readOnly")}
          </p>
        ) : null}
        <dl className="facts-tight">
          <div>
            <dt>{t("p35.approver.deadline")}</dt>
            <dd>{formatSchoolDateTime(review.submission_deadline, locale)}</dd>
          </div>
          <div>
            <dt>{t("p35.approver.versionDetails")}</dt>
            <dd>
              v{review.version.version_number} ·{" "}
              {t(`p35.submission.versionStatus.${review.version.status}`)}
            </dd>
          </div>
          {review.evaluation?.score ? (
            <div>
              <dt>{t("p35.approver.evaluationScore")}</dt>
              <dd>{review.evaluation.score}</dd>
            </div>
          ) : null}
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

      <section className="panel" aria-labelledby="review-checks-title">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.checksKicker")}</p>
            <h2 id="review-checks-title">{t("p35.approver.checksTitle")}</h2>
            <p className="panel-note-copy">{t("p35.approver.checksDescription")}</p>
          </div>
          <span className="req-tag">{t("p35.approver.checksRequired")}</span>
        </div>
        <div className="review-check-grid">
          {REQUIRED_CHECKS.map(({ checkType, outcome }) => {
            const existing = existingCheck(checkType);
            const acknowledgementError = checkErrors[checkType];
            const errorId = `approver-ack-${checkType}-error`;
            return (
              <CheckDeclarationCard key={checkType} checkType={checkType}>
                {existing ? (
                  <p className="cell-subtitle">
                    {t("p35.approver.recordedAt")}:{" "}
                    {formatSchoolDateTime(existing.recorded_at, locale)} ·{" "}
                    {t(`p35.approver.mode.${existing.recording_mode}`)}
                  </p>
                ) : (
                  <p className="cell-subtitle">{t("p35.approver.incomplete")}</p>
                )}
                {canEdit ? (
                  <>
                    <CheckAcknowledgement
                      checkType={checkType}
                      checked={Boolean(acknowledgedChecks[checkType])}
                      disabled={busyCheck === checkType}
                      error={acknowledgementError}
                      errorId={errorId}
                      help={t("p35.approver.ackHelp")}
                      onChange={(checked) => {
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
                    <CheckNotesField
                      id={`approver-check-notes-${checkType}`}
                      checkType={checkType}
                      value={checkNotes[checkType] ?? ""}
                      onChange={(value) =>
                        setCheckNotes((current) => ({
                          ...current,
                          [checkType]: value,
                        }))
                      }
                    />
                    <div className="form-actions">
                      <button
                        type="button"
                        className="button button-secondary button-small"
                        aria-label={`${t("p35.approver.saveCheck")} · ${t(`p35.approver.check.${checkType}`)}`}
                        disabled={busyCheck === checkType}
                        onClick={() => void saveCheck(checkType, outcome)}
                      >
                        {busyCheck === checkType
                          ? t("p35.approver.saving")
                          : t("p35.approver.saveCheck")}
                      </button>
                    </div>
                  </>
                ) : existing?.notes ? (
                  <ReadOnlyNote content={existing.notes} label={null} />
                ) : null}
              </CheckDeclarationCard>
            );
          })}
        </div>
      </section>

      <section className="panel" aria-labelledby="review-evaluation-title">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.evaluationKicker")}</p>
            <h2 id="review-evaluation-title">{t("p35.approver.evaluationTitle")}</h2>
            <p className="panel-note-copy">
              {t("p35.approver.evaluationDescription")}
            </p>
          </div>
        </div>
        <div className="form-stack">
          {dimensions.length === 0 && canEdit ? (
            <p className="panel-note-copy">{t("p35.approver.noScheme")}</p>
          ) : null}
          {dimensions.length > 0 ? (
            <div className="rubric-grid">
              {dimensionsReadOnly
                ? dimensions.map((row) => (
                    <ReadOnlyRubricRow key={row.dimension_id} row={row} />
                  ))
                : dimensions.map((row) => (
                    <RubricScoreRow
                      key={row.dimension_id}
                      row={row}
                      disabled={false}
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
          ) : null}
          {review.evaluation?.score ? (
            <p className="panel-note-copy">
              <strong>{t("p35.approver.evaluationScore")}:</strong>{" "}
              {review.evaluation.score}
            </p>
          ) : null}
          {canEditEvaluation && dimensions.length > 0 ? (
            <div className="form-actions">
              <button
                type="button"
                className="button button-secondary"
                disabled={evaluationBusy !== null}
                onClick={() => void saveDraft()}
              >
                {evaluationBusy === "draft"
                  ? t("p35.approver.saving")
                  : t("p35.approver.saveDraft")}
              </button>
              <button
                type="button"
                className="button"
                disabled={evaluationBusy !== null}
                onClick={() => void submitAdvisorEvaluation()}
              >
                {evaluationBusy === "submit"
                  ? t("p35.approver.saving")
                  : t("p35.approver.submitEvaluation")}
              </button>
            </div>
          ) : null}
        </div>
      </section>

      <section className="panel" aria-labelledby="review-notice-title">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.noticeKicker")}</p>
            <h2 id="review-notice-title">{t("p35.approver.noticeTitle")}</h2>
            <p className="panel-note-copy">{t("p35.approver.noticeDescription")}</p>
          </div>
        </div>
        {noticeReadOnly ? (
          <ReadOnlyNote content={review.private_notice?.content ?? null} />
        ) : (
          <div className="form-stack">
            <ApprovalTextAreaField
              id="approver-notice"
              label={t("p35.approver.noticeField")}
              ariaLabel={t("p35.approver.noticeField")}
              requirement="optional"
              value={noticeContent}
              onChange={setNoticeContent}
              maxLength={PRIVATE_NOTICE_MAX_CHARS}
              help={t("p35.approver.noticeHelp")}
              placeholder={t("p35.approver.noticePlaceholder")}
              rows={3}
            />
            <div className="form-actions">
              <button
                type="button"
                className="button button-secondary"
                disabled={noticeBusy !== null}
                onClick={() => void saveNotice(false)}
              >
                {noticeBusy === "save"
                  ? t("p35.approver.saving")
                  : t("p35.approver.saveNotice")}
              </button>
              {review.private_notice ? (
                <button
                  type="button"
                  className="button button-danger"
                  disabled={noticeBusy !== null}
                  onClick={() => void saveNotice(true)}
                >
                  {noticeBusy === "clear"
                    ? t("p35.approver.saving")
                    : t("p35.approver.clearNotice")}
                </button>
              ) : null}
            </div>
          </div>
        )}
        {review.private_notice?.frozen_at ? (
          <p className="panel-note-copy">
            {t("p35.approver.noticeFrozen")} · {t("p35.approver.frozenAt")}:{" "}
            {formatSchoolDateTime(review.private_notice.frozen_at, locale)}
          </p>
        ) : null}
      </section>

      <section className="panel" aria-labelledby="review-decision-title">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.decisionKicker")}</p>
            <h2 id="review-decision-title">{t("p35.approver.decisionTitle")}</h2>
            <p className="panel-note-copy">{t("p35.approver.decisionDescription")}</p>
          </div>
        </div>
        {review.submission_status === "LOCKED" || isFrozen ? (
          <div role="status">
            <p className="form-success">
              {t("p35.approver.approvalResultTitle")}
            </p>
            <p className="panel-note-copy">
              {t("p35.approver.approvalResultBody")}
            </p>
          </div>
        ) : !canEdit ? (
          <p className="panel-note-copy">
            {deadlinePassed
              ? t("p35.approver.deadlinePassed")
              : t("p35.approver.readOnly")}
          </p>
        ) : (
          <div className="form-stack">
            {!attemptQuery.isPending && !attemptQuery.data ? (
              <p className="cell-subtitle">{t("p35.approver.approveFailed")}</p>
            ) : null}
            <div className="form-actions">
              <button
                type="button"
                className="button"
                disabled={approveBusy}
                onClick={requestApproval}
              >
                {approveBusy
                  ? t("p35.approver.approving")
                  : t("p35.approver.approve")}
              </button>
            </div>
          </div>
        )}
        {confirmingApprove ? (
          <ConfirmDialog
            kicker={t("p35.approver.decisionKicker")}
            title={t("p35.approver.approveConfirmTitle")}
            description={t("p35.approver.approveConfirmDescription")}
            confirmLabel={t("p35.approver.approve")}
            tone="primary"
            busy={approveBusy}
            onConfirm={() => void approve()}
            onCancel={() => setConfirmingApprove(false)}
          />
        ) : null}
      </section>
    </div>
  );
}
