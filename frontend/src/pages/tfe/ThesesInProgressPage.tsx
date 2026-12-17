import { Fragment } from "react";
import { Link } from "react-router-dom";

import type { components } from "../../api/schema";
import { CountChip } from "../../components/CountChip";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useI18n } from "../../i18n";
import {
  CALL_KIND_KEYS,
  MODALITY_KEYS,
  SUPERVISOR_KEYS,
  VISIBLE_STATE_KEYS,
} from "../../i18n/labels";
import type { TranslationKey } from "../../i18n/resources";
import {
  formatClock,
  formatSchoolDate,
} from "../../i18n/format";
import { useThesesInfinite } from "../../features/tfe/queries";
import { LoadMore, ResourceTable } from "../foundation/shared";

type ThesisOverview = components["schemas"]["ThesisOverviewRead"];
type ThesisVisibleState = components["schemas"]["ThesisVisibleState"];

type GroupKey =
  | "AGREEMENT"
  | "ENROLMENT"
  | "REVIEW"
  | "APPROVED"
  | "DEFENDED";

const GROUPS: { key: GroupKey; titleKey: TranslationKey; order: number }[] = [
  {
    key: "AGREEMENT",
    titleKey: "tfe.progress.groupAgreement",
    order: 0,
  },
  {
    key: "ENROLMENT",
    titleKey: "tfe.progress.groupEnrolment",
    order: 1,
  },
  { key: "REVIEW", titleKey: "tfe.progress.groupReview", order: 2 },
  { key: "APPROVED", titleKey: "tfe.progress.groupApproved", order: 3 },
  { key: "DEFENDED", titleKey: "tfe.progress.groupDefended", order: 4 },
];

function groupForState(state: ThesisVisibleState): GroupKey | null {
  switch (state) {
    case "STUDENT_AGREEMENT_PENDING":
    case "AWAITING_INSCRIPTION":
      return "AGREEMENT";
    case "ENROLMENT_PENDING":
    case "SUBMISSION_PENDING":
      return "ENROLMENT";
    case "UNDER_REVIEW":
      return "REVIEW";
    case "APPROVED_FOR_DEFENCE":
      return "APPROVED";
    case "DEFENDED":
      return "DEFENDED";
    case "CLOSED":
      return null;
  }
}

export function ThesesInProgressPage() {
  const { t, locale } = useI18n();
  const thesesQuery = useThesesInfinite("MINE", { limit: 50 });
  const loadedTheses =
    thesesQuery.data?.pages.flatMap((page) => page.items) ?? [];
  const theses = loadedTheses.filter((thesis) => thesis.progress_visible);
  const totalTheses = thesesQuery.data?.pages[0]?.total ?? 0;
  const coAdvised = theses.filter(
    (thesis) => thesis.your_role === "CO_ADVISOR",
  ).length;
  const groups = GROUPS.map((group) => ({
    ...group,
    theses: theses.filter((thesis) => groupForState(thesis.visible_state) === group.key),
  })).filter((group) => group.theses.length > 0);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.progress.kicker")}</p>
            <h2>{t("tfe.progress.section")}</h2>
            <p className="panel-note-copy">{t("tfe.progress.lede")}</p>
            {theses.length > 0 ? (
              <p className="panel-note-copy">
                {t("tfe.progress.summary", { count: theses.length })}
                {coAdvised > 0
                  ? ` ${t("tfe.progress.coAdvisedCount", { count: coAdvised })}`
                  : ""}
              </p>
            ) : null}
          </div>
        </div>
        {thesesQuery.isError ? (
          <ProblemAlert
            error={thesesQuery.error}
            message={t("tfe.progress.loadFailed")}
          />
        ) : null}
        {thesesQuery.isPending ? (
          <p className="loading-line">{t("common.loading")}</p>
        ) : null}
        {!thesesQuery.isPending && theses.length === 0 ? (
          <p className="empty-state">{t("tfe.progress.empty")}</p>
        ) : null}
        {groups.length > 0 ? (
          <ResourceTable
            responsive
            headers={[
              t("tfe.progress.thesis"),
              t("tfe.progress.student"),
              t("tfe.progress.degrees"),
              t("tfe.progress.role"),
              t("tfe.progress.visibleState"),
              t("tfe.progress.committee"),
              t("tfe.progress.defence"),
              t("tfe.progress.action"),
            ]}
          >
            {groups.map((group) => (
              <Fragment key={group.key}>
                <tr className="request-topic-row progress-group-row">
                  <th colSpan={8} scope="colgroup">
                    <div className="progress-group-head">
                      <h3 id={`group-${group.key}`}>{t(group.titleKey)}</h3>
                      <CountChip count={group.theses.length} />
                    </div>
                  </th>
                </tr>
                {group.theses.map((thesis: ThesisOverview) => (
                  <tr key={thesis.id}>
                    <td data-label={t("tfe.progress.thesis")}>
                      <Link className="cell-link" to={`/theses/${thesis.id}`}>
                        {thesis.title}
                      </Link>
                      <span className="cell-subtitle">
                        {t(MODALITY_KEYS[thesis.modality])}
                      </span>
                    </td>
                    <td data-label={t("tfe.progress.student")}>
                      <span title={thesis.student_name}>
                        {thesis.student_short_name}
                      </span>
                      <span className="cell-subtitle">
                        <a href={`mailto:${thesis.student_email}`}>
                          {thesis.student_email}
                        </a>
                      </span>
                    </td>
                    <td data-label={t("tfe.progress.degrees")}>
                      {thesis.degree_codes.join(" · ")}
                    </td>
                    <td data-label={t("tfe.progress.role")}>
                      {thesis.your_role ? (
                        <span
                          className={`role-tag${thesis.your_role === "CO_ADVISOR" ? " is-readonly" : ""}`}
                        >
                          {t(SUPERVISOR_KEYS[thesis.your_role])}
                        </span>
                      ) : (
                        <span className="muted">
                          {t("tfe.progress.roleOther")}
                        </span>
                      )}
                    </td>
                    <td data-label={t("tfe.progress.visibleState")}>
                      <StatusBadge
                        status={thesis.visible_state}
                        label={t(VISIBLE_STATE_KEYS[thesis.visible_state])}
                      />
                      <span className="cell-subtitle">
                        {thesis.call_kind
                          ? t("tfe.progress.call", {
                              call: t(CALL_KIND_KEYS[thesis.call_kind]),
                            })
                          : "-"}
                      </span>
                      {thesis.your_role === "CO_ADVISOR" ? (
                        <span className="cell-subtitle">
                          {t("tfe.progress.readOnly")}
                        </span>
                      ) : null}
                    </td>
                    <td data-label={t("tfe.progress.committee")}>
                      {thesis.committee ? (
                        <>
                          <strong>{t("tfe.progress.appointed")}</strong>
                          <span className="cell-subtitle">
                            {t("tfe.progress.memberCount", {
                              count: thesis.committee.member_count,
                            })}
                          </span>
                        </>
                      ) : (
                        <span className="muted">
                          {t("tfe.progress.notAppointed")}
                        </span>
                      )}
                    </td>
                    <td data-label={t("tfe.progress.defence")}>
                      {thesis.defence ? (
                        <>
                          <StatusBadge status={thesis.defence.state} />
                          <span className="cell-subtitle">
                            {formatSchoolDate(thesis.defence.slot_date, locale)}
                          </span>
                          <span className="cell-subtitle">
                            {formatClock(thesis.defence.start_time)} –{" "}
                            {formatClock(thesis.defence.end_time)} ·{" "}
                            {thesis.defence.room_name}
                          </span>
                        </>
                      ) : (
                        <span className="muted">
                          {t("tfe.progress.notScheduled")}
                        </span>
                      )}
                    </td>
                    <td
                      className="row-actions-cell"
                      data-label={t("tfe.progress.action")}
                    >
                      <div className="row-actions">
                        <Link
                          className="row-icon-link"
                          to={`/theses/${thesis.id}`}
                          aria-label={t("tfe.progress.openThesis", {
                            title: thesis.title,
                          })}
                          title={t("tfe.progress.openThesis", {
                            title: thesis.title,
                          })}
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
                      </div>
                    </td>
                  </tr>
                ))}
              </Fragment>
            ))}
          </ResourceTable>
        ) : null}
        <LoadMore
          total={totalTheses}
          loaded={loadedTheses.length}
          busy={thesesQuery.isFetchingNextPage}
          onLoadMore={() => void thesesQuery.fetchNextPage()}
        />
      </section>
    </div>
  );
}
