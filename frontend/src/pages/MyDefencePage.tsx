import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import type { components } from "../api/schema";
import { ActionFeedback } from "../components/ActionFeedback";
import { Drawer } from "../components/Drawer";
import { ProblemAlert } from "../components/ProblemAlert";
import { StatusBadge } from "../components/StatusBadge";
import { isStudent, isTeacher, useAuth } from "../auth/session";
import {
  fileCommitteeIssue,
  listMyCommittees,
} from "../features/committees/api";
import {
  getMyTermCalendar,
  listMyDefenceAppointments,
} from "../features/scheduling/api";
import { listMyTeacherAvailability } from "../features/peoplePolicy/api";
import { reasonKey } from "./peoplePolicy/options";
import { useI18n } from "../i18n";
import {
  formatClock,
  formatSchoolDate,
  formatSchoolDateTime,
} from "../i18n/format";

type MyCommittee = components["schemas"]["MyCommitteeRead"];
type Appointment = components["schemas"]["MyDefenceAppointmentRead"];
type Calendar = components["schemas"]["StudentTermCalendarRead"];

export function MyDefencePage() {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const user = session!.user;
  const queryClient = useQueryClient();
  const [issueTarget, setIssueTarget] = useState<MyCommittee | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const student = isStudent(user);
  const teacher = isTeacher(user);
  const userKey = user.id;

  const calendarQuery = useQuery({
    queryKey: ["my-defence", userKey, "calendar"],
    queryFn: getMyTermCalendar,
    enabled: student,
    refetchOnMount: "always",
  });
  const appointmentsQuery = useQuery({
    queryKey: ["my-defence", userKey, "appointments"],
    queryFn: listMyDefenceAppointments,
    refetchOnMount: "always",
  });
  const committeesQuery = useQuery({
    queryKey: ["my-defence", userKey, "committees"],
    queryFn: listMyCommittees,
    refetchOnMount: "always",
  });
  const availabilityQuery = useQuery({
    queryKey: ["my-defence", userKey, "availability"],
    queryFn: listMyTeacherAvailability,
    enabled: teacher,
    refetchOnMount: "always",
  });

  const appointments: Appointment[] = appointmentsQuery.data?.items ?? [];
  const committees: MyCommittee[] = committeesQuery.data?.items ?? [];
  const availability = availabilityQuery.data?.items ?? [];
  const calendar: Calendar | undefined = calendarQuery.data;

  const issueMutation = useMutation({
    mutationFn: (committee: MyCommittee) =>
      fileCommitteeIssue(committee.committee_id, { reason }),
    onSuccess: () => {
      setIssueTarget(null);
      setReason("");
      setNotice(t("p27.committees.issueSubmitted"));
      void queryClient.invalidateQueries({ queryKey: ["my-defence", userKey] });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const currentCall = useMemo(() => {
    if (!calendar) return undefined;
    return calendar.calls.find((call) => call.is_current) ?? calendar.calls[0];
  }, [calendar]);

  function openIssue(committee: MyCommittee) {
    setNotice(null);
    setError(null);
    setReason("");
    setIssueTarget(committee);
  }

  const loading =
    appointmentsQuery.isLoading ||
    committeesQuery.isLoading ||
    (student && calendarQuery.isLoading);
  const loadError =
    (appointmentsQuery.error as Error | null) ??
    (committeesQuery.error as Error | null) ??
    (student ? (calendarQuery.error as Error | null) : null);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.myDefence.kicker")}</p>
            <h2>{t("p27.myDefence.title")}</h2>
            <p className="panel-note-copy">
              {t("p27.myDefence.description")}
            </p>
          </div>
        </div>
        {loading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : null}
        {loadError ? (
          <ProblemAlert
            error={loadError}
            message={t("p27.myDefence.loadFailed")}
          />
        ) : null}
        <ActionFeedback error={error} notice={notice} />
      </section>

      {calendar ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p27.myDefence.term")}</p>
              <h2>{calendar.term_name ?? calendar.term_code}</h2>
            </div>
          </div>
          <dl className="thesis-fact-grid">
            <div>
              <dt>{t("p27.myDefence.nextAction")}</dt>
              <dd>{t(`p27.myDefence.nextAction.${calendar.next_action}`)}</dd>
            </div>
            <div>
              <dt>{t("p27.myDefence.inscriptionDeadline")}</dt>
              <dd>
                {calendar.inscription_deadline
                  ? formatSchoolDateTime(
                      calendar.inscription_deadline,
                      locale,
                    )
                  : "—"}
              </dd>
            </div>
            <div>
              <dt>{t("p27.myDefence.currentCall")}</dt>
              <dd>{currentCall ? `${currentCall.code} · ${currentCall.name}` : "—"}</dd>
            </div>
            {currentCall ? (
              <div>
                <dt>{t("p27.myDefence.enrolmentWindow")}</dt>
                <dd>
                  {formatSchoolDateTime(currentCall.enrolment_opens_at, locale)} –{" "}
                  {formatSchoolDateTime(currentCall.enrolment_closes_at, locale)}
                </dd>
              </div>
            ) : null}
          </dl>
        </section>
      ) : null}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.myDefence.appointment")}</p>
            <h2>{t("p27.myDefence.appointmentsTitle")}</h2>
          </div>
        </div>
        {appointments.length === 0 ? (
          <p className="panel-note-copy">
            {t("p27.myDefence.noAppointments")}
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.scheduling.date")}</th>
                  <th>{t("p27.scheduling.thesis")}</th>
                  <th>{t("p27.myDefence.student")}</th>
                  <th>{t("p27.scheduling.room")}</th>
                  <th>{t("p27.scheduling.state")}</th>
                </tr>
              </thead>
              <tbody>
                {appointments.map((appointment) => (
                  <tr key={appointment.id}>
                    <td>
                      <strong>
                        {formatSchoolDate(appointment.slot_date, locale)}
                      </strong>
                      <span className="cell-subtitle">
                        {formatClock(appointment.start_time)} –{" "}
                        {formatClock(appointment.end_time)}
                      </span>
                    </td>
                    <td>{appointment.thesis_title}</td>
                    <td>{appointment.student_name}</td>
                    <td>{appointment.room_name}</td>
                    <td>
                      <StatusBadge status={appointment.state} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {teacher ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p27.myDefence.availabilityKicker")}</p>
              <h2>{t("p27.myDefence.availabilityTitle")}</h2>
              <p className="panel-note-copy">
                {t("p27.myDefence.availabilityDescription")}
              </p>
            </div>
          </div>
          {availability.length === 0 ? (
            <p className="panel-note-copy">
              {t("p27.myDefence.availabilityEmpty")}
            </p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("p27.myDefence.availabilityTerm")}</th>
                    <th>{t("p27.myDefence.availabilityCall")}</th>
                    <th>{t("p27.myDefence.availabilityReason")}</th>
                    <th>{t("p27.myDefence.availabilityCapacity")}</th>
                    <th>{t("p27.myDefence.availabilityNote")}</th>
                  </tr>
                </thead>
                <tbody>
                  {availability.map((item) => (
                    <tr key={item.id}>
                      <td>{item.term_code}</td>
                      <td>
                        {item.defence_call_code ??
                          t("p27.myDefence.availabilityWholeTerm")}
                      </td>
                      <td>{t(reasonKey(item.reason_category))}</td>
                      <td>{item.capacity_factor}</td>
                      <td>{item.private_note ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : null}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.committees.kicker")}</p>
            <h2>{t("p27.myDefence.openCommittees")}</h2>
            <p className="panel-note-copy">{t("p27.committees.description")}</p>
          </div>
        </div>
        {committees.length === 0 ? (
          <p className="panel-note-copy">{t("p27.committees.noCommittees")}</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.committees.committee")}</th>
                  <th>{t("p27.committees.role")}</th>
                  <th>{t("p27.committees.committeeState")}</th>
                  <th>{t("p27.committees.appointment")}</th>
                  <th>{t("p27.committees.issueCutoff")}</th>
                  <th>{t("p27.committees.issue")}</th>
                  <th>{t("p27.scheduling.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {committees.map((committee) => {
                  const cutoff = formatSchoolDate(
                    committee.issue_cutoff_date,
                    locale,
                  );
                  return (
                    <tr key={committee.committee_id}>
                      <td>
                        <strong>{committee.thesis_title}</strong>
                        <span className="cell-subtitle">{committee.call_name}</span>
                      </td>
                      <td>
                        {committee.role
                          ? t(`p27.committeeRole.${committee.role}`)
                          : "—"}
                      </td>
                      <td>
                        <StatusBadge status={committee.committee_status} />
                      </td>
                      <td>
                        {committee.appointment ? (
                          <>
                            <strong>
                              {formatSchoolDate(
                                committee.appointment.slot_date,
                                locale,
                              )}
                            </strong>
                            <span className="cell-subtitle">
                              {formatClock(committee.appointment.start_time)}{" "}
                              · {committee.appointment.room_name}
                            </span>
                          </>
                        ) : (
                          t("p27.committees.noAppointment")
                        )}
                      </td>
                      <td>
                        {committee.issue_window_open
                          ? t("p27.committees.issueOpen", { date: cutoff })
                          : t("p27.committees.issueClosed", { date: cutoff })}
                      </td>
                      <td>
                        {committee.issue ? (
                          <StatusBadge
                            status={committee.issue.status}
                            label={t(
                              `p27.issueStatus.${committee.issue.status}`,
                            )}
                          />
                        ) : committee.replacement ? (
                          <StatusBadge
                            status={committee.replacement.status}
                            label={t(
                              `p27.replacementStatus.${committee.replacement.status}`,
                            )}
                          />
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        {teacher &&
                        committee.member_id &&
                        committee.committee_status === "ACTIVE" ? (
                          committee.issue_window_open ? (
                            <button
                              className="button button-small"
                              type="button"
                              onClick={() => openIssue(committee)}
                            >
                              {t("p27.committees.fileIssue")}
                            </button>
                          ) : (
                            <span className="field-help">
                              {t("p27.committees.cutoffClosed")}
                            </span>
                          )
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {issueTarget ? (
        <Drawer
          titleId="committee-issue-title"
          title={t("p27.committees.fileIssueTitle")}
          description={t("p27.committees.fileIssueDescription")}
          onClose={() => setIssueTarget(null)}
          onSubmit={(event) => {
            event.preventDefault();
            if (!reason.trim()) {
              setError(new Error(t("p27.scheduling.reasonRequired")));
              return;
            }
            setError(null);
            issueMutation.mutate(issueTarget);
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setIssueTarget(null)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button"
                type="submit"
                disabled={issueMutation.isPending}
              >
                {issueMutation.isPending
                  ? t("common.saving")
                  : t("p27.committees.fileIssue")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {issueTarget.thesis_title} ·{" "}
            {t("p27.committees.deadline", {
              date: formatSchoolDate(issueTarget.issue_cutoff_date, locale),
            })}
          </p>
          <label>
            {t("p27.committees.issueReason")}
            <textarea
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              required
            />
          </label>
          <ActionFeedback
            error={error}
            errorMessage={t("p27.committees.issueFailed")}
          />
        </Drawer>
      ) : null}
    </div>
  );
}
