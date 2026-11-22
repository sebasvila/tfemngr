import type { components } from "../../api/schema";
import { useI18n } from "../../i18n";
import { REGISTRAR_REASON_KEYS } from "../../i18n/labels";
import { formatClock, formatSchoolDate, formatSchoolDateTime } from "../../i18n/format";
import type { TranslationKey } from "../../i18n";

type Thesis = components["schemas"]["ThesisRead"];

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

const STAMP_DOT: Record<StampTone, string> = {
  done: "✓",
  waiting: "•",
  absent: "–",
  failed: "!",
};

/**
 * The registration stamps in their real order: request, approval, student
 * acceptance, inscription, then the later phases. A step is *not reached*
 * until its prerequisite exists; it is never shown as pending early.
 */
export function ThesisStampList({ thesis }: { thesis: Thesis }) {
  const { t, locale } = useI18n();
  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const agreement = thesis.agreement;
  const approverAccepted = Boolean(agreement?.approver_accepted_at);
  const studentAccepted = Boolean(agreement?.student_accepted_at);
  const agreementComplete = approverAccepted && studentAccepted;
  const submissionRecorded =
    thesis.enrolment?.status === "UNDER_REVIEW" ||
    thesis.enrolment?.status === "APPROVED_FOR_DEFENCE" ||
    thesis.enrolment?.status === "DEFENDED";
  const pending = t("tfe.thesis.stampPending");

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
    thesis.enrolment
      ? {
          key: "enrolment",
          titleKey: "tfe.thesis.stampEnrolment",
          noteKey: "tfe.thesis.stampEnrolmentNote",
          noteVars: {
            date: formatDate(thesis.enrolment.enrolment_confirmed_at) ?? "",
            call: thesis.enrolment.call_code,
          },
          when: formatDate(thesis.enrolment.enrolment_confirmed_at),
          tone: "done",
        }
      : {
          key: "enrolment",
          titleKey: "tfe.thesis.stampEnrolment",
          noteKey: "tfe.thesis.stampLaterPhase",
          when: null,
          tone: "absent",
        },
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
    thesis.defence
      ? {
          key: "defence",
          titleKey: "tfe.thesis.stampDefence",
          noteKey: "tfe.thesis.stampDefenceNote",
          noteVars: {
            date: formatSchoolDate(thesis.defence.slot_date, locale),
            start: formatClock(thesis.defence.start_time),
            end: formatClock(thesis.defence.end_time),
            room: thesis.defence.room_name,
          },
          when: formatDate(thesis.defence.confirmed_at),
          tone: "done",
        }
      : {
          key: "defence",
          titleKey: "tfe.thesis.stampDefence",
          noteKey: "tfe.thesis.stampDefenceWaiting",
          when: null,
          tone: "absent",
        },
    submissionRecorded
      ? {
          key: "submission",
          titleKey: "tfe.thesis.stampSubmission",
          noteKey: "tfe.thesis.stampSubmissionRecorded",
          when: t("tfe.thesis.stampRecorded"),
          tone: "done",
        }
      : {
          key: "submission",
          titleKey: "tfe.thesis.stampSubmission",
          noteKey: "tfe.thesis.stampLaterPhase",
          when: null,
          tone: "absent",
        },
  ];

  return (
    <ul className="stamp-list">
      {stamps.map((stamp) => (
        <li className="stamp" key={stamp.key}>
          <span className={`stamp-dot stamp-dot-${stamp.tone}`} aria-hidden="true">
            {STAMP_DOT[stamp.tone]}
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
