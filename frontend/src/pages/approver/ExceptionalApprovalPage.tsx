import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ConfirmDialog } from "../../components/ConfirmDialog";
import { FileDownloadButton } from "../../components/FileDownloadButton";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { statusKey } from "../../i18n/labels";
import {
  approveSubmissionExceptionally,
  getEvaluationScheme,
  getExceptionalReviewContext,
  listEvaluationSchemes,
  type AdvisorEvaluationRead,
  type ApprovalResultRead,
  type CheckOutcome,
  type DegreeLevel,
  type EvaluationSchemeRead,
  type ExceptionalApprovalReasonCategory,
  type SubmissionCheckType,
} from "../../features/reviews/api";
import { downloadSubmissionFile, getAttempt } from "../../features/submissions/api";
import { useThesis } from "../../features/tfe/queries";

type RubricRow = {
  dimension_id: string;
  position: number;
  title: string;
  description: string;
  weight_percent: number;
  score?: string | null;
};

const REASON_CATEGORIES: readonly ExceptionalApprovalReasonCategory[] = [
  "APPROVER_UNAVAILABLE",
  "CONFLICT_OF_INTEREST",
  "ADMINISTRATIVE_CONTINGENCY",
  "OTHER",
];

function expectedOutcome(checkType: SubmissionCheckType): CheckOutcome {
  return checkType === "PLAGIARISM" ? "NO_ISSUE" : "PASSED";
}

function parseScore(value: string): number | null {
  const trimmed = value.trim();
  if (!trimmed) return null;
  if (!/^\d{1,2}(\.\d{1,2})?$/.test(trimmed)) return null;
  const parsed = Number(trimmed);
  if (!Number.isFinite(parsed) || parsed < 0 || parsed > 10) return null;
  return parsed;
}

function rowsFromEvaluation(
  evaluation: AdvisorEvaluationRead | null | undefined,
  scheme: EvaluationSchemeRead | undefined,
): RubricRow[] {
  if (evaluation?.dimensions?.length) {
    return evaluation.dimensions.map((dimension) => ({
      dimension_id: dimension.dimension_id,
      position: dimension.position,
      title: dimension.title,
      description: dimension.description,
      weight_percent: dimension.weight_percent,
      score: dimension.score,
    }));
  }
  return (
    (scheme?.advisor_rubric.dimensions ?? []).map((dimension) => ({
      dimension_id: dimension.id,
      position: dimension.position,
      title: dimension.title,
      description: dimension.description,
      weight_percent: dimension.weight_percent,
      score: null,
    })) ?? []
  );
}

export function ExceptionalApprovalPage() {
  const { versionId = "" } = useParams();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [error, setError] = useState<Error | null>(null);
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
    () =>
      rowsFromEvaluation(review?.evaluation, schemeDetailQuery.data),
    [review?.evaluation, schemeDetailQuery.data],
  );

  useEffect(() => {
    const next: Record<string, string> = {};
    for (const row of dimensions) {
      next[row.dimension_id] = row.score ?? "";
    }
    setScores(next);
  }, [versionId, review?.evaluation?.version, schemeDetailQuery.data?.id, dimensions]);

  useEffect(() => {
    setPrivateNotice(review?.private_notice?.content ?? "");
  }, [versionId, review?.private_notice?.version, review?.private_notice?.content]);

  async function reload() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["reviews", "review"] }),
      queryClient.invalidateQueries({ queryKey: ["attempts"] }),
      queryClient.invalidateQueries({ queryKey: ["tfe"] }),
      queryClient.invalidateQueries({ queryKey: ["approver", "submissions"] }),
    ]);
  }

  async function submit() {
    if (!review) return;
    setError(null);
    setNotice(null);
    const cleanReason = reason.trim();
    if (!cleanReason) {
      setError(new LocalizedError(t("p35.exceptional.reasonRequired")));
      setConfirming(false);
      return;
    }
    let scoresPayload: { dimension_id: string; score: string }[] | null = null;
    if (!review.evaluation_reusable) {
      const values: { dimension_id: string; score: string }[] = [];
      for (const row of dimensions) {
        const raw = scores[row.dimension_id] ?? "";
        if (parseScore(raw) === null) {
          setError(new LocalizedError(t("p35.approver.invalidScore")));
          setConfirming(false);
          return;
        }
        values.push({ dimension_id: row.dimension_id, score: raw.trim() });
      }
      if (values.length === 0) {
        setError(new LocalizedError(t("p35.approver.noScheme")));
        setConfirming(false);
        return;
      }
      scoresPayload = values;
    }
    setBusy(true);
    try {
      const response = await approveSubmissionExceptionally(versionId, {
        reason_category: reasonCategory,
        reason: cleanReason,
        expected_attempt_version: review.attempt_version,
        checks: (review.missing_check_types ?? []).map((checkType) => ({
          check_type: checkType,
          outcome: expectedOutcome(checkType),
          notes: checkNotes[checkType]?.trim() || null,
        })),
        evaluation: review.evaluation_reusable
          ? null
          : { scores: scoresPayload ?? [] },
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
            <dt>{t("p35.exceptional.attemptStatus")}</dt>
            <dd>{t(statusKey(review.attempt_status))}</dd>
          </div>
          <div>
            <dt>{t("p35.approver.deadline")}</dt>
            <dd>{formatSchoolDateTime(review.submission_deadline, locale)}</dd>
          </div>
          <div>
            <dt>{t("p35.approver.versionDetails")}</dt>
            <dd>v{review.version.version_number}</dd>
          </div>
          <div>
            <dt>{t("p35.exceptional.originalApprover")}</dt>
            <dd>{review.original_approver_teacher_id ?? "—"}</dd>
          </div>
        </dl>
        <div className="panel">
          <h3>{t("p35.approver.files")}</h3>
          <ul className="submission-file-list">
            {(review.version.files ?? []).map((file) => (
              <li key={file.id}>
                <span className="submission-file-meta">
                  <strong>{t(`p35.common.kind.${file.file_kind}`)}</strong>{" "}
                  {file.original_filename}
                </span>
                <FileDownloadButton
                  ariaLabel={t("p35.submission.downloadFile", {
                    filename: file.original_filename,
                  })}
                  onDownload={() =>
                    downloadSubmissionFile(
                      review.version.id,
                      file.file_kind,
                      file.original_filename,
                    )
                  }
                />
              </li>
            ))}
          </ul>
        </div>
      </section>

      {(review.checks ?? []).length > 0 ? (
        <section className="panel">
          <h2>{t("p35.exceptional.reusableChecks")}</h2>
          <ul className="plain-list">
            {(review.checks ?? []).map((check) => (
              <li key={check.id}>
                <strong>{t(`p35.approver.check.${check.check_type}`)}</strong>:{" "}
                {t(`p35.approver.outcome.${check.outcome}`)}
                {check.notes ? ` · ${check.notes}` : ""}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {(review.missing_check_types ?? []).length > 0 ? (
        <section className="panel">
          <h2>{t("p35.exceptional.missingChecks")}</h2>
          <div className="review-check-grid">
            {(review.missing_check_types ?? []).map((checkType) => {
              const outcome = expectedOutcome(checkType);
              return (
                <div className="panel panel-note review-check-card" key={checkType}>
                  <h3>{t(`p35.approver.check.${checkType}`)}</h3>
                  <p className="cell-subtitle">
                    {t(`p35.approver.outcome.${outcome}`)}
                  </p>
                  <label>
                    <span>{t("p35.approver.notes")}</span>
                    <textarea
                      maxLength={2000}
                      disabled={!review.can_approve}
                      aria-label={`${t("p35.approver.notes")} · ${t(`p35.approver.check.${checkType}`)}`}
                      value={checkNotes[checkType] ?? ""}
                      onChange={(event) =>
                        setCheckNotes((current) => ({
                          ...current,
                          [checkType]: event.target.value,
                        }))
                      }
                    />
                    <span className="field-help">{t("p35.approver.notesHelp")}</span>
                  </label>
                </div>
              );
            })}
          </div>
        </section>
      ) : null}

      {review.evaluation_reusable && review.evaluation ? (
        <section className="panel">
          <h2>{t("p35.exceptional.reusableEvaluation")}</h2>
          <p className="panel-note-copy">
            {t("p35.approver.evaluationScore")}: {review.evaluation.score ?? "—"}
          </p>
          <div className="rubric-grid">
            {rowsFromEvaluation(review.evaluation, undefined).map((row) => (
              <div className="rubric-row" key={row.dimension_id}>
                <span>
                  <strong>
                    {t("p35.approver.dimensionLabel", {
                      position: row.position,
                      title: row.title,
                    })}
                  </strong>
                  <span className="cell-subtitle">{row.description}</span>
                </span>
                <strong>{row.score ?? "—"}</strong>
              </div>
            ))}
          </div>
        </section>
      ) : (
        <section className="panel">
          <h2>{t("p35.exceptional.missingEvaluation")}</h2>
          {dimensions.length === 0 ? (
            <p className="panel-note-copy">{t("p35.approver.noScheme")}</p>
          ) : null}
          <div className="rubric-grid">
            {dimensions.map((row) => (
              <label className="rubric-row" key={row.dimension_id}>
                <span>
                  <strong>
                    {t("p35.approver.dimensionLabel", {
                      position: row.position,
                      title: row.title,
                    })}
                  </strong>{" "}
                  <small>
                    {t("p35.approver.weight", { weight: row.weight_percent })}
                  </small>
                  <span className="cell-subtitle">{row.description}</span>
                </span>
                <input
                  type="number"
                  min={0}
                  max={10}
                  step="0.01"
                  disabled={!review.can_approve}
                  aria-label={`${row.title} ${t("p35.approver.score")}`}
                  value={scores[row.dimension_id] ?? ""}
                  onChange={(event) =>
                    setScores((current) => ({
                      ...current,
                      [row.dimension_id]: event.target.value,
                    }))
                  }
                />
              </label>
            ))}
          </div>
        </section>
      )}

      <section className="panel">
        {review.private_notice_reusable ? (
          <>
            <h2>{t("p35.exceptional.reusableNotice")}</h2>
            <p className="panel-note-copy">
              {t("p35.exceptional.noticeReusableNote")}
            </p>
            <p className="panel-note-copy">
              {review.private_notice?.content ?? "—"}
            </p>
          </>
        ) : (
          <>
            <h2>{t("p35.exceptional.newNotice")}</h2>
            <label>
              <span>{t("p35.exceptional.newNotice")}</span>
              <textarea
                maxLength={1000}
                disabled={!review.can_approve}
                value={privateNotice}
                onChange={(event) => setPrivateNotice(event.target.value)}
              />
            </label>
          </>
        )}
      </section>

      {review.can_approve ? (
        <section className="panel" aria-labelledby="exceptional-submit-title">
          <h2 id="exceptional-submit-title">{t("p35.exceptional.title")}</h2>
          <label>
            <span>{t("p35.exceptional.reasonCategory")}</span>
            <select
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
          <label>
            <span>{t("p35.exceptional.reason")}</span>
            <textarea
              required
              maxLength={2000}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
          </label>
          <div className="form-actions">
            <button
              type="button"
              className="button"
              disabled={busy}
              onClick={() => {
                setError(null);
                if (!reason.trim()) {
                  setError(
                    new LocalizedError(t("p35.exceptional.reasonRequired")),
                  );
                  return;
                }
                setConfirming(true);
              }}
            >
              {busy
                ? t("p35.exceptional.submitting")
                : t("p35.exceptional.submit")}
            </button>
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
