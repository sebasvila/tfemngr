import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../api/schema";
import { ActionFeedback } from "../components/ActionFeedback";
import { Drawer } from "../components/Drawer";
import { TextAreaField } from "../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS } from "../forms/textLimits";
import { ProblemAlert } from "../components/ProblemAlert";
import { ReplacementStatusNotice } from "../components/ReplacementStatusNotice";
import { StatusBadge } from "../components/StatusBadge";
import { ThesisLinkIcon } from "../components/ThesisLinkIcon";
import { committeeIssueTone } from "../components/statusTone";
import {
  acceptCommitteeIssue,
  dismissCommitteeIssue,
  listCommitteeIssues,
} from "../features/committees/api";
import { useI18n } from "../i18n";
import { formatSchoolDate } from "../i18n/format";

type Issue = components["schemas"]["CommitteeIssueSummaryRead"];
type IssueStatus = components["schemas"]["CommitteeIssueStatus"];
type IssueFilter = "UNRESOLVED" | IssueStatus;

const ISSUE_FILTERS: readonly IssueFilter[] = [
  "UNRESOLVED",
  "OPEN",
  "REPLACEMENT_PENDING",
  "RESOLVED",
  "DISMISSED",
  "WITHDRAWN",
];

function filterLabel(t: ReturnType<typeof useI18n>["t"], filter: IssueFilter): string {
  if (filter === "UNRESOLVED") return t("p27.review.unresolved");
  return t(`p27.issueStatus.${filter}`);
}

export function CommitteeReviewPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [issueFilter, setIssueFilter] = useState<IssueFilter>("UNRESOLVED");
  const [acceptTarget, setAcceptTarget] = useState<Issue | null>(null);
  const [dismissTarget, setDismissTarget] = useState<Issue | null>(null);
  const [dismissReason, setDismissReason] = useState("");
  const [pendingReplacement, setPendingReplacement] = useState<
    components["schemas"]["CommitteeReplacementRead"] | null
  >(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const issuesQuery = useQuery({
    queryKey: ["committee-review", "issues", issueFilter],
    queryFn: () =>
      listCommitteeIssues(
        issueFilter === "UNRESOLVED"
          ? { unresolved: true }
          : { status: issueFilter },
      ),
  });

  const issues: Issue[] = issuesQuery.data?.items ?? [];

  const acceptMutation = useMutation({
    mutationFn: (issue: Issue) =>
      acceptCommitteeIssue(issue.id, { version: issue.version }),
    onSuccess: (data) => {
      setAcceptTarget(null);
      setPendingReplacement(
        data.replacement?.status === "PENDING" ? data.replacement : null,
      );
      setNotice(
        data.issue.status === "RESOLVED"
          ? t("p27.review.acceptedCompleted")
          : t("p27.review.acceptedPending"),
      );
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
      void queryClient.invalidateQueries({ queryKey: ["my-defence"] });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const dismissMutation = useMutation({
    mutationFn: (issue: Issue) =>
      dismissCommitteeIssue(issue.id, {
        version: issue.version,
        reason: dismissReason.trim() || undefined,
      }),
    onSuccess: () => {
      setDismissTarget(null);
      setDismissReason("");
      setNotice(t("p27.review.dismissedNotice"));
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
      void queryClient.invalidateQueries({ queryKey: ["my-defence"] });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  function openAccept(issue: Issue) {
    setNotice(null);
    setError(null);
    setPendingReplacement(null);
    setAcceptTarget(issue);
  }

  function openDismiss(issue: Issue) {
    setNotice(null);
    setError(null);
    setDismissReason("");
    setDismissTarget(issue);
  }

  const loadError = issuesQuery.error as Error | null;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.review.kicker")}</p>
            <h2>{t("p27.review.title")}</h2>
            <p className="panel-note-copy">{t("p27.review.description")}</p>
          </div>
        </div>
        <div className="filter-row">
          <label>
            {t("p27.review.filterStatus")}
            <select
              value={issueFilter}
              onChange={(event) => {
                setIssueFilter(event.target.value as IssueFilter);
                setNotice(null);
                setError(null);
                setPendingReplacement(null);
              }}
            >
              {ISSUE_FILTERS.map((filter) => (
                <option key={filter} value={filter}>
                  {filterLabel(t, filter)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <ActionFeedback error={error} notice={notice} />
        {loadError ? (
          <ProblemAlert
            error={loadError}
            message={t("p27.review.loadFailed")}
          />
        ) : null}
        {pendingReplacement ? (
          <ReplacementStatusNotice
            diagnostics={pendingReplacement.diagnostics}
            mode={pendingReplacement.mode}
            audience="vice"
          />
        ) : null}
      </section>

      <section className="panel">
        {issuesQuery.isLoading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : issues.length === 0 ? (
          <p className="panel-note-copy">
            {issueFilter === "UNRESOLVED"
              ? t("p27.review.allCaughtUp")
              : t("p27.review.noIssues")}
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.review.committee")}</th>
                  <th>{t("p27.review.member")}</th>
                  <th>{t("p27.review.reason")}</th>
                  <th>{t("p27.review.created")}</th>
                  <th>{t("p27.review.status")}</th>
                  <th>{t("p27.review.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {issues.map((issue) => (
                  <tr key={issue.id}>
                    <td>
                      <strong>{issue.thesis_title}</strong>
                      <span className="cell-subtitle">{issue.call_name}</span>
                    </td>
                    <td>
                      <strong>{issue.teacher_name}</strong>
                      <span className="cell-subtitle">
                        {issue.member_role
                          ? t(`p27.committeeRole.${issue.member_role}`)
                          : "—"}
                      </span>
                    </td>
                    <td><span className="readonly-inline">{issue.reason}</span></td>
                    <td>
                      {formatSchoolDate(issue.created_at.slice(0, 10), locale)}
                    </td>
                    <td>
                      <StatusBadge
                        status={issue.status}
                        label={t(`p27.issueStatus.${issue.status}`)}
                        tone={committeeIssueTone(issue.status)}
                      />
                      {issue.status === "REPLACEMENT_PENDING" ? (
                        <span className="cell-subtitle">
                          {issue.replacement_status
                            ? t(
                                `p27.replacementStatus.${issue.replacement_status}`,
                              )
                            : ""}
                          {issue.replacement_mode
                            ? ` · ${
                                issue.replacement_mode === "PRE_SCHEDULING"
                                  ? t("p27.review.modePreScheduling")
                                  : issue.replacement_mode ===
                                      "POST_SCHEDULING_MOVABLE"
                                    ? t("p27.review.modeMovable")
                                    : t("p27.review.modeFixed")
                              }`
                            : ""}
                          {" · "}
                          {t("p27.review.clerkManaged")}
                        </span>
                      ) : null}
                      {issue.decision_reason ? (
                        <span className="cell-subtitle readonly-text">
                          {issue.decision_reason}
                        </span>
                      ) : null}
                    </td>
                    <td className="row-actions-cell">
                      <div className="row-actions">
                        {issue.status === "OPEN" ? (
                          <>
                            <button
                              className="button button-small"
                              type="button"
                              onClick={() => openAccept(issue)}
                            >
                              {t("p27.review.accept")}
                            </button>
                            <button
                              className="button button-small button-destructive"
                              type="button"
                              onClick={() => openDismiss(issue)}
                            >
                              {t("p27.review.dismiss")}
                            </button>
                          </>
                        ) : null}
                        <ThesisLinkIcon
                          thesisId={issue.thesis_id}
                          thesisTitle={issue.thesis_title}
                          from="committee-review"
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {acceptTarget ? (
        <Drawer
          titleId="committee-accept-title"
          title={t("p27.review.acceptTitle")}
          description={t("p27.review.acceptDescription")}
          onClose={() => setAcceptTarget(null)}
          onSubmit={(event) => {
            event.preventDefault();
            setError(null);
            acceptMutation.mutate(acceptTarget);
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setAcceptTarget(null)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button"
                type="submit"
                disabled={acceptMutation.isPending}
              >
                {acceptMutation.isPending
                  ? t("common.saving")
                  : t("p27.review.accept")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {acceptTarget.thesis_title} · {acceptTarget.call_name}
          </p>
          <dl className="thesis-facts">
            <div>
              <dt>{t("p27.review.member")}</dt>
              <dd>
                {acceptTarget.teacher_name}
                {acceptTarget.member_role
                  ? ` · ${t(`p27.committeeRole.${acceptTarget.member_role}`)}`
                  : ""}
              </dd>
            </div>
            <div>
              <dt>{t("p27.review.reason")}</dt>
              <dd><span className="readonly-text">{acceptTarget.reason}</span></dd>
            </div>
          </dl>
          <ActionFeedback
            error={error}
            errorMessage={t("p27.review.acceptFailed")}
          />
        </Drawer>
      ) : null}

      {dismissTarget ? (
        <Drawer
          titleId="committee-dismiss-title"
          title={t("p27.review.dismissTitle")}
          description={t("p27.review.dismissDescription")}
          onClose={() => setDismissTarget(null)}
          onSubmit={(event) => {
            event.preventDefault();
            setError(null);
            dismissMutation.mutate(dismissTarget);
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setDismissTarget(null)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button button-destructive"
                type="submit"
                disabled={dismissMutation.isPending}
              >
                {dismissMutation.isPending
                  ? t("common.saving")
                  : t("p27.review.dismiss")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {dismissTarget.thesis_title} · {dismissTarget.call_name}
          </p>
          <TextAreaField
            id="committee-dismiss-reason"
            label={t("p27.review.dismissReason")}
            requirement="optional"
            value={dismissReason}
            onChange={setDismissReason}
            maxLength={PARAGRAPH_MAX_CHARS}
            rows={4}
          />
          <ActionFeedback
            error={error}
            errorMessage={t("p27.review.dismissFailed")}
          />
        </Drawer>
      ) : null}
    </div>
  );
}
