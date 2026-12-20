import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { ProblemAlert } from "../../components/ProblemAlert";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { listApproverSubmissions } from "../../features/reviews/api";
import { Pagination, ResourceTable } from "../foundation/shared";

export function ApproverSubmissionsPage() {
  const { t, locale } = useI18n();
  const [offset, setOffset] = useState(0);
  const limit = 25;
  const query = useQuery({
    queryKey: ["approver", "submissions", limit, offset],
    queryFn: () => listApproverSubmissions({ limit, offset }),
    placeholderData: (previous) => previous,
  });
  const items = query.data?.items ?? [];

  return (
    <div className="page-stack approver-queue-page">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.approver.queueKicker")}</p>
            <h2>{t("p35.approver.queueTitle")}</h2>
            <p className="panel-note-copy">{t("p35.approver.queueDescription")}</p>
          </div>
        </div>
        {query.isError ? (
          <ProblemAlert
            error={query.error as Error}
            message={t("p35.approver.loadFailed")}
          />
        ) : null}
        {query.isPending ? (
          <p className="loading-line" role="status">{t("common.loading")}</p>
        ) : null}
        {!query.isPending && !query.isError && items.length === 0 ? (
          <p className="empty-state">{t("p35.approver.empty")}</p>
        ) : null}
        {items.length > 0 ? (
          <ResourceTable
            responsive
            headers={[
              t("p35.approver.thesis"),
              t("p35.approver.student"),
              t("p35.approver.degree"),
              t("p35.approver.call"),
              t("p35.approver.deadline"),
              t("p35.approver.version"),
              t("p35.approver.checks"),
              t("p35.approver.evaluation"),
              t("p35.approver.notice"),
              t("p35.common.actions"),
            ]}
          >
            {items.map((item) => (
              <tr key={item.submission_version_id}>
                <td data-label={t("p35.approver.thesis")}>
                  <strong>{item.thesis_title}</strong>
                  <span className="cell-subtitle">
                    {item.call_kind === "ADDITIONAL"
                      ? t("reference.call.additional")
                      : t("reference.call.ordinary")}
                  </span>
                </td>
                <td data-label={t("p35.approver.student")}>
                  {item.student_display_name}
                </td>
                <td data-label={t("p35.approver.degree")}>
                  {item.degree_code}
                </td>
                <td data-label={t("p35.approver.call")}>
                  {item.call_code}
                </td>
                <td data-label={t("p35.approver.deadline")}>
                  {formatSchoolDateTime(item.submission_deadline, locale)}
                </td>
                <td data-label={t("p35.approver.version")}>
                  v{item.version_number}
                </td>
                <td data-label={t("p35.approver.checks")}>
                  <span
                    className={`status-badge ${
                      item.checks_complete
                        ? "status-badge-ok"
                        : "status-badge-pending"
                    }`}
                  >
                    {item.checks_complete
                      ? t("p35.approver.complete")
                      : t("p35.approver.incomplete")}
                  </span>
                </td>
                <td data-label={t("p35.approver.evaluation")}>
                  {item.evaluation_status
                    ? t(`p35.approver.evalStatus.${item.evaluation_status}`)
                    : t("p35.approver.evalStatus.NONE")}
                </td>
                <td data-label={t("p35.approver.notice")}>
                  {item.private_notice_present
                    ? t("p35.approver.present")
                    : t("p35.approver.absent")}
                </td>
                <td
                  className="row-actions-cell"
                  data-label={t("p35.common.actions")}
                >
                  <Link
                    className="button button-secondary button-small"
                    to={`/approver/submissions/${item.submission_version_id}`}
                    aria-label={t("p35.approver.openReviewFor", {
                      student: item.student_display_name,
                    })}
                  >
                    {t("p35.approver.openReview")}
                  </Link>
                </td>
              </tr>
            ))}
          </ResourceTable>
        ) : null}
        {query.data ? (
          <Pagination
            total={query.data.total}
            limit={limit}
            offset={offset}
            onChange={setOffset}
          />
        ) : null}
      </section>
    </div>
  );
}
