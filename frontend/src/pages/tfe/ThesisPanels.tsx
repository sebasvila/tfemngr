import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { MarkdownText } from "../../components/MarkdownText";
import { ProblemAlert } from "../../components/ProblemAlert";
import type { SubmissionRead } from "../../features/submissions/api";
import { useI18n } from "../../i18n";
import {
  DEGREE_LEVEL_KEYS,
  MODALITY_KEYS,
  SUPERVISOR_KEYS,
} from "../../i18n/labels";
import { formatClock, formatSchoolDate, formatSchoolDateTime } from "../../i18n/format";
import { ThesisStampList } from "./ThesisStampList";
import { currentAttempt } from "./thesisHistory";
import { orderedSupervisors } from "./thesisSupervisors";

type Thesis = components["schemas"]["ThesisRead"];

export type ThesisSubmissionFacts = {
  isPending: boolean;
  isError: boolean;
  error: Error | null;
  submission: SubmissionRead | null;
};

function gradeLabel(
  level: string,
  t: ReturnType<typeof useI18n>["t"],
): string {
  const key = DEGREE_LEVEL_KEYS[level];
  return key ? t(key) : level;
}

export function ThesisWorkPanel({
  thesis,
  titleId,
}: {
  thesis: Thesis;
  titleId: string;
}) {
  const { t } = useI18n();
  return (
    <section className="panel" aria-labelledby={titleId}>
      <div className="panel-heading">
        <div className="panel-heading-text">
          <p className="panel-kicker">{t("tfe.thesis.workTitle")}</p>
          <h2 className="panel-title" id={titleId}>{thesis.title}</h2>
        </div>
      </div>
      <p className="thesis-abstract-label">{t("tfe.thesis.abstract")}</p>
      <MarkdownText
        source={thesis.abstract}
        className="markdown-body thesis-abstract"
      />
    </section>
  );
}

export function ThesisFactsPanel({
  thesis,
  titleId,
  showStudentEmail,
  submissionFacts,
}: {
  thesis: Thesis;
  titleId: string;
  showStudentEmail: boolean;
  submissionFacts?: ThesisSubmissionFacts;
}) {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const ownEmail = session?.user.email.toLowerCase();
  const supervisors = orderedSupervisors(thesis.supervisors);
  const displayedAttempt = currentAttempt(
    thesis.attempts,
    thesis.enrolment?.attempt_id,
  );

  return (
    <section className="panel" aria-labelledby={titleId}>
      <div className="panel-heading">
        <div className="panel-heading-text">
          <h2 className="panel-title" id={titleId}>
            {t("tfe.thesis.factsTitle")}
          </h2>
        </div>
      </div>
      <dl className="thesis-facts">
        <div>
          <dt>{t("tfe.thesis.student")}</dt>
          <dd>
            {thesis.student_name}
            {showStudentEmail &&
            thesis.student_email &&
            thesis.student_email.toLowerCase() !== ownEmail ? (
              <span className="thesis-fact-sub">
                <a href={`mailto:${thesis.student_email}`}>
                  {thesis.student_email}
                </a>
              </span>
            ) : null}
          </dd>
        </div>
        <div>
          <dt>{t("tfe.thesis.degrees")}</dt>
          <dd>
            {thesis.degrees
              .map((degree) => `${degree.code} · ${degree.name}`)
              .join(" · ")}
            {thesis.degrees.length === 1 ? (
              <span className="thesis-fact-sub">
                {gradeLabel(thesis.degrees[0].level, t)}
              </span>
            ) : null}
          </dd>
        </div>
        <div>
          <dt>{t("tfe.detail.mainArea")}</dt>
          <dd>
            {thesis.main_area.code} · {thesis.main_area.name}
          </dd>
        </div>
        {thesis.secondary_area ? (
          <div>
            <dt>{t("tfe.detail.secondaryArea")}</dt>
            <dd>
              {thesis.secondary_area.code} · {thesis.secondary_area.name}
            </dd>
          </div>
        ) : null}
        <div>
          <dt>{t("tfe.thesis.credits")}</dt>
          <dd>{t("tfe.thesis.creditsValue", { count: thesis.credits })}</dd>
        </div>
        <div>
          <dt>{t("tfe.thesis.modality")}</dt>
          <dd>{t(MODALITY_KEYS[thesis.modality])}</dd>
        </div>
        {thesis.enrolment ? (
          <div>
            <dt>{t("tfe.thesis.enrolment")}</dt>
            <dd>
              {thesis.enrolment.source === "ADDITIONAL"
                ? t("tfe.thesis.enrolmentAdditional")
                : t("tfe.thesis.enrolmentOrdinary")}{" "}
              · {thesis.enrolment.call_code}
              <span className="thesis-fact-sub">
                {thesis.enrolment.call_name}
              </span>
              <span className="thesis-fact-sub">
                {thesis.enrolment.term_code} · {thesis.enrolment.term_name} ·{" "}
                {thesis.enrolment.academic_year_code}
              </span>
              <span className="thesis-fact-sub">
                {t("tfe.thesis.enrolmentConfirmedAt", {
                  date: formatSchoolDateTime(
                    thesis.enrolment.enrolment_confirmed_at,
                    locale,
                  ),
                })}
              </span>
            </dd>
          </div>
        ) : null}
        {displayedAttempt ? (
          <div>
            <dt>{t("tfe.thesis.thesisStatus")}</dt>
            <dd>{t(`status.${displayedAttempt.status}`)}</dd>
          </div>
        ) : null}
        {submissionFacts ? (
          submissionFacts.isError ? null : submissionFacts.isPending ? (
            <div>
              <dt>{t("tfe.thesis.submission")}</dt>
              <dd>
                <span role="status">{t("common.loading")}</span>
              </dd>
            </div>
          ) : submissionFacts.submission ? (
            <div>
              <dt>{t("tfe.thesis.submission")}</dt>
              <dd>
                {submissionFacts.submission.status === "LOCKED"
                  ? t("p35.submission.status.LOCKED")
                  : t("p35.submission.status.OPEN")}
                <span className="thesis-fact-sub">
                  {submissionFacts.submission.active_version
                    ? t("p35.submission.activeVersion", {
                        version:
                          submissionFacts.submission.active_version.version_number,
                      })
                    : t("p35.submission.noActiveVersion")}
                </span>
                {submissionFacts.submission.locked_at ? (
                  <span className="thesis-fact-sub">
                    {t("tfe.thesis.submissionLockedAt", {
                      date: formatSchoolDateTime(
                        submissionFacts.submission.locked_at,
                        locale,
                      ),
                    })}
                  </span>
                ) : null}
              </dd>
            </div>
          ) : (
            <div>
              <dt>{t("tfe.thesis.submission")}</dt>
              <dd>{t("tfe.thesis.submissionNoSubmission")}</dd>
            </div>
          )
        ) : null}
        {thesis.committee ? (
          <div>
            <dt>{t("tfe.thesis.committee")}</dt>
            <dd>
              {thesis.committee.members.map((member) => (
                <span key={`${member.role}-${member.teacher_id}`}>
                  {member.display_name} · {t(`p27.committeeRole.${member.role}`)}
                  <br />
                </span>
              ))}
            </dd>
          </div>
        ) : null}
        {thesis.defence ? (
          <div>
            <dt>{t("tfe.thesis.defence")}</dt>
            <dd>
              {formatSchoolDate(thesis.defence.slot_date, locale)} ·{" "}
              {formatClock(thesis.defence.start_time)}–
              {formatClock(thesis.defence.end_time)}
              <span className="thesis-fact-sub">{thesis.defence.room_name}</span>
            </dd>
          </div>
        ) : null}
        {supervisors.map(({ supervisor, number }) => (
          <div
            key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}
          >
            <dt>
              {t(SUPERVISOR_KEYS[supervisor.role])}
              {number ? ` ${number}` : ""}
            </dt>
            <dd>
              {supervisor.display_name}
              {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
              {supervisor.email &&
              supervisor.email.toLowerCase() !== ownEmail ? (
                <span className="thesis-fact-sub">
                  <a href={`mailto:${supervisor.email}`}>
                    {supervisor.email}
                  </a>
                </span>
              ) : null}
            </dd>
          </div>
        ))}
      </dl>
      {submissionFacts?.isError && submissionFacts.error ? (
        <ProblemAlert
          error={submissionFacts.error}
          message={t("tfe.thesis.submissionLoadFailed")}
        />
      ) : null}
    </section>
  );
}

export function ThesisStampsPanel({
  thesis,
  titleId,
}: {
  thesis: Thesis;
  titleId: string;
}) {
  const { t } = useI18n();
  return (
    <section className="panel" aria-labelledby={titleId}>
      <div className="panel-heading">
        <div className="panel-heading-text">
          <h2 className="panel-title" id={titleId}>
            {t("tfe.thesis.stampsTitle")}
          </h2>
        </div>
      </div>
      <ThesisStampList thesis={thesis} />
    </section>
  );
}
