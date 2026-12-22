import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { isSuperuser, useAuth } from "../../auth/session";
import { ActionFeedback } from "../../components/ActionFeedback";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { Drawer } from "../../components/Drawer";
import { ProblemAlert } from "../../components/ProblemAlert";
import { ReplacementStatusNotice } from "../../components/ReplacementStatusNotice";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import {
  listCommitteeReplacementCandidates,
  listCommitteeReplacements,
  requestCommitteeReplacement,
} from "../../features/committees/api";
import { getAttemptSubmission } from "../../features/submissions/api";
import {
  acceptThesisAgreement,
  rejectThesis,
} from "../../features/tfe/api";
import {
  overviewHref,
  overviewOriginFromSearch,
  withOverviewOrigin,
} from "../../features/tfe/overviewContext";
import { tfeKeys } from "../../features/tfe/queryKeys";
import { useThesis } from "../../features/tfe/queries";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { statusKey, VISIBLE_STATE_KEYS } from "../../i18n/labels";
import { formatSchoolDateTime } from "../../i18n/format";
import { RegistrarActionsPanel } from "./RegistrarActionsPanel";
import { SubmissionPanel } from "./SubmissionPanel";
import {
  ThesisFactsPanel,
  ThesisStampsPanel,
  ThesisWorkPanel,
} from "./ThesisPanels";

type Thesis = components["schemas"]["ThesisRead"];
type Replacement = components["schemas"]["CommitteeReplacementSummaryRead"];
type ReplacementRead = components["schemas"]["CommitteeReplacementRead"];
type ReplacementScope = components["schemas"]["CommitteeReplacementScope"];

const THESIS_NOTES: Partial<Record<Thesis["visible_state"], TranslationKey>> = {
  STUDENT_AGREEMENT_PENDING: "tfe.thesis.noteStudentAgreement",
  AWAITING_INSCRIPTION: "tfe.thesis.noteAwaitingInscription",
  ENROLMENT_PENDING: "tfe.thesis.noteEnrolmentPending",
  SUBMISSION_PENDING: "tfe.thesis.noteSubmissionPending",
  UNDER_REVIEW: "tfe.thesis.noteUnderReview",
  APPROVED_FOR_DEFENCE: "tfe.thesis.noteApprovedForDefence",
  DEFENDED: "tfe.thesis.noteDefended",
  CLOSED: "tfe.thesis.noteClosed",
};

export function ThesisPage() {
  const { thesisId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [rejected, setRejected] = useState(false);
  const [confirmingReject, setConfirmingReject] = useState(false);

  const thesisQuery = useThesis(thesisId);
  const thesis: Thesis | undefined = thesisQuery.data;
  const studentOwner = Boolean(
    thesis && session && thesis.student_person_id === session.user.person_id,
  );
  const isTeacher = Boolean(session?.user.roles.includes("TEACHER"));
  const isStaff = Boolean(
    session?.user.roles.some((role) =>
      ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"].includes(role),
    ),
  );
  const isVice = Boolean(session?.user.roles.includes("VICEDEAN"));
  const isCoordinator = Boolean(
    session?.user.roles.includes("DEGREE_COORDINATOR"),
  );
  const isOperationalSubmissionReader = Boolean(
    session?.user.roles.some((role) =>
      [
        "SUPERUSER",
        "CLERK_ADMIN",
        "CLERK_PLAIN",
        "VICEDEAN",
      ].includes(role),
    ),
  );
  const canReadAccessLog = Boolean(
    session?.user.roles.some((role) =>
      ["SUPERUSER", "CLERK_ADMIN", "VICEDEAN"].includes(role),
    ),
  );
  const overviewOrigin = overviewOriginFromSearch(searchParams);
  const withOverviewReturn = (path: string) =>
    overviewOrigin ? withOverviewOrigin(path, overviewOrigin) : path;
  const cameFromAssigned = searchParams.get("from") === "assigned";
  const cameFromRegistrar = searchParams.get("from") === "registrar";
  const cameFromCommitteeDefence =
    searchParams.get("from") === "committee-defence";
  const cameFromCommittee = searchParams.get("from") === "committee";
  const cameFromCommitteeReview =
    searchParams.get("from") === "committee-review";
  const cameFromCommitteeReplacements =
    searchParams.get("from") === "committee-replacements";
  const cameFromCommittees = searchParams.get("from") === "committees";
  const shouldOpenReplacement = searchParams.get("replace") === "1";
  const studentCanAccept = Boolean(
    thesis &&
      thesis.status === "DRAFT" &&
      studentOwner &&
      !thesis.agreement?.student_accepted_at,
  );
  const studentCanReject = studentCanAccept;

  const [exceptionalOpen, setExceptionalOpen] = useState(false);
  const [replacementScope, setReplacementScope] =
    useState<ReplacementScope>("SINGLE_MEMBER");
  const [replacementMemberId, setReplacementMemberId] = useState("");
  const [requestedTeacherId, setRequestedTeacherId] = useState("");
  const [allowMovable, setAllowMovable] = useState(false);
  const [replacementReason, setReplacementReason] = useState("");
  const [exceptionalPending, setExceptionalPending] =
    useState<ReplacementRead | null>(null);
  const [replacementOpenedFromQueue, setReplacementOpenedFromQueue] =
    useState(false);

  const canManageReplacements = Boolean(
    session &&
      (session.user.roles.includes("CLERK_ADMIN") ||
        isSuperuser(session.user)),
  );
  const committeeId = thesis?.committee?.id;
  const canChangeCommittee = Boolean(
    canManageReplacements &&
      thesis?.committee &&
      !["CLOSED", "DEFENDED"].includes(thesis.visible_state) &&
      (!thesis.defence ||
        ["PROVISIONAL", "CONFIRMED"].includes(thesis.defence.state)),
  );
  const latestAttempt = thesis?.attempts?.at(-1);
  const isCoAdvisor = thesis?.your_role?.role === "CO_ADVISOR";
  const oversightDossierAttempt =
    (isVice || isCoordinator) &&
    latestAttempt &&
    (thesis?.visible_state === "APPROVED_FOR_DEFENCE" ||
      thesis?.visible_state === "DEFENDED")
      ? latestAttempt
      : undefined;
  const submissionStatusQuery = useQuery({
    queryKey: ["submissions", "attempt", latestAttempt?.id],
    queryFn: () => getAttemptSubmission(latestAttempt!.id),
    enabled: Boolean(
      thesis &&
        latestAttempt &&
        (isOperationalSubmissionReader || isVice),
    ),
  });
  const currentSubmission = submissionStatusQuery.data ?? null;
  const exceptionalVersionId =
    isVice &&
    latestAttempt &&
    (latestAttempt.status === "UNDER_REVIEW" || latestAttempt.status === "EXPIRED") &&
    currentSubmission?.status === "OPEN"
      ? currentSubmission.active_version?.id
      : undefined;

  const pendingReplacementQuery = useQuery({
    queryKey: ["committee-replacements", "committee", committeeId, "pending"],
    queryFn: () =>
      listCommitteeReplacements({
        committeeId,
        status: "PENDING",
        limit: 1,
      }),
    enabled: Boolean(canManageReplacements && committeeId),
  });
  const pendingReplacement: Replacement | undefined =
    pendingReplacementQuery.data?.items[0];
  const candidateMode = allowMovable ? "POST_SCHEDULING_MOVABLE" : "AUTO";
  const replacementCandidatesQuery = useQuery({
    queryKey: [
      "committee-replacements",
      "candidates",
      committeeId,
      replacementMemberId,
      candidateMode,
    ],
    queryFn: () =>
      listCommitteeReplacementCandidates(committeeId!, {
        replacedMemberId: replacementMemberId,
        mode: allowMovable ? "POST_SCHEDULING_MOVABLE" : undefined,
      }),
    enabled: Boolean(
      exceptionalOpen &&
        committeeId &&
        replacementScope === "SINGLE_MEMBER" &&
        replacementMemberId,
    ),
  });
  const replacementCandidates = useMemo(
    () => replacementCandidatesQuery.data?.items ?? [],
    [replacementCandidatesQuery.data],
  );

  useEffect(() => {
    if (!replacementCandidatesQuery.isSuccess) return;
    if (
      requestedTeacherId &&
      !replacementCandidates.some(
        (candidate) => candidate.teacher_id === requestedTeacherId,
      )
    ) {
      setRequestedTeacherId("");
    }
  }, [
    replacementCandidates,
    replacementCandidatesQuery.isSuccess,
    requestedTeacherId,
  ]);

  const exceptionalMutation = useMutation({
    mutationFn: () => {
      if (!committeeId) throw new Error(t("p27.committees.replacementMissing"));
      return requestCommitteeReplacement(committeeId, {
        scope: replacementScope,
        replaced_committee_member_id:
          replacementScope === "SINGLE_MEMBER"
            ? replacementMemberId
            : undefined,
        requested_teacher_id:
          replacementScope === "SINGLE_MEMBER"
            ? requestedTeacherId || undefined
            : undefined,
        mode: allowMovable ? "POST_SCHEDULING_MOVABLE" : undefined,
        reason: replacementReason,
      });
    },
    onSuccess: (replacement) => {
      setExceptionalOpen(false);
      setExceptionalPending(
        replacement.status === "PENDING" ? replacement : null,
      );
      setNotice(
        replacement.status === "COMPLETED"
          ? t("p27.committees.exceptionalCompleted")
          : null,
      );
      void queryClient.invalidateQueries({ queryKey: ["tfe"] });
      void queryClient.invalidateQueries({
        queryKey: ["committee-replacements"],
      });
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
      void queryClient.invalidateQueries({ queryKey: ["my-defence"] });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const openExceptional = useCallback(() => {
    setError(null);
    setNotice(null);
    setExceptionalPending(null);
    setReplacementScope("SINGLE_MEMBER");
    setReplacementMemberId(thesis?.committee?.members[0]?.member_id ?? "");
    setRequestedTeacherId("");
    setAllowMovable(false);
    setReplacementReason("");
    setExceptionalOpen(true);
  }, [thesis]);

  useEffect(() => {
    if (
      shouldOpenReplacement &&
      !replacementOpenedFromQueue &&
      canChangeCommittee &&
      !pendingReplacementQuery.isLoading &&
      !pendingReplacement
    ) {
      setReplacementOpenedFromQueue(true);
      openExceptional();
    }
  }, [
    canChangeCommittee,
    openExceptional,
    pendingReplacement,
    pendingReplacementQuery.isLoading,
    replacementOpenedFromQueue,
    shouldOpenReplacement,
  ]);

  async function acceptAgreement() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await acceptThesisAgreement(thesis.id);
      setNotice(t("tfe.thesis.accepted"));
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function rejectDraft() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await rejectThesis(thesis.id);
      setRejected(true);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["tfe", "topics"] }),
        queryClient.invalidateQueries({ queryKey: ["tfe", "student-topics"] }),
        queryClient.invalidateQueries({ queryKey: tfeKeys.topicRequestsAll }),
      ]);
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  if (rejected) {
    return (
      <div className="page-stack">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("tfe.thesis.kicker")}</p>
              <h2>{t("tfe.thesis.rejectedTitle")}</h2>
            </div>
          </div>
          <p className="panel-note-copy">{t("tfe.thesis.rejectedBody")}</p>
          <div className="link-row">
            <Link className="button" to="/topics">
              {t("tfe.requests.backToTopics")}
            </Link>
          </div>
        </section>
      </div>
    );
  }

  if (thesisQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  if (thesisQuery.isError) {
    return <ProblemAlert error={thesisQuery.error} />;
  }
  if (!thesis) {
    return <p className="empty-state">{t("tfe.thesis.notFound")}</p>;
  }

  const noteKey = thesis.registrar_rejection
    ? undefined
    : THESIS_NOTES[thesis.visible_state];
  const backTarget = studentOwner
    ? {
        href: `/theses/${thesis.id}/workspace`,
        labelKey: "tfe.thesis.backMyThesis" as const,
      }
    : overviewOrigin
      ? {
          href: overviewHref(overviewOrigin),
          labelKey: "tfe.thesis.backOverview" as const,
        }
      : cameFromCommitteeDefence
        ? {
            href: "/committee-defence",
            labelKey: "tfe.thesis.backCommitteeDefence" as const,
          }
        : cameFromAssigned
        ? { href: "/topics?tab=assigned", labelKey: "tfe.thesis.backAssigned" as const }
        : cameFromRegistrar
          ? { href: "/registrar", labelKey: "tfe.thesis.backRegistrar" as const }
          : cameFromCommitteeReview
            ? {
                href: "/committee-review",
                labelKey: "tfe.thesis.backCommitteeReview" as const,
              }
            : cameFromCommitteeReplacements
              ? {
                  href: "/committee-replacements",
                  labelKey: "tfe.thesis.backCommitteeReplacements" as const,
                }
              : cameFromCommittees
                ? {
                    href: "/committees",
                    labelKey: "tfe.thesis.backCommittees" as const,
                  }
                : cameFromCommittee
                  ? {
                      href: "/my-defence",
                      labelKey: "tfe.thesis.backCommitteeService" as const,
                    }
                  : isTeacher
                    ? { href: "/theses-in-progress", labelKey: "tfe.thesis.backMyTheses" as const }
                    : isStaff
                      ? { href: "/overview", labelKey: "tfe.thesis.backOverview" as const }
                      : { href: "/requests", labelKey: "tfe.thesis.back" as const };

  return (
    <div className="page-stack thesis-detail">
      <section className="panel thesis-state-card" aria-labelledby="thesis-state-title">
        <p className="panel-kicker" id="thesis-state-title">
          {t("tfe.thesis.stateTitle")}
        </p>
        <div className="thesis-state-main">
          <StatusBadge
            status={thesis.visible_state}
            label={t(VISIBLE_STATE_KEYS[thesis.visible_state])}
          />
          <Link
            className="button button-small button-secondary"
            to={backTarget.href}
          >
            {t(backTarget.labelKey)}
          </Link>
        </div>
        {noteKey ? <p className="panel-note-copy">{t(noteKey)}</p> : null}
        {error ? <ProblemAlert error={error} message={t("tfe.thesis.actionFailed")} /> : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {studentCanAccept || studentCanReject ? (
          <div className="link-row">
            {studentCanAccept ? (
              <button
                className="button"
                type="button"
                disabled={busy}
                onClick={() => void acceptAgreement()}
              >
                {busy ? t("common.working") : t("tfe.thesis.accept")}
              </button>
            ) : null}
            {studentCanReject ? (
              <button
                className="button button-danger"
                type="button"
                disabled={busy}
                onClick={() => setConfirmingReject(true)}
              >
                {t("tfe.thesis.reject")}
              </button>
            ) : null}
          </div>
        ) : null}
        {exceptionalVersionId ? (
          <div className="link-row">
            <Link
              className="button button-secondary"
              to={withOverviewReturn(
                `/submission-versions/${exceptionalVersionId}/exceptional-approval`,
              )}
            >
              {t("p35.exceptional.action")}
            </Link>
          </div>
        ) : null}
        {oversightDossierAttempt ? (
          <div className="link-row">
            <Link
              className="button button-secondary"
              to={withOverviewReturn(
                `/my-defence/dossier/${oversightDossierAttempt.id}?thesisId=${thesis.id}`,
              )}
              aria-label={t("p35.dossier.actionFor", {
                title: thesis.title,
              })}
            >
              {t("p35.dossier.action")}
            </Link>
          </div>
        ) : null}
        {confirmingReject ? (
          <ConfirmDialog
            title={t("tfe.thesis.confirmRejectTitle")}
            description={t("tfe.thesis.confirmRejectBody", { title: thesis.title })}
            confirmLabel={t("tfe.thesis.reject")}
            busy={busy}
            onCancel={() => setConfirmingReject(false)}
            onConfirm={() => {
              void rejectDraft().finally(() => setConfirmingReject(false));
            }}
          />
        ) : null}
      </section>

      {isCoAdvisor && latestAttempt ? (
        <SubmissionPanel
          readOnly
          enabled={Boolean(latestAttempt)}
          attempt={{
            id: latestAttempt.id,
            status: latestAttempt.status,
            call_code: latestAttempt.call_code,
            call_name: latestAttempt.call_name,
          }}
        />
      ) : null}

      {(isOperationalSubmissionReader || isVice) && latestAttempt ? (
        <section className="panel oversight-submission-panel" aria-labelledby="oversight-submission-title">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.oversight.submissionKicker")}</p>
              <h2 id="oversight-submission-title">{t("p35.oversight.submissionTitle")}</h2>
              <p className="panel-note-copy">{t("p35.oversight.submissionDescription")}</p>
            </div>
          </div>
          {submissionStatusQuery.isError ? (
            <ProblemAlert
              error={submissionStatusQuery.error as Error}
              message={t("p35.oversight.loadFailed")}
            />
          ) : submissionStatusQuery.isPending ? (
            <p className="loading-line" role="status">{t("common.loading")}</p>
          ) : currentSubmission ? (
            <dl className="facts-tight">
              <div>
                <dt>{t("p35.oversight.latestAttempt")}</dt>
                <dd>
                  {latestAttempt.call_code} · {t(statusKey(latestAttempt.status))}
                </dd>
              </div>
              <div>
                <dt>{t("p35.common.status")}</dt>
                <dd>
                  {currentSubmission.status === "LOCKED"
                    ? t("p35.submission.status.LOCKED")
                    : t("p35.submission.status.OPEN")}
                </dd>
              </div>
              <div>
                <dt>{t("p35.oversight.activeVersion")}</dt>
                <dd>
                  {currentSubmission.active_version
                    ? `v${currentSubmission.active_version.version_number}`
                    : t("p35.oversight.noVersion")}
                </dd>
              </div>
              {currentSubmission.locked_at ? (
                <div>
                  <dt>{t("p35.oversight.locked")}</dt>
                  <dd>{formatSchoolDateTime(currentSubmission.locked_at, locale)}</dd>
                </div>
              ) : null}
            </dl>
          ) : (
            <p className="panel-note-copy">{t("p35.oversight.noSubmission")}</p>
          )}
          {currentSubmission?.active_version && canReadAccessLog ? (
            <div className="link-row">
              <Link
                className="button button-secondary button-small"
                to={withOverviewReturn(
                  `/submission-versions/${currentSubmission.active_version.id}/access-log?thesisId=${thesis.id}`,
                )}
                aria-label={t("p35.oversight.accessLogFor", {
                  version: currentSubmission.active_version.version_number,
                })}
              >
                {t("p35.oversight.openAccessLog")}
              </Link>
            </div>
          ) : null}
        </section>
      ) : null}

      {isStaff ? (
        <RegistrarActionsPanel thesisId={thesis.id} enabled={isStaff} />
      ) : null}

      <ThesisWorkPanel thesis={thesis} titleId="thesis-work-title" />
      <ThesisFactsPanel
        thesis={thesis}
        titleId="thesis-facts-title"
        showStudentEmail={!studentOwner}
      />

      {canChangeCommittee ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">
                {t("p27.committees.replacementKicker")}
              </p>
              <h2>{t("p27.committees.replacementTitle")}</h2>
              <p className="panel-note-copy">
                {t("p27.committees.replacementDescription")}
              </p>
            </div>
          </div>
          {pendingReplacement ? (
            <p className="panel-note-copy">
              {t("p27.committees.replacementAlreadyPending")}{" "}
              <Link
                to={`/committee-replacements?replacement=${pendingReplacement.id}`}
              >
                {t("p27.committees.openReplacementQueue")}
              </Link>
            </p>
          ) : (
            <div className="link-row">
              <button
                className="button button-secondary"
                type="button"
                onClick={openExceptional}
              >
                {t("p27.committees.exceptionalReplacement")}
              </button>
            </div>
          )}
          {exceptionalPending ? (
            <ReplacementStatusNotice
              diagnostics={exceptionalPending.diagnostics}
              mode={exceptionalPending.mode}
              audience="creator"
            >
              <p>
                <Link
                  to={`/committee-replacements?replacement=${exceptionalPending.id}`}
                >
                  {t("p27.committees.openReplacementQueue")}
                </Link>
              </p>
            </ReplacementStatusNotice>
          ) : null}
        </section>
      ) : null}

      <ThesisStampsPanel thesis={thesis} titleId="thesis-stamps-title" />

      {exceptionalOpen ? (
        <Drawer
          titleId="exceptional-replacement-title"
          title={t("p27.committees.exceptionalTitle")}
          description={t("p27.committees.exceptionalDescription")}
          onClose={() => setExceptionalOpen(false)}
          onSubmit={(event) => {
            event.preventDefault();
            if (!replacementReason.trim()) {
              setError(new Error(t("p27.scheduling.reasonRequired")));
              return;
            }
            setError(null);
            exceptionalMutation.mutate();
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setExceptionalOpen(false)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button"
                type="submit"
                disabled={exceptionalMutation.isPending}
              >
                {exceptionalMutation.isPending
                  ? t("common.saving")
                  : t("p27.committees.exceptionalSubmit")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {thesis.title} · {thesis.committee?.status}
          </p>
          <label>
            {t("p27.review.scope")}
            <select
              value={replacementScope}
              onChange={(event) => {
                setReplacementScope(event.target.value as ReplacementScope);
                setRequestedTeacherId("");
              }}
            >
              <option value="SINGLE_MEMBER">
                {t("p27.review.scopeSingle")}
              </option>
              <option value="FULL_COMMITTEE">
                {t("p27.review.scopeFull")}
              </option>
            </select>
          </label>
          {replacementScope === "SINGLE_MEMBER" ? (
            <label>
              {t("p27.committees.replacedMember")}
              <select
                value={replacementMemberId}
                onChange={(event) => {
                  setReplacementMemberId(event.target.value);
                  setRequestedTeacherId("");
                }}
                required
              >
                {(thesis.committee?.members ?? []).map((member) => (
                  <option key={member.member_id} value={member.member_id}>
                    {member.display_name} ·{" "}
                    {t(`p27.committeeRole.${member.role}`)}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          {replacementScope === "SINGLE_MEMBER" ? (
            <>
              <label>
                {t("p27.committees.requestedTeacher")}
                <select
                  value={requestedTeacherId}
                  onChange={(event) =>
                    setRequestedTeacherId(event.target.value)
                  }
                >
                  <option value="">
                    {t("p27.committees.noRequestedTeacher")}
                  </option>
                  {replacementCandidates.map((candidate) => (
                    <option
                      key={candidate.teacher_id}
                      value={candidate.teacher_id}
                    >
                      {candidate.display_name} · {candidate.email}
                    </option>
                  ))}
                </select>
                <span className="field-help">
                  {t("p27.committees.candidatesHelp")}
                </span>
              </label>
              {replacementCandidatesQuery.error ? (
                <ProblemAlert
                  error={replacementCandidatesQuery.error as Error}
                  message={t("p27.committees.candidatesLoadFailed")}
                />
              ) : null}
              {replacementCandidatesQuery.isSuccess &&
              replacementCandidates.length === 0 ? (
                <p className="panel-note-copy">
                  {t("p27.committees.noReplacementCandidates")}
                </p>
              ) : null}
            </>
          ) : null}
          {thesis.defence ? (
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={allowMovable}
                onChange={(event) => setAllowMovable(event.target.checked)}
              />
              <span>{t("p27.committees.allowMovable")}</span>
            </label>
          ) : null}
          <label>
            {t("p27.committees.exceptionalReason")}
            <textarea
              value={replacementReason}
              onChange={(event) => setReplacementReason(event.target.value)}
              required
            />
          </label>
          <ActionFeedback
            error={error}
            errorMessage={t("p27.committees.exceptionalFailed")}
          />
        </Drawer>
      ) : null}
    </div>
  );
}
