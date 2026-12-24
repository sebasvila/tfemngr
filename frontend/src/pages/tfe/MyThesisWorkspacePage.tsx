import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { ActionFeedback } from "../../components/ActionFeedback";
import { Icon } from "../../components/Icon";
import type { IconName } from "../../components/iconRegistry";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { Tabs } from "../../components/Tabs";
import { tabPanelProps } from "../../components/tabIds";
import {
  acceptThesisAgreement,
  rejectThesis,
} from "../../features/tfe/api";
import { getMyTermCalendar } from "../../features/scheduling/api";
import { useThesis } from "../../features/tfe/queries";
import {
  ThesisFactsPanel,
  ThesisStampsPanel,
  ThesisWorkPanel,
} from "./ThesisPanels";
import { orderedSupervisors } from "./thesisSupervisors";
import { ProblemAlert } from "../../components/ProblemAlert";
import { isStudent, useAuth } from "../../auth/session";
import { SubmissionPanel } from "./SubmissionPanel";
import { LocalizedError } from "../../errors";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { useI18n } from "../../i18n";
import { SUPERVISOR_KEYS } from "../../i18n/labels";
import {
  formatClock,
  formatSchoolDate,
  intlLocale,
  SCHOOL_TIMEZONE,
} from "../../i18n/format";
import type { TranslationKey } from "../../i18n";
import {
  attemptForCall,
  currentAttempt,
  latestAppointment,
  type ThesisAttemptHistory,
  type ThesisCallKind,
} from "./thesisHistory";

type Thesis = components["schemas"]["ThesisRead"];
type Calendar = components["schemas"]["StudentTermCalendarRead"];
type CalendarCall = components["schemas"]["StudentTermCalendarCallRead"];

type NextAction = {
  titleKey: TranslationKey;
  reasonKey: TranslationKey;
  reasonVars?: Record<string, string>;
  noAction: boolean;
};

function ThesisDetailTab({ thesis }: { thesis: Thesis }) {
  return (
    <>
      <ThesisWorkPanel thesis={thesis} titleId="my-thesis-work-title" />
      <ThesisFactsPanel
        thesis={thesis}
        titleId="my-thesis-facts-title"
        showStudentEmail={false}
      />
      <ThesisStampsPanel thesis={thesis} titleId="my-thesis-stamps-title" />
    </>
  );
}

type StageKey =
  | "tfe.myThesis.stageRequest"
  | "tfe.myThesis.stageAgreement"
  | "tfe.myThesis.stageInscription"
  | "tfe.myThesis.stageEnrolment"
  | "tfe.myThesis.stageSubmission"
  | "tfe.myThesis.stageApproval"
  | "tfe.myThesis.stageDefence";

type StageState = "done" | "current" | "scheduled" | "future" | "failed";

type ProcessStage = {
  key: StageKey;
  state: StageState;
  date: string | null;
};

type ProcessTrackProps = {
  stages: ProcessStage[];
  className?: string;
};

const STAGE_ICONS: Partial<Record<StageState, IconName>> = {
  done: "check",
  failed: "alert",
  current: "dot",
  scheduled: "dot",
};

function StageIcon({ state }: { state: StageState }) {
  const name = STAGE_ICONS[state];
  return name ? <Icon name={name} size="xs" /> : null;
}

function ProcessTrack({ stages, className = "" }: ProcessTrackProps) {
  const { t } = useI18n();
  return (
    <div className={`process-track ${className}`.trim()} role="list">
      {stages.map((stage) => (
        <div
          className={`stage${stage.state === "done" ? " is-done" : ""}${
            stage.state === "current" ? " is-current" : ""
          }${stage.state === "scheduled" ? " is-scheduled" : ""}${
            stage.state === "failed" ? " is-failed" : ""
          }`}
          key={stage.key}
          role="listitem"
          aria-current={stage.state === "current" ? "step" : undefined}
        >
          <span className="stage-dot" aria-hidden="true">
            <StageIcon state={stage.state} />
          </span>
          <span className="stage-title">{t(stage.key)}</span>
          <span className="stage-date">
            {stage.date ??
              (stage.state === "current" ? t("tfe.myThesis.pending") : "—")}
          </span>
        </div>
      ))}
    </div>
  );
}

function ProcessDesktop({
  commonStages,
  ordinaryStages,
  additionalStages,
}: {
  commonStages: ProcessStage[];
  ordinaryStages: ProcessStage[];
  additionalStages: ProcessStage[] | null;
}) {
  const { t } = useI18n();
  return (
    <div className="process process-desktop" aria-label={t("tfe.myThesis.processTitle")}>
      <div className="process-canvas">
        <ProcessTrack
          stages={[...commonStages, ...ordinaryStages]}
          className="process-track-main"
        />
        {additionalStages ? (
          <>
            <div className="process-fork" aria-hidden="true" />
            <ProcessTrack
              stages={additionalStages}
              className="process-track-additional"
            />
          </>
        ) : null}
      </div>
    </div>
  );
}

function ProcessMobileStage({ stage }: { stage: ProcessStage }) {
  const { t } = useI18n();
  return (
    <div
      className={`process-mobile-stage is-${stage.state}`}
      role="listitem"
      aria-current={stage.state === "current" ? "step" : undefined}
    >
      <span className="process-mobile-rail" aria-hidden="true" />
      <span className="process-mobile-dot" aria-hidden="true">
        <StageIcon state={stage.state} />
      </span>
      <span className="process-mobile-copy">
        <strong>{t(stage.key)}</strong>
        <small>
          {stage.date ??
            (stage.state === "current" ? t("tfe.myThesis.pending") : "—")}
        </small>
      </span>
    </div>
  );
}

function ProcessMobile({
  commonStages,
  ordinaryStages,
  additionalStages,
}: {
  commonStages: ProcessStage[];
  ordinaryStages: ProcessStage[];
  additionalStages: ProcessStage[] | null;
}) {
  const { t } = useI18n();
  if (!additionalStages) {
    return (
      <div className="process-mobile" aria-label={t("tfe.myThesis.processTitle")}>
        <div className="process-mobile-track" role="list">
          {[...commonStages, ...ordinaryStages].map((stage) => (
            <ProcessMobileStage stage={stage} key={stage.key} />
          ))}
        </div>
      </div>
    );
  }
  return (
    <div
      className="process-mobile has-fork"
      aria-label={t("tfe.myThesis.processTitle")}
    >
      <div className="process-mobile-common" role="list">
        {commonStages.map((stage) => (
          <ProcessMobileStage stage={stage} key={stage.key} />
        ))}
      </div>
      <div className="process-mobile-fork-label">
        {t("tfe.myThesis.forkNotApproved")}
      </div>
      <div className="process-mobile-branches">
        <div className="process-mobile-branch is-failed" role="list">
          {ordinaryStages.map((stage) => (
            <ProcessMobileStage stage={stage} key={stage.key} />
          ))}
        </div>
        <div className="process-mobile-branch is-additional" role="list">
          {additionalStages.map((stage) => (
            <ProcessMobileStage stage={stage} key={stage.key} />
          ))}
        </div>
      </div>
    </div>
  );
}

const PROCESS_DESKTOP_MIN_WIDTH = 980;
// Approximate viewport fallback until ResizeObserver measures the process panel.
const PROCESS_NARROW_VIEWPORT = "(max-width: 1179px)";

function ProcessDiagram({
  commonStages,
  ordinaryStages,
  additionalStages,
}: {
  commonStages: ProcessStage[];
  ordinaryStages: ProcessStage[];
  additionalStages: ProcessStage[] | null;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewportNarrow = useMediaQuery(PROCESS_NARROW_VIEWPORT);
  const [narrow, setNarrow] = useState(viewportNarrow);

  useEffect(() => {
    setNarrow(viewportNarrow);
  }, [viewportNarrow]);

  useEffect(() => {
    const element = containerRef.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const update = () => {
      if (element.clientWidth > 0) {
        setNarrow(element.clientWidth < PROCESS_DESKTOP_MIN_WIDTH);
      }
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return (
    <div className="process-measure" ref={containerRef}>
      {narrow ? (
        <ProcessMobile
          commonStages={commonStages}
          ordinaryStages={ordinaryStages}
          additionalStages={additionalStages}
        />
      ) : (
        <ProcessDesktop
          commonStages={commonStages}
          ordinaryStages={ordinaryStages}
          additionalStages={additionalStages}
        />
      )}
    </div>
  );
}

export function MyThesisWorkspacePage() {
  const { thesisId = "" } = useParams();
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const studentReader = session ? isStudent(session.user) : false;
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = searchParams.get("tab") === "detail" ? "detail" : "state";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [confirmingReject, setConfirmingReject] = useState(false);

  const thesisQuery = useThesis(thesisId);
  const thesis = thesisQuery.data;
  const calendarQuery = useQuery({
    queryKey: ["tfe", "term-calendar", session?.user.id],
    queryFn: getMyTermCalendar,
    enabled: studentReader,
    refetchOnMount: "always",
  });
  const calendar: Calendar | undefined = calendarQuery.data;
  const currentCall: CalendarCall | undefined =
    calendar?.calls.find((call) => call.is_current) ?? calendar?.calls[0];

  const formatStageDate = (value: string | null | undefined) =>
    value
      ? new Intl.DateTimeFormat(intlLocale(locale), {
          day: "2-digit",
          month: "2-digit",
          year: "numeric",
          timeZone: SCHOOL_TIMEZONE,
        }).format(new Date(value))
      : null;
  const formatCalendarDate = (value: string | null | undefined) =>
    value
      ? new Intl.DateTimeFormat(intlLocale(locale), {
          dateStyle: "medium",
          timeZone: SCHOOL_TIMEZONE,
        }).format(new Date(value))
      : null;
  const formatDay = (value: string | null | undefined) =>
    value ? formatSchoolDate(value, locale) : null;

  async function acceptAgreement() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    try {
      await acceptThesisAgreement(thesis.id);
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
    try {
      await rejectThesis(thesis.id);
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
      navigate("/topics", { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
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

  const agreement = thesis.agreement;
  const studentCanAccept =
    thesis.status !== "PENDING_REGISTRAR_INSCRIPTION" &&
    thesis.status !== "INSCRIBED" &&
    !thesis.registrar_rejection &&
    !agreement?.student_accepted_at;
  const enrolment = thesis.enrolment;
  const attempts = thesis.attempts ?? [];
  const displayedAttempt = currentAttempt(attempts, enrolment?.attempt_id);
  const defence = thesis.defence;
  const inscriptionDone = Boolean(thesis.registrar_confirmed_at);
  const submissionRecorded =
    displayedAttempt?.status === "UNDER_REVIEW" ||
    displayedAttempt?.status === "APPROVED_FOR_DEFENCE" ||
    displayedAttempt?.status === "DEFENDED";
  const defenceCompleted = displayedAttempt?.status === "DEFENDED";
  const callLabel = currentCall
    ? `${currentCall.code} · ${currentCall.name}`
    : "";
  const calendarAction: NextAction | null = ((): NextAction | null => {
    if (!studentReader || !calendar || thesis.enrolment) return null;
    switch (calendar.next_action) {
      case "ENROL":
        return {
          titleKey: "tfe.myThesis.actionEnrolTitle",
          reasonKey: "tfe.myThesis.actionEnrolReason",
          reasonVars: { call: callLabel },
          noAction: false,
        };
      case "WAIT_FOR_ELIGIBILITY":
        return {
          titleKey: "tfe.myThesis.actionEligibilityTitle",
          reasonKey: "tfe.myThesis.actionEligibilityReason",
          reasonVars: { call: callLabel },
          noAction: true,
        };
      case "WAIT_FOR_WINDOW":
        return {
          titleKey: "tfe.myThesis.actionWindowTitle",
          reasonKey: "tfe.myThesis.actionWindowReason",
          reasonVars: {
            call: callLabel,
            date: formatCalendarDate(currentCall?.enrolment_opens_at) ?? "",
          },
          noAction: true,
        };
      case "ENROLLED":
        return {
          titleKey: "tfe.myThesis.actionEnrolledTitle",
          reasonKey: "tfe.myThesis.actionEnrolledReason",
          reasonVars: { call: callLabel },
          noAction: true,
        };
      case "CONTACT_REGISTRAR":
        return {
          titleKey: "tfe.myThesis.actionContactRegistrarTitle",
          reasonKey: "tfe.myThesis.actionContactRegistrarReason",
          noAction: false,
        };
      default:
        return null;
    }
  })();

  const currentAttemptForSubmission = displayedAttempt;
  const submissionCall = calendar?.calls.find(
    (call) => call.call_id === currentAttemptForSubmission?.call_id,
  );
  const ordinaryAttempt = attemptForCall(attempts, "ORDINARY");
  const additionalAttempt = attemptForCall(attempts, "ADDITIONAL");
  const additionalEligible = Boolean(
    ordinaryAttempt?.additional_call_eligible_at,
  );
  const showAdditionalCall = additionalEligible || Boolean(additionalAttempt);
  const ordinaryCall = calendar?.calls.find(
    (call) => call.kind === "ORDINARY",
  );
  const additionalCall = calendar?.calls.find(
    (call) => call.kind === "ADDITIONAL",
  );

  const isSubmitted = (attempt: ThesisAttemptHistory): boolean =>
    attempt.status === "UNDER_REVIEW" ||
    attempt.status === "APPROVED_FOR_DEFENCE" ||
    attempt.status === "DEFENDED";

  const isApproved = (attempt: ThesisAttemptHistory): boolean =>
    attempt.status === "APPROVED_FOR_DEFENCE" ||
    attempt.status === "DEFENDED";

  const isTerminal = (attempt: ThesisAttemptHistory): boolean =>
    attempt.status === "CANCELLED" ||
    attempt.status === "EXPIRED" ||
    attempt.status === "CLOSED";

  const callStages = (
    kind: ThesisCallKind,
    attempt: ThesisAttemptHistory | undefined,
    call: CalendarCall | undefined,
  ): ProcessStage[] => {
    const submitted = attempt ? isSubmitted(attempt) : false;
    const approved = attempt ? isApproved(attempt) : false;
    const approvalFailed = Boolean(
      attempt &&
        !approved &&
        (attempt.additional_call_eligible_at ||
          (isTerminal(attempt) && kind === "ORDINARY")),
    );
    const appointment = attempt ? latestAppointment(attempt) : null;
    const deadline = formatStageDate(call?.submission_deadline);
    const enrolmentState: StageState = attempt
      ? "done"
      : kind === "ADDITIONAL"
        ? "current"
        : inscriptionDone
          ? "current"
          : "future";
    const submissionState: StageState = !attempt
      ? "future"
      : submitted
        ? "done"
        : attempt.status === "ENROLLED" && !approvalFailed
          ? "current"
          : "failed";
    const approvalState: StageState = approved
      ? "done"
      : approvalFailed
        ? "failed"
        : attempt?.status === "UNDER_REVIEW"
          ? "current"
          : "future";
    const defenceState: StageState = attempt?.status === "DEFENDED"
      ? "done"
      : appointment?.state === "CANCELLED"
        ? "failed"
        : appointment?.state === "CONFIRMED" ||
            appointment?.state === "PROVISIONAL"
          ? "scheduled"
          : approved
            ? "current"
            : "future";

    return [
      {
        key: "tfe.myThesis.stageEnrolment",
        state: enrolmentState,
        date: formatStageDate(attempt?.enrolment_confirmed_at),
      },
      {
        key: "tfe.myThesis.stageSubmission",
        state: submissionState,
        date: submitted
          ? t("tfe.myThesis.stageSubmitted")
          : deadline
            ? t("tfe.myThesis.stageDeadline", { date: deadline })
            : null,
      },
      {
        key: "tfe.myThesis.stageApproval",
        state: approvalState,
        date: approved
          ? t("tfe.myThesis.stageApproved")
          : approvalFailed
            ? t("tfe.myThesis.stageNotApproved")
            : null,
      },
      {
        key: "tfe.myThesis.stageDefence",
        state: defenceState,
        date:
          appointment?.state === "CANCELLED"
            ? t("tfe.myThesis.stageCancelled")
            : appointment
              ? formatStageDate(appointment.slot_date)
              : null,
      },
    ];
  };

  const branchLabel = (
    kind: ThesisCallKind,
    attempt: ThesisAttemptHistory | undefined,
    call: CalendarCall | undefined,
  ): string => {
    const label = t(
      kind === "ADDITIONAL"
        ? "tfe.myThesis.branchAdditional"
        : "tfe.myThesis.branchOrdinary",
    );
    const code = call?.code ?? attempt?.call_code;
    return code ? t("tfe.myThesis.callHeading", { call: label, code }) : label;
  };

  const commonStages: ProcessStage[] = [
    {
      key: "tfe.myThesis.stageRequest",
      state: "done",
      date: formatStageDate(thesis.created_at),
    },
    {
      key: "tfe.myThesis.stageAgreement",
      state: agreement?.student_accepted_at ? "done" : "current",
      date: formatStageDate(agreement?.student_accepted_at),
    },
    {
      key: "tfe.myThesis.stageInscription",
      state: thesis.registrar_rejection
        ? "current"
        : inscriptionDone
          ? "done"
          : !agreement?.student_accepted_at
            ? "future"
            : "current",
      date: formatStageDate(
        thesis.registrar_confirmed_at ?? thesis.registrar_rejection?.rejected_at,
      ),
    },
  ];

  const ordinaryStages = callStages("ORDINARY", ordinaryAttempt, ordinaryCall);
  const additionalStages = showAdditionalCall
    ? callStages("ADDITIONAL", additionalAttempt, additionalCall)
    : null;

  const knownCalls = (calendar?.calls ?? []).filter(
    (call) =>
      call.kind === "ORDINARY" ||
      (showAdditionalCall && call.kind === "ADDITIONAL"),
  );

  const submissionAction: NextAction = {
    titleKey: "tfe.myThesis.actionSubmissionTitle",
    reasonKey: defence
      ? "tfe.myThesis.actionSubmissionDefenceReason"
      : "tfe.myThesis.actionSubmissionReason",
    reasonVars: defence
      ? {
          defenceDate: formatDay(defence.slot_date) ?? "",
          start: formatClock(defence.start_time),
          end: formatClock(defence.end_time),
          room: defence.room_name,
        }
      : undefined,
    noAction: false,
  };
  const reviewAction: NextAction | null =
    displayedAttempt?.status === "UNDER_REVIEW"
      ? {
          titleKey: "tfe.myThesis.actionReviewTitle",
          reasonKey: "tfe.myThesis.actionReviewReason",
          noAction: true,
        }
      : displayedAttempt?.status === "APPROVED_FOR_DEFENCE" && !defence
        ? {
            titleKey: "tfe.myThesis.actionAwaitingDefenceTitle",
            reasonKey: "tfe.myThesis.actionAwaitingDefenceReason",
            noAction: true,
          }
        : null;

  const nextAction: NextAction = thesis.registrar_rejection
    ? {
        titleKey: "tfe.myThesis.actionRejectedTitle",
        reasonKey: "tfe.myThesis.actionRejectedReason",
        noAction: false,
      }
    : studentCanAccept
      ? {
          titleKey: "tfe.myThesis.actionDraftTitle",
          reasonKey: "tfe.myThesis.actionDraftReason",
          noAction: false,
        }
      : thesis.status === "PENDING_REGISTRAR_INSCRIPTION"
        ? {
            titleKey: "tfe.myThesis.actionPendingTitle",
            reasonKey: "tfe.myThesis.actionPendingReason",
            noAction: true,
          }
        : !enrolment
          ? (calendarAction ?? {
              titleKey: "tfe.myThesis.actionInscribedTitle",
              reasonKey: "tfe.myThesis.actionInscribedReason",
              noAction: true,
            })
          : !submissionRecorded
            ? submissionAction
            : (reviewAction ??
              (defenceCompleted
                ? {
                    titleKey: "tfe.myThesis.actionDefendedTitle",
                    reasonKey: "tfe.myThesis.actionDefendedReason",
                    noAction: true,
                  }
                : defence
                  ? {
                      titleKey: "tfe.myThesis.actionDefenceTitle",
                      reasonKey: "tfe.myThesis.actionDefenceReason",
                      reasonVars: {
                        date: formatDay(defence.slot_date) ?? "",
                        start: formatClock(defence.start_time),
                        end: formatClock(defence.end_time),
                        room: defence.room_name,
                      },
                      noAction: false,
                    }
                  : {
                      titleKey: "tfe.myThesis.actionInscribedTitle",
                      reasonKey: "tfe.myThesis.actionInscribedReason",
                      noAction: true,
                    }));

  return (
    <div className="page-stack my-thesis">
      <div className="my-thesis-head">
        <Tabs
          id="my-thesis"
          label={t("tfe.myThesis.tabsLabel")}
          value={tab}
          onChange={(value) =>
            setSearchParams(value === "detail" ? { tab: "detail" } : {})
          }
          items={[
            { value: "state", label: t("tfe.myThesis.stateTab") },
            { value: "detail", label: t("tfe.myThesis.detailTab") },
          ]}
        />
      </div>

      <ActionFeedback error={error} errorMessage={t("tfe.actionFailed")} />

      {tab === "detail" ? (
        <div className="page-stack" {...tabPanelProps("my-thesis", "detail")}>
          <ThesisDetailTab thesis={thesis} />
        </div>
      ) : (
        <div className="page-stack" {...tabPanelProps("my-thesis", "state")}>
          <section className="panel" aria-labelledby="my-thesis-process-title">
            <div className="panel-heading my-thesis-process-head">
              <div className="panel-heading-text">
                <h2 className="panel-title" id="my-thesis-process-title">
                  {t("tfe.myThesis.processTitle")}
                </h2>
              </div>
              {additionalStages ? (
                <span className="my-thesis-process-call">
                  {t("tfe.myThesis.branchAdditional")}
                </span>
              ) : null}
            </div>
            <ProcessDiagram
              commonStages={commonStages}
              ordinaryStages={ordinaryStages}
              additionalStages={additionalStages}
            />
            <p className="panel-footnote">{t("tfe.myThesis.processNote")}</p>
          </section>

          <section className="panel my-thesis-next-action">
            <div className="panel-heading">
              <div className="panel-heading-text">
                <p className="panel-kicker">{t("tfe.myThesis.nextActionKicker")}</p>
                <h2 className="panel-title">{t(nextAction.titleKey)}</h2>
                {nextAction.noAction ? (
                  <p className="my-thesis-no-action">{t("tfe.myThesis.noAction")}</p>
                ) : null}
                <p className="panel-note-copy">
                  {t(nextAction.reasonKey, nextAction.reasonVars)}
                </p>
              </div>
              {defence && !studentCanAccept ? (
                <div className="panel-heading-actions">
                  <a
                    className="button button-secondary button-small"
                    href="#committee-defence"
                  >
                    {t("tfe.myThesis.viewDefenceDetails")}
                  </a>
                </div>
              ) : null}
            </div>
            {studentCanAccept ? (
              <div className="my-thesis-action-row">
                <button
                  className="button"
                  type="button"
                  disabled={busy}
                  onClick={() => void acceptAgreement()}
                >
                  {busy ? t("common.working") : t("tfe.thesis.accept")}
                </button>
                <button
                  className="button button-danger"
                  type="button"
                  disabled={busy}
                  onClick={() => setConfirmingReject(true)}
                >
                  {t("tfe.thesis.reject")}
                </button>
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

          {studentReader && currentAttemptForSubmission ? (
            <SubmissionPanel
              attempt={{
                id: currentAttemptForSubmission.id,
                status: currentAttemptForSubmission.status,
                call_code: currentAttemptForSubmission.call_code,
                call_name: currentAttemptForSubmission.call_name,
              }}
              deadline={submissionCall?.submission_deadline ?? null}
            />
          ) : null}

          <section
            className="panel my-thesis-committee-defence"
            id="committee-defence"
            aria-labelledby="my-thesis-committee-defence-title"
          >
            <div className="panel-heading">
              <div className="panel-heading-text">
                <p className="panel-kicker">
                  {t("tfe.myThesis.committeeDefenceKicker")}
                </p>
                <h2
                  className="panel-title"
                  id="my-thesis-committee-defence-title"
                >
                  {t("tfe.myThesis.committeeDefenceTitle")}
                </h2>
                <p className="panel-note-copy">
                  {studentReader
                    ? t("tfe.myThesis.committeeDefenceNote")
                    : t("tfe.myThesis.committeeDefenceNoteStaff")}
                </p>
              </div>
              {defence ? (
                <span className="my-thesis-confirmed">
                  {t("status.CONFIRMED")}
                </span>
              ) : null}
            </div>
            <div className="my-thesis-cards">
              <div className="my-thesis-fact-block">
                <h3 className="my-thesis-subtitle">
                  {t("tfe.myThesis.committee")}
                </h3>
                {thesis.committee ? (
                  <ul className="committee-members">
                    {thesis.committee.members.map((member) => (
                      <li key={`${member.role}-${member.teacher_id}`}>
                        <span
                          className="committee-member-avatar"
                          aria-hidden="true"
                        >
                          {member.display_name
                            .split(" ")
                            .map((part) => part[0])
                            .slice(0, 2)
                            .join("")}
                        </span>
                        <span>
                          <strong>{member.display_name}</strong>
                          <small>
                            {t(`p27.committeeRole.${member.role}`)}
                          </small>
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="my-thesis-placeholder">
                    {t("tfe.myThesis.committeeNotAssigned")}
                  </p>
                )}
              </div>
              <div className="my-thesis-fact-block">
                <h3 className="my-thesis-subtitle">
                  {t("tfe.myThesis.defence")}
                </h3>
                {defence ? (
                  <dl className="my-thesis-defence">
                    <div>
                      <dt>{t("tfe.myThesis.defenceDate")}</dt>
                      <dd>{formatDay(defence.slot_date)}</dd>
                    </div>
                    <div>
                      <dt>{t("tfe.myThesis.defenceTime")}</dt>
                      <dd>
                        {formatClock(defence.start_time)}–
                        {formatClock(defence.end_time)}
                      </dd>
                    </div>
                    <div>
                      <dt>{t("tfe.myThesis.defencePlace")}</dt>
                      <dd>
                        {defence.room_name} · {defence.room_code}
                      </dd>
                    </div>
                    <div>
                      <dt>{t("tfe.myThesis.defenceCall")}</dt>
                      <dd>
                        {defence.call_code} · {defence.call_name}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <p className="my-thesis-placeholder">
                    {t("tfe.myThesis.defenceNotScheduled")}
                  </p>
                )}
              </div>
            </div>
          </section>

          {studentReader ? (
            <section className="panel" aria-labelledby="my-thesis-dates-title">
              <div className="panel-heading">
                <div className="panel-heading-text">
                  <h2 className="panel-title" id="my-thesis-dates-title">
                    {t("tfe.myThesis.datesTitle")}
                  </h2>
                </div>
              </div>
              {calendarQuery.isPending ? (
                <p className="loading-line">{t("common.loading")}</p>
              ) : calendarQuery.isError ? (
                <p className="panel-note-copy">
                  {t("tfe.myThesis.calendarUnavailable")}
                </p>
              ) : (
                <div className="my-thesis-known-grid">
                  {calendar?.academic_year_code ? (
                    <div>
                      <span>{t("tfe.myThesis.knownYear")}</span>
                      <strong>{calendar.academic_year_code}</strong>
                    </div>
                  ) : null}
                  {calendar?.term_code ? (
                    <div>
                      <span>{t("tfe.myThesis.knownTerm")}</span>
                      <strong>
                        {calendar.term_code}
                        {calendar.term_name ? ` · ${calendar.term_name}` : ""}
                      </strong>
                    </div>
                  ) : null}
                  {calendar?.inscription_deadline ? (
                    <div>
                      <span>{t("tfe.myThesis.knownInscription")}</span>
                      <strong>
                        {formatCalendarDate(calendar.inscription_deadline)}
                      </strong>
                    </div>
                  ) : null}
                  {knownCalls.map((call) => (
                    <div
                      className="my-thesis-call-dates"
                      key={call.call_id}
                    >
                      <p className="my-thesis-call-heading">
                        {branchLabel(call.kind, undefined, call)}
                      </p>
                      <div className="my-thesis-known-grid">
                        <div>
                          <span>{t("tfe.myThesis.knownEnrolment")}</span>
                          <strong>
                            {formatCalendarDate(call.enrolment_opens_at)} –{" "}
                            {formatCalendarDate(call.enrolment_closes_at)}
                          </strong>
                        </div>
                        <div>
                          <span>{t("tfe.myThesis.knownSubmission")}</span>
                          <strong>
                            {formatCalendarDate(call.submission_deadline)}
                          </strong>
                        </div>
                        <div>
                          <span>{t("tfe.myThesis.knownDefenceWindow")}</span>
                          <strong>
                            {formatDay(call.defence_starts_on)} –{" "}
                            {formatDay(call.defence_ends_on)}
                          </strong>
                        </div>
                      </div>
                    </div>
                  ))}
                  <div>
                    <span>{t("tfe.myThesis.knownDefence")}</span>
                    <strong>
                      {defence
                        ? `${formatDay(defence.slot_date)} · ${formatClock(
                            defence.start_time,
                          )}–${formatClock(defence.end_time)}`
                        : t("tfe.myThesis.knownUnavailable")}
                    </strong>
                  </div>
                </div>
              )}
            </section>
          ) : null}

          <section className="panel" aria-labelledby="my-thesis-supervision-title">
            <div className="panel-heading">
              <div className="panel-heading-text">
                <h2 className="panel-title" id="my-thesis-supervision-title">
                  {t("tfe.thesis.supervisors")}
                </h2>
              </div>
            </div>
            <ul className="plain-list">
              {orderedSupervisors(thesis.supervisors).map(({ supervisor, number }) => (
                <li
                  key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}
                >
                  <strong>
                    {t(SUPERVISOR_KEYS[supervisor.role])}
                    {number ? ` ${number}` : ""}
                  </strong>{" "}
                  · {supervisor.display_name}
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
