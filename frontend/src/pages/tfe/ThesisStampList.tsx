import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { Icon } from "../../components/Icon";
import type { IconName } from "../../components/iconRegistry";
import { useI18n } from "../../i18n";
import { REGISTRAR_REASON_KEYS } from "../../i18n/labels";
import type { TranslationKey } from "../../i18n";
import {
  formatClock,
  formatSchoolDate,
  formatSchoolDateTime,
} from "../../i18n/format";
import {
  currentAttempt,
  latestAppointment,
  type ThesisAttemptHistory,
} from "./thesisHistory";

type Thesis = components["schemas"]["ThesisRead"];
type Attempt = ThesisAttemptHistory;

type StampTone = "done" | "waiting" | "absent" | "failed";

type Stamp = {
  key: string;
  titleKey: TranslationKey;
  titleVars?: Record<string, string>;
  noteKey: TranslationKey;
  noteVars?: Record<string, string>;
  when: string | null;
  tone: StampTone;
};

const STAMP_ICONS: Record<StampTone, IconName> = {
  done: "check",
  waiting: "dot",
  absent: "minus",
  failed: "alert",
};

function attemptTitleKey(
  attempt: Attempt,
  ordinaryKey: TranslationKey,
  additionalKey: TranslationKey,
): TranslationKey {
  return attempt.call_kind === "ADDITIONAL" ? additionalKey : ordinaryKey;
}

function cleanReason(value: string | null | undefined, fallback: string): string {
  return (value ?? fallback).replace(/[.!?]+$/, "");
}

/**
 * The registration stamps in display order: request, advisor/tutor
 * acceptance, student acceptance, Registrar inscription, per-call enrolment,
 * committee, per-call defence appointments, submission, and per-call
 * approval-for-defence history.
 */
export function ThesisStampList({ thesis }: { thesis: Thesis }) {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const canSeeFullReason =
    session?.user.roles.some((role) => role !== "STUDENT") ?? false;
  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const agreement = thesis.agreement;
  const approverAccepted = Boolean(agreement?.approver_accepted_at);
  const studentAccepted = Boolean(agreement?.student_accepted_at);
  const agreementComplete = approverAccepted && studentAccepted;
  const pending = t("tfe.thesis.stampPending");
  const attempts = thesis.attempts ?? [];
  const submissionAttempt = currentAttempt(
    attempts,
    thesis.enrolment?.attempt_id,
  );
  const submissionRecorded =
    submissionAttempt?.status === "UNDER_REVIEW" ||
    submissionAttempt?.status === "APPROVED_FOR_DEFENCE" ||
    submissionAttempt?.status === "DEFENDED";
  const ordinaryAttempt = attempts.find(
    (attempt) => attempt.call_kind === "ORDINARY",
  );
  const additionalAttempt = attempts.find(
    (attempt) => attempt.call_kind === "ADDITIONAL",
  );
  const additionalEligible = Boolean(
    ordinaryAttempt?.additional_call_eligible_at,
  );
  const showAdditional = Boolean(additionalAttempt || additionalEligible);

  const enrolmentStamp = (attempt: Attempt): Stamp => {
    const titleKey = attemptTitleKey(
      attempt,
      "tfe.thesis.stampEnrolmentOrdinary",
      "tfe.thesis.stampEnrolmentAdditional",
    );
    const when = formatDate(attempt.enrolment_confirmed_at);
    if (attempt.status === "CANCELLED") {
      return {
        key: `enrolment-${attempt.id}`,
        titleKey,
        noteKey: canSeeFullReason
          ? "tfe.thesis.stampEnrolmentCancelled"
          : "tfe.thesis.stampEnrolmentCancelledStudent",
        noteVars: canSeeFullReason
          ? {
              reason: cleanReason(
                attempt.cancellation_reason,
                t("status.CANCELLED"),
              ),
            }
          : undefined,
        when,
        tone: "failed",
      };
    }
    if (attempt.status === "EXPIRED") {
      return {
        key: `enrolment-${attempt.id}`,
        titleKey,
        noteKey: "tfe.thesis.stampEnrolmentExpired",
        when,
        tone: "failed",
      };
    }
    return {
      key: `enrolment-${attempt.id}`,
      titleKey,
      noteKey: "tfe.thesis.stampEnrolmentNote",
      noteVars: { date: when ?? "", call: attempt.call_code },
      when,
      tone: "done",
    };
  };

  const ordinaryEnrolment: Stamp = ordinaryAttempt
    ? enrolmentStamp(ordinaryAttempt)
    : {
        key: "enrolment-ordinary-missing",
        titleKey: "tfe.thesis.stampEnrolmentOrdinary",
        noteKey: "tfe.thesis.stampLaterPhase",
        when: null,
        tone: "absent",
      };

  const additionalEnrolment: Stamp | null = additionalAttempt
    ? enrolmentStamp(additionalAttempt)
    : additionalEligible
      ? {
          key: "enrolment-additional-pending",
          titleKey: "tfe.thesis.stampEnrolmentAdditional",
          noteKey: "tfe.thesis.stampEnrolmentAwaitingAdditional",
          when: pending,
          tone: "waiting",
        }
      : null;

  const defenceStamp = (attempt: Attempt): Stamp => {
    const titleKey = attemptTitleKey(
      attempt,
      "tfe.thesis.stampDefenceOrdinary",
      "tfe.thesis.stampDefenceAdditional",
    );
    const appointment = latestAppointment(attempt);
    if (!appointment) {
      return {
        key: `defence-${attempt.id}`,
        titleKey,
        noteKey: "tfe.progress.notScheduled",
        when: null,
        tone: "absent",
      };
    }
    if (appointment.state === "CANCELLED") {
      return {
        key: `defence-${attempt.id}`,
        titleKey,
        noteKey: canSeeFullReason
          ? "tfe.thesis.stampDefenceCancelled"
          : "tfe.thesis.stampDefenceCancelledStudent",
        noteVars: canSeeFullReason
          ? {
              reason: cleanReason(
                appointment.cancel_reason,
                t("status.CANCELLED"),
              ),
            }
          : undefined,
        when: formatDate(appointment.cancelled_at ?? appointment.confirmed_at),
        tone: "failed",
      };
    }
    if (appointment.state === "SUPERSEDED") {
      return {
        key: `defence-${attempt.id}`,
        titleKey,
        noteKey: "tfe.thesis.stampDefenceSuperseded",
        when: formatDate(appointment.confirmed_at),
        tone: "absent",
      };
    }
    return {
      key: `defence-${attempt.id}`,
      titleKey,
      noteKey: "tfe.thesis.stampDefenceNote",
      noteVars: {
        date: formatSchoolDate(appointment.slot_date, locale),
        start: formatClock(appointment.start_time),
        end: formatClock(appointment.end_time),
        room: appointment.room_name,
      },
      when: formatDate(appointment.confirmed_at),
      tone: appointment.state === "PROVISIONAL" ? "waiting" : "done",
    };
  };

  const ordinaryDefence: Stamp = ordinaryAttempt
    ? defenceStamp(ordinaryAttempt)
    : {
        key: "defence-ordinary-missing",
        titleKey: "tfe.thesis.stampDefenceOrdinary",
        noteKey: "tfe.progress.notScheduled",
        when: null,
        tone: "absent",
      };

  const additionalDefence: Stamp | null = showAdditional
    ? additionalAttempt
      ? defenceStamp(additionalAttempt)
      : {
          key: "defence-additional-missing",
          titleKey: "tfe.thesis.stampDefenceAdditional",
          noteKey: "tfe.progress.notScheduled",
          when: null,
          tone: "absent",
        }
    : null;

  const approvalForDefenceStamp = (attempt: Attempt): Stamp => {
    const approved =
      Boolean(attempt.approved_at) ||
      attempt.status === "APPROVED_FOR_DEFENCE" ||
      attempt.status === "DEFENDED" ||
      attempt.status === "CLOSED";
    if (approved) {
      return {
        key: `approval-for-defence-${attempt.id}`,
        titleKey: "tfe.thesis.stampApprovalForDefence",
        noteKey: "tfe.thesis.stampApprovalForDefenceNote",
        noteVars: { call: attempt.call_code },
        when:
          formatDate(attempt.approved_at) ?? t("tfe.thesis.stampRecorded"),
        tone: "done",
      };
    }
    if (attempt.status === "UNDER_REVIEW") {
      return {
        key: `approval-for-defence-${attempt.id}`,
        titleKey: "tfe.thesis.stampApprovalForDefence",
        noteKey: "tfe.thesis.stampApprovalForDefenceWaiting",
        when: pending,
        tone: "waiting",
      };
    }
    return {
      key: `approval-for-defence-${attempt.id}`,
      titleKey: "tfe.thesis.stampApprovalForDefence",
      noteKey: "tfe.thesis.stampLaterPhase",
      when: null,
      tone: "absent",
    };
  };

  const ordinaryApprovalForDefence: Stamp = ordinaryAttempt
    ? approvalForDefenceStamp(ordinaryAttempt)
    : {
        key: "approval-for-defence-ordinary-missing",
        titleKey: "tfe.thesis.stampApprovalForDefence",
        noteKey: "tfe.thesis.stampLaterPhase",
        when: null,
        tone: "absent",
      };

  const additionalApprovalForDefence: Stamp | null = showAdditional
    ? additionalAttempt
      ? approvalForDefenceStamp(additionalAttempt)
      : {
          key: "approval-for-defence-additional-missing",
          titleKey: "tfe.thesis.stampApprovalForDefence",
          noteKey: "tfe.thesis.stampLaterPhase",
          when: null,
          tone: "absent",
        }
    : null;

  const stamps: Stamp[] = [
    {
      key: "request",
      titleKey: "tfe.thesis.stampRequest",
      noteKey: "tfe.thesis.stampRequestNote",
      when: formatDate(thesis.created_at),
      tone: "done",
    },
    approverAccepted
      ? {
          key: "approval",
          titleKey: "tfe.thesis.stampApproval",
          noteKey: "tfe.thesis.stampApprovalNote",
          when: formatDate(agreement?.approver_accepted_at),
          tone: "done",
        }
      : {
          key: "approval",
          titleKey: "tfe.thesis.stampApproval",
          noteKey: "tfe.thesis.stampApprovalWaiting",
          when: pending,
          tone: "waiting",
        },
    !approverAccepted
      ? {
          key: "student",
          titleKey: "tfe.thesis.stampStudent",
          noteKey: "tfe.thesis.stampStudentBlocked",
          when: null,
          tone: "absent",
        }
      : studentAccepted
        ? {
            key: "student",
            titleKey: "tfe.thesis.stampStudent",
            noteKey: "tfe.thesis.stampStudentNote",
            when: formatDate(agreement?.student_accepted_at),
            tone: "done",
          }
        : {
            key: "student",
            titleKey: "tfe.thesis.stampStudent",
            noteKey: "tfe.thesis.stampStudentWaiting",
            when: pending,
            tone: "waiting",
          },
    thesis.registrar_rejection
      ? {
          key: "registrar",
          titleKey: "tfe.thesis.stampRegistrarRejected",
          noteKey: "tfe.thesis.stampRegistrarRejectedNote",
          noteVars: {
            reason: t(
              REGISTRAR_REASON_KEYS[thesis.registrar_rejection.reason],
            ),
          },
          when: formatDate(thesis.registrar_rejection.rejected_at),
          tone: "failed",
        }
      : !agreementComplete
        ? {
            key: "registrar",
            titleKey: "tfe.thesis.stampRegistrar",
            noteKey: "tfe.thesis.stampBlocked",
            when: null,
            tone: "absent",
          }
        : thesis.registrar_confirmed_at
          ? {
              key: "registrar",
              titleKey: "tfe.thesis.stampRegistrar",
              noteKey: "tfe.thesis.stampRegistrarNote",
              noteVars: { reference: thesis.registrar_reference ?? "" },
              when: formatDate(thesis.registrar_confirmed_at),
              tone: "done",
            }
          : {
              key: "registrar",
              titleKey: "tfe.thesis.stampRegistrar",
              noteKey: "tfe.thesis.stampRegistrarWaiting",
              when: pending,
              tone: "waiting",
            },
    ordinaryEnrolment,
    ...(additionalEnrolment ? [additionalEnrolment] : []),
    thesis.committee
      ? {
          key: "committee",
          titleKey: "tfe.thesis.stampCommittee",
          noteKey: "tfe.thesis.stampCommitteeNote",
          noteVars: { count: String(thesis.committee.members.length) },
          when: formatDate(thesis.committee.created_at),
          tone: "done",
        }
      : {
          key: "committee",
          titleKey: "tfe.thesis.stampCommittee",
          noteKey: "tfe.thesis.stampCommitteeWaiting",
          when: null,
          tone: "absent",
        },
    ordinaryDefence,
    ...(additionalDefence ? [additionalDefence] : []),
    submissionRecorded
      ? {
          key: "submission",
          titleKey: "tfe.thesis.stampSubmission",
          noteKey: "tfe.thesis.stampSubmissionRecorded",
          when:
            formatDate(submissionAttempt?.submitted_at) ??
            t("tfe.thesis.stampRecorded"),
          tone: "done",
        }
      : {
          key: "submission",
          titleKey: "tfe.thesis.stampSubmission",
          noteKey: "tfe.thesis.stampLaterPhase",
          when: null,
          tone: "absent",
        },
    ordinaryApprovalForDefence,
    ...(additionalApprovalForDefence ? [additionalApprovalForDefence] : []),
  ];

  return (
    <ul className="stamp-list">
      {stamps.map((stamp) => (
        <li className="stamp" key={stamp.key}>
          <span className={`stamp-dot stamp-dot-${stamp.tone}`} aria-hidden="true">
            <Icon name={STAMP_ICONS[stamp.tone]} size="xs" />
          </span>
          <span>
            <span className="stamp-title">{t(stamp.titleKey, stamp.titleVars)}</span>
            <span className="stamp-note">{t(stamp.noteKey, stamp.noteVars)}</span>
          </span>
          <span className={`stamp-when${stamp.tone === "waiting" ? " is-pending" : ""}`}>
            {stamp.when ?? t("tfe.thesis.stampNotReached")}
          </span>
        </li>
      ))}
    </ul>
  );
}
