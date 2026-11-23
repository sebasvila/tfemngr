import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import {
  acceptThesisAgreement,
  rejectThesis,
} from "../../features/tfe/api";
import { tfeKeys } from "../../features/tfe/queryKeys";
import { useThesis } from "../../features/tfe/queries";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { VISIBLE_STATE_KEYS } from "../../i18n/labels";
import {
  ThesisFactsPanel,
  ThesisStampsPanel,
  ThesisWorkPanel,
} from "./ThesisPanels";

type Thesis = components["schemas"]["ThesisRead"];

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
  const { t } = useI18n();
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
  const cameFromAssigned = searchParams.get("from") === "assigned";
  const cameFromRegistrar = searchParams.get("from") === "registrar";
  const cameFromOverview = searchParams.get("from") === "overview";
  const cameFromCommittee = searchParams.get("from") === "committee";
  const studentCanAccept = Boolean(
    thesis &&
      thesis.status === "DRAFT" &&
      studentOwner &&
      !thesis.agreement?.student_accepted_at,
  );
  const studentCanReject = studentCanAccept;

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
    : cameFromOverview
      ? { href: "/overview", labelKey: "tfe.thesis.backOverview" as const }
      : cameFromAssigned
        ? { href: "/topics?tab=assigned", labelKey: "tfe.thesis.backAssigned" as const }
        : cameFromRegistrar
          ? { href: "/registrar", labelKey: "tfe.thesis.backRegistrar" as const }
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

      <ThesisWorkPanel thesis={thesis} titleId="thesis-work-title" />
      <ThesisFactsPanel
        thesis={thesis}
        titleId="thesis-facts-title"
        showStudentEmail={!studentOwner}
      />
      <ThesisStampsPanel thesis={thesis} titleId="thesis-stamps-title" />
    </div>
  );
}
