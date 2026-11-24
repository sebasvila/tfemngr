import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import type { components } from "../api/schema";
import { isTeacher, useAuth } from "../auth/session";
import { ActionFeedback } from "../components/ActionFeedback";
import { CountChip } from "../components/CountChip";
import { Drawer } from "../components/Drawer";
import { ProblemAlert } from "../components/ProblemAlert";
import { StatusBadge } from "../components/StatusBadge";
import {
  committeeIssueTone,
  committeeReplacementTone,
} from "../components/statusTone";
import {
  activeCommitteeMemberships,
  myCommitteesQueryKey,
} from "../features/committees/active";
import {
  fileCommitteeIssue,
  listMyCommittees,
} from "../features/committees/api";
import { listMyTeacherAvailability } from "../features/peoplePolicy/api";
import { useI18n } from "../i18n";
import { formatClock, formatSchoolDate } from "../i18n/format";
import { MODALITY_KEYS } from "../i18n/labels";
import { reasonKey } from "./peoplePolicy/options";

type TeacherAvailability =
  components["schemas"]["TeacherAvailabilityExclusionRead"];
type MyCommittee = components["schemas"]["MyCommitteeRead"];

export function MyDefencePage() {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const user = session!.user;
  const queryClient = useQueryClient();
  const [issueTarget, setIssueTarget] = useState<MyCommittee | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const teacher = isTeacher(user);
  const userKey = user.id;

  const committeesQuery = useQuery({
    queryKey: myCommitteesQueryKey(userKey),
    queryFn: listMyCommittees,
    refetchOnMount: "always",
  });
  const availabilityQuery = useQuery({
    queryKey: ["my-defence", userKey, "availability"],
    queryFn: listMyTeacherAvailability,
    enabled: teacher,
    refetchOnMount: "always",
  });

  const committees = activeCommitteeMemberships(
    committeesQuery.data?.items ?? [],
  );
  const availability: TeacherAvailability[] =
    availabilityQuery.data?.items ?? [];
  const loadError = committeesQuery.error as Error | null;
  const availabilityError = availabilityQuery.error as Error | null;
  const loading = committeesQuery.isLoading;

  const issueMutation = useMutation({
    mutationFn: (committee: MyCommittee) =>
      fileCommitteeIssue(committee.committee_id, { reason }),
    onSuccess: () => {
      setIssueTarget(null);
      setReason("");
      setNotice(t("p27.committees.issueSubmitted"));
      void queryClient.invalidateQueries({
        queryKey: myCommitteesQueryKey(userKey),
      });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  function openIssue(committee: MyCommittee) {
    setNotice(null);
    setError(null);
    setReason("");
    setIssueTarget(committee);
  }

  return (
    <div className="page-stack">
      {loadError ? (
        <ProblemAlert
          error={loadError}
          message={t("p27.myDefence.loadFailed")}
        />
      ) : null}
      <ActionFeedback error={error} notice={notice} />

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.committees.kicker")}</p>
            <h2>{t("p27.myDefence.openCommittees")}</h2>
          </div>
        </div>
        <p className="panel-note-copy">{t("p27.committees.description")}</p>

        {loading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : committees.length === 0 ? (
          loadError ? null : (
            <p className="panel-note-copy">
              {t("p27.committees.noCommittees")}
            </p>
          )
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.scheduling.thesis")}</th>
                  <th>{t("p27.myDefence.student")}</th>
                  <th>{t("p27.committees.role")}</th>
                  <th>{t("p27.committees.committee")}</th>
                  <th>{t("p27.committees.appointment")}</th>
                  <th>{t("p27.scheduling.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {committees.map((committee) => {
                  const cutoff = formatSchoolDate(
                    committee.issue_cutoff_date,
                    locale,
                  );
                  const canReport =
                    teacher &&
                    committee.issue === null &&
                    committee.issue_window_open;
                  const studentLabel =
                    committee.student_name || committee.student_full_name;
                  return (
                    <tr key={committee.committee_id}>
                      <td>
                        <strong>{committee.thesis_title}</strong>
                        {committee.modality ? (
                          <span className="cell-subtitle">
                            {t(MODALITY_KEYS[committee.modality])}
                          </span>
                        ) : null}
                      </td>
                      <td data-label={t("p27.myDefence.student")}>
                        <strong
                          title={committee.student_full_name || undefined}
                        >
                          {studentLabel || "—"}
                        </strong>
                      </td>
                      <td data-label={t("p27.committees.role")}>
                        {committee.role
                          ? t(`p27.committeeRole.${committee.role}`)
                          : "—"}
                      </td>
                      <td data-label={t("p27.committees.committee")}>
                        <strong>{t("p27.committees.appointed")}</strong>
                        <span className="cell-subtitle">
                          {t("p27.committees.memberCount", {
                            count: committee.member_count,
                          })}
                        </span>
                      </td>
                      <td data-label={t("p27.committees.appointment")}>
                        {committee.appointment ? (
                          <>
                            <StatusBadge status={committee.appointment.state} />
                            <span className="cell-subtitle">
                              {formatSchoolDate(
                                committee.appointment.slot_date,
                                locale,
                              )}
                            </span>
                            <span className="cell-subtitle">
                              {formatClock(committee.appointment.start_time)} –{" "}
                              {formatClock(committee.appointment.end_time)} ·{" "}
                              {committee.appointment.room_name}
                            </span>
                          </>
                        ) : (
                          <span className="cell-subtitle">
                            {t("p27.committees.notScheduled")}
                          </span>
                        )}
                      </td>
                      <td
                        className="row-actions-cell"
                        data-label={t("p27.scheduling.actions")}
                      >
                        <div className="row-actions">
                          {committee.issue ? (
                            <>
                            <StatusBadge
                              status={committee.issue.status}
                              label={t(
                                `p27.issueStatus.${committee.issue.status}`,
                              )}
                              tone={committeeIssueTone(
                                committee.issue.status,
                              )}
                            />
                            {committee.issue.status ===
                            "REPLACEMENT_PENDING" ? (
                              <span className="cell-subtitle">
                                {t("p27.committees.replacementPendingNote")}
                              </span>
                            ) : null}
                            {committee.issue.decision_reason ? (
                              <span className="cell-subtitle">
                                {committee.issue.decision_reason}
                              </span>
                            ) : null}
                            </>
                          ) : (
                            <>
                              {committee.replacement ? (
                                <StatusBadge
                                  status={committee.replacement.status}
                                  label={t(
                                    `p27.replacementStatus.${committee.replacement.status}`,
                                  )}
                                  tone={committeeReplacementTone(
                                    committee.replacement.status,
                                  )}
                                />
                              ) : null}
                              {canReport ? (
                                <span className="issue-action">
                                  <button
                                    className="button button-secondary button-small"
                                    type="button"
                                    aria-label={t(
                                      "p27.committees.reportIssueFor",
                                      { thesis: committee.thesis_title },
                                    )}
                                    onClick={() => openIssue(committee)}
                                  >
                                    {t("p27.committees.fileIssue")}
                                  </button>
                                  <span className="cell-subtitle">
                                    {t("p27.committees.issueCloses", {
                                      date: cutoff,
                                    })}
                                  </span>
                                </span>
                              ) : null}
                              {!committee.issue_window_open ? (
                                <span className="cell-subtitle">
                                  {t("p27.committees.cutoffClosed")}
                                </span>
                              ) : null}
                            </>
                          )}
                          {committee.thesis_id ? (
                            <Link
                              className="row-icon-link"
                              to={`/theses/${committee.thesis_id}?from=committee`}
                              aria-label={t("p27.committees.openThesisFor", {
                                thesis: committee.thesis_title,
                              })}
                              title={t("p27.committees.openThesis")}
                            >
                              <svg
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                aria-hidden="true"
                              >
                                <path d="M6 3h8l4 4v14H6z" />
                                <path d="M14 3v4h4" />
                                <path d="M9 13h6M9 17h4" />
                              </svg>
                            </Link>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {teacher ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">
                {t("p27.myDefence.availabilityKicker")}
              </p>
              <h2>{t("p27.myDefence.availabilityTitle")}</h2>
            </div>
            {availability.length > 0 ? (
              <CountChip count={availability.length} />
            ) : null}
          </div>
          <p className="panel-note-copy">
            {t("p27.myDefence.availabilityDescription")}
          </p>

          {availabilityError ? (
            <ProblemAlert
              error={availabilityError}
              message={t("p27.myDefence.availabilityLoadFailed")}
            />
          ) : availabilityQuery.isLoading ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : availability.length === 0 ? (
            <p className="panel-note-copy">
              {t("p27.myDefence.availabilityEmpty")}
            </p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("p27.myDefence.availabilityScope")}</th>
                    <th>{t("p27.myDefence.availabilityReason")}</th>
                    <th>{t("p27.myDefence.availabilityCapacity")}</th>
                    <th>{t("p27.myDefence.availabilityNote")}</th>
                  </tr>
                </thead>
                <tbody>
                  {availability.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.term_code}</strong>
                        <span className="cell-subtitle">
                          {item.defence_call_code ??
                            t("p27.myDefence.availabilityWholeTerm")}
                        </span>
                      </td>
                      <td data-label={t("p27.myDefence.availabilityReason")}>
                        {t(reasonKey(item.reason_category))}
                      </td>
                      <td data-label={t("p27.myDefence.availabilityCapacity")}>
                        {capacityPercent(item.capacity_factor)}
                      </td>
                      <td data-label={t("p27.myDefence.availabilityNote")}>
                        {item.private_note ?? "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : null}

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

function capacityPercent(value: string): string {
  const factor = Number(value);
  return Number.isFinite(factor) ? `${Math.round(factor * 100)}%` : value;
}
