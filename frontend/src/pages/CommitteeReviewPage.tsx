import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../api/schema";
import { ActionFeedback } from "../components/ActionFeedback";
import { Drawer } from "../components/Drawer";
import { ProblemAlert } from "../components/ProblemAlert";
import { StatusBadge } from "../components/StatusBadge";
import { Tabs, type TabItem } from "../components/Tabs";
import {
  approveCommitteeReplacement,
  listCommitteeIssues,
  listCommitteeReplacements,
} from "../features/committees/api";
import { useI18n } from "../i18n";
import { formatSchoolDate } from "../i18n/format";

type Issue = components["schemas"]["CommitteeIssueSummaryRead"];
type Replacement = components["schemas"]["CommitteeReplacementSummaryRead"];
type Tab = "issues" | "replacements";

const ISSUE_STATUSES = ["OPEN", "RESOLVED", "DISMISSED"] as const;
const REPLACEMENT_STATUSES = ["PENDING", "APPROVED", "REJECTED"] as const;

export function CommitteeReviewPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<Tab>("issues");
  const [issueStatus, setIssueStatus] = useState("");
  const [replacementStatus, setReplacementStatus] = useState("PENDING");
  const [approveTarget, setApproveTarget] = useState<Replacement | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const issuesQuery = useQuery({
    queryKey: ["committee-review", "issues", issueStatus],
    queryFn: () =>
      listCommitteeIssues({
        status: (issueStatus || undefined) as
          | components["schemas"]["CommitteeIssueStatus"]
          | undefined,
      }),
    enabled: tab === "issues",
  });
  const replacementsQuery = useQuery({
    queryKey: ["committee-review", "replacements", replacementStatus],
    queryFn: () =>
      listCommitteeReplacements({
        status: (replacementStatus || undefined) as
          | components["schemas"]["CommitteeReplacementStatus"]
          | undefined,
      }),
    enabled: tab === "replacements",
  });

  const issues: Issue[] = issuesQuery.data?.items ?? [];
  const replacements: Replacement[] = replacementsQuery.data?.items ?? [];

  const approveMutation = useMutation({
    mutationFn: (replacement: Replacement) =>
      approveCommitteeReplacement(replacement.id, {
        version: replacement.version,
        reason,
      }),
    onSuccess: () => {
      setApproveTarget(null);
      setReason("");
      setNotice(t("p27.review.approved"));
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const tabs: readonly TabItem<Tab>[] = [
    { value: "issues", label: t("p27.review.issues") },
    { value: "replacements", label: t("p27.review.replacements") },
  ];

  const loadError =
    tab === "issues"
      ? (issuesQuery.error as Error | null)
      : (replacementsQuery.error as Error | null);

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
        <Tabs
          id="committee-review-tabs"
          label={t("p27.review.title")}
          value={tab}
          onChange={(value) => {
            setTab(value);
            setNotice(null);
            setError(null);
          }}
          items={tabs}
        />
        <ActionFeedback error={error} notice={notice} />
        {loadError ? (
          <ProblemAlert
            error={loadError}
            message={t("p27.review.loadFailed")}
          />
        ) : null}
      </section>

      <section
        className="panel"
        id="committee-review-tabs-panel"
        role="tabpanel"
        aria-labelledby={`committee-review-tabs-${tab}`}
      >
        {tab === "issues" ? (
          <>
            <div className="panel-heading">
              <div>
                <h2>{t("p27.review.issues")}</h2>
              </div>
              <div className="filter-row">
                <label>
                  {t("p27.review.filterStatus")}
                  <select
                    value={issueStatus}
                    onChange={(event) => setIssueStatus(event.target.value)}
                  >
                    <option value="">{t("p27.review.allStatuses")}</option>
                    {ISSUE_STATUSES.map((status) => (
                      <option key={status} value={status}>
                        {t(`p27.issueStatus.${status}`)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
            {issues.length === 0 ? (
              <p className="panel-note-copy">{t("p27.review.noIssues")}</p>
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
                        <td>{issue.reason}</td>
                        <td>
                          {formatSchoolDate(
                            issue.created_at.slice(0, 10),
                            locale,
                          )}
                        </td>
                        <td>
                          <StatusBadge
                            status={issue.status}
                            label={t(`p27.issueStatus.${issue.status}`)}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        ) : (
          <>
            <div className="panel-heading">
              <div>
                <h2>{t("p27.review.replacements")}</h2>
              </div>
              <div className="filter-row">
                <label>
                  {t("p27.review.filterStatus")}
                  <select
                    value={replacementStatus}
                    onChange={(event) =>
                      setReplacementStatus(event.target.value)
                    }
                  >
                    <option value="">{t("p27.review.allStatuses")}</option>
                    {REPLACEMENT_STATUSES.map((status) => (
                      <option key={status} value={status}>
                        {t(`p27.replacementStatus.${status}`)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
            {replacements.length === 0 ? (
              <p className="panel-note-copy">
                {t("p27.review.noReplacements")}
              </p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>{t("p27.review.committee")}</th>
                      <th>{t("p27.review.member")}</th>
                      <th>{t("p27.review.scope")}</th>
                      <th>{t("p27.review.mode")}</th>
                      <th>{t("p27.review.status")}</th>
                      <th>{t("p27.review.actions")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {replacements.map((replacement) => (
                      <tr key={replacement.id}>
                        <td>
                          <strong>{replacement.thesis_title}</strong>
                          <span className="cell-subtitle">
                            {replacement.call_name}
                          </span>
                        </td>
                        <td>
                          {replacement.replaced_teacher_name ?? "—"}
                          {replacement.replaced_member_role
                            ? ` · ${t(
                                `p27.committeeRole.${replacement.replaced_member_role}`,
                              )}`
                            : ""}
                        </td>
                        <td>
                          {replacement.scope === "FULL_COMMITTEE"
                            ? t("p27.review.scopeFull")
                            : t("p27.review.scopeSingle")}
                        </td>
                        <td>
                          {replacement.mode === "PRE_SCHEDULING"
                            ? t("p27.review.modePreScheduling")
                            : replacement.mode === "POST_SCHEDULING_MOVABLE"
                              ? t("p27.review.modeMovable")
                              : t("p27.review.modeFixed")}
                        </td>
                        <td>
                          <StatusBadge
                            status={replacement.status}
                            label={t(
                              `p27.replacementStatus.${replacement.status}`,
                            )}
                          />
                        </td>
                        <td>
                          {replacement.status === "PENDING" ? (
                            <button
                              className="button button-small"
                              type="button"
                              onClick={() => {
                                setNotice(null);
                                setError(null);
                                setReason("");
                                setApproveTarget(replacement);
                              }}
                            >
                              {t("p27.review.review")}
                            </button>
                          ) : (
                            "—"
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </section>

      {approveTarget ? (
        <Drawer
          titleId="committee-approve-title"
          title={t("p27.review.approveTitle")}
          description={t("p27.review.approveDescription")}
          onClose={() => setApproveTarget(null)}
          onSubmit={(event) => {
            event.preventDefault();
            if (!reason.trim()) {
              setError(new Error(t("p27.scheduling.reasonRequired")));
              return;
            }
            setError(null);
            approveMutation.mutate(approveTarget);
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setApproveTarget(null)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button"
                type="submit"
                disabled={approveMutation.isPending}
              >
                {approveMutation.isPending
                  ? t("common.saving")
                  : t("p27.review.approve")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {approveTarget.thesis_title} · {approveTarget.call_name}
          </p>
          <dl className="thesis-fact-grid">
            <div>
              <dt>{t("p27.review.scope")}</dt>
              <dd>
                {approveTarget.scope === "FULL_COMMITTEE"
                  ? t("p27.review.scopeFull")
                  : t("p27.review.scopeSingle")}
              </dd>
            </div>
            <div>
              <dt>{t("p27.review.mode")}</dt>
              <dd>
                {approveTarget.mode === "PRE_SCHEDULING"
                  ? t("p27.review.modePreScheduling")
                  : approveTarget.mode === "POST_SCHEDULING_MOVABLE"
                    ? t("p27.review.modeMovable")
                    : t("p27.review.modeFixed")}
              </dd>
            </div>
          </dl>
          <label>
            {t("p27.review.decisionReason")}
            <textarea
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              required
            />
          </label>
          <ActionFeedback
            error={error}
            errorMessage={t("p27.review.failed")}
          />
        </Drawer>
      ) : null}
    </div>
  );
}
