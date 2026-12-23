import { useDeferredValue, useRef, useState, type MouseEvent } from "react";
import { Link } from "react-router-dom";

import type { components } from "../../api/schema";
import { ActionFeedback } from "../../components/ActionFeedback";
import { Drawer } from "../../components/Drawer";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { useI18n } from "../../i18n";
import { formatClock, formatSchoolDate } from "../../i18n/format";
import { VISIBLE_STATE_KEYS } from "../../i18n/labels";
import {
  useCommitteeDefenceHistory,
  useCommitteeDefenceOverviewInfinite,
} from "../../features/tfe/queries";
import { LoadMore } from "../foundation/shared";
import type {
  CommitteeDefenceAppointmentFilter,
  CommitteeDefenceFilter,
} from "../../features/tfe/api";

type Row = components["schemas"]["CommitteeDefenceRowRead"];
type History = components["schemas"]["CommitteeDefenceHistoryRead"];
type Member = components["schemas"]["CommitteeDefenceMemberRead"];

type Filters = {
  search: string;
  degreeId: string;
  callId: string;
  committee: CommitteeDefenceFilter;
  appointment: CommitteeDefenceAppointmentFilter;
};

const EMPTY_FILTERS: Filters = {
  search: "",
  degreeId: "",
  callId: "",
  committee: "ANY",
  appointment: "ANY",
};

const ROLE_ABBRS: Record<Member["role"], string> = {
  PRESIDENT: "P",
  FIRST_VOCAL: "1V",
  SECOND_VOCAL: "2V",
};

const ROLE_KEYS = {
  PRESIDENT: "p27.committeeRole.PRESIDENT",
  FIRST_VOCAL: "p27.committeeRole.FIRST_VOCAL",
  SECOND_VOCAL: "p27.committeeRole.SECOND_VOCAL",
} as const;

function shortCall(kind: Row["call_kind"], t: ReturnType<typeof useI18n>["t"]) {
  return t(
    kind === "ADDITIONAL"
      ? "tfe.committeeDefence.callAdditionalShort"
      : "tfe.committeeDefence.callOrdinaryShort",
  );
}

function roleLabel(member: Member, t: ReturnType<typeof useI18n>["t"]) {
  return t(ROLE_KEYS[member.role]);
}

function appointmentDate(
  appointment: NonNullable<Row["appointment"]>,
  locale: ReturnType<typeof useI18n>["locale"],
) {
  return `${formatSchoolDate(appointment.slot_date, locale)} · ${formatClock(
    appointment.start_time,
  )}`;
}

function isAttention(row: Row) {
  return !row.committee || !row.appointment || row.appointment.state === "CANCELLED";
}

function HistoryIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="8" />
      <path d="M12 7v5l3 2" />
      <path d="M5 5v4h4" />
    </svg>
  );
}

function ThesisIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6 3h8l4 4v14H6z" />
      <path d="M14 3v4h4" />
      <path d="M9 12h6M9 16h6" />
    </svg>
  );
}

function CommitteeMembers({
  row,
  t,
}: {
  row: Row;
  t: ReturnType<typeof useI18n>["t"];
}) {
  if (!row.committee) {
    return <span className="committee-defence-empty">{t("tfe.committeeDefence.noCommittee")}</span>;
  }
  return (
    <div className="committee-defence-members">
      {row.committee.members.map((member) => (
        <div
          className="committee-defence-member"
          key={`${member.role}-${member.teacher_id}`}
          title={roleLabel(member, t)}
        >
          <span className="committee-defence-role" aria-label={roleLabel(member, t)}>
            {ROLE_ABBRS[member.role]}
          </span>
          <span className="committee-defence-member-name">{member.short_name}</span>
        </div>
      ))}
      {row.committee.members.length === 0 ? (
        <span className="committee-defence-empty">{t("tfe.committeeDefence.noCommittee")}</span>
      ) : null}
    </div>
  );
}

function AppointmentSummary({
  row,
  locale,
  t,
}: {
  row: Row;
  locale: ReturnType<typeof useI18n>["locale"];
  t: ReturnType<typeof useI18n>["t"];
}) {
  if (!row.appointment) {
    return <span className="committee-defence-empty">{t("tfe.committeeDefence.notScheduled")}</span>;
  }
  return (
    <div className="committee-defence-appointment">
      <span className="committee-defence-when">{appointmentDate(row.appointment, locale)}</span>
      <span className="committee-defence-room">{row.appointment.room_code}</span>
      <StatusBadge status={row.appointment.state} />
    </div>
  );
}

function Summary({
  summary,
  t,
}: {
  summary: components["schemas"]["CommitteeDefenceSummaryRead"];
  t: ReturnType<typeof useI18n>["t"];
}) {
  return (
    <div className="committee-defence-summary">
      <div>
        <span>{t("tfe.committeeDefence.summary.enrolled")}</span>
        <strong>{summary.enrolled}</strong>
      </div>
      <div>
        <span>{t("tfe.committeeDefence.summary.committeeAssigned")}</span>
        <strong>{summary.committee_assigned}</strong>
      </div>
      <div>
        <span>{t("tfe.committeeDefence.summary.defenceScheduled")}</span>
        <strong>{summary.defence_scheduled}</strong>
      </div>
      <div>
        <span>{t("tfe.committeeDefence.summary.needsAttention")}</span>
        <strong>{summary.needs_attention}</strong>
      </div>
    </div>
  );
}

function RowActions({
  row,
  onHistory,
  t,
}: {
  row: Row;
  onHistory: (event: MouseEvent<HTMLButtonElement>) => void;
  t: ReturnType<typeof useI18n>["t"];
}) {
  return (
    <div className="committee-defence-actions">
      <button
        className="overview-detail-link"
        type="button"
        onClick={onHistory}
        aria-label={t("tfe.committeeDefence.historyAction", { title: row.title })}
        title={t("tfe.committeeDefence.history")}
      >
        <HistoryIcon />
      </button>
      <Link
        className="overview-detail-link"
        to={`/theses/${row.thesis_id}?from=committee-defence`}
        aria-label={t("tfe.committeeDefence.openThesisAction", { title: row.title })}
        title={t("tfe.committeeDefence.openThesis")}
      >
        <ThesisIcon />
      </Link>
    </div>
  );
}

export function CommitteeDefenceOverviewPage() {
  const { t, locale } = useI18n();
  const mobile = useMediaQuery("(max-width: 980px)");
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const deferredSearch = useDeferredValue(filters.search);
  const [history, setHistory] = useState<Row | null>(null);
  const historyTriggerRef = useRef<HTMLElement | null>(null);

  const query = useCommitteeDefenceOverviewInfinite({
    search: deferredSearch,
    degreeId: filters.degreeId,
    callId: filters.callId,
    committee: filters.committee,
    appointment: filters.appointment,
    limit: 50,
  });
  const historyQuery = useCommitteeDefenceHistory(history?.thesis_id ?? "", {
    enabled: Boolean(history),
  });

  const rows = query.data?.pages.flatMap((page) => page.items) ?? [];
  const firstPage = query.data?.pages[0];
  const total = firstPage?.total ?? 0;
  const summary = firstPage?.summary;
  const degrees = firstPage?.degrees ?? [];
  const calls = firstPage?.calls ?? [];
  const hasFilters =
    Boolean(filters.search || filters.degreeId || filters.callId) ||
    filters.committee !== "ANY" ||
    filters.appointment !== "ANY";

  function openHistory(row: Row, event: MouseEvent<HTMLButtonElement>) {
    historyTriggerRef.current = event.currentTarget;
    setHistory(row);
  }

  return (
    <div className="page-stack committee-defence-page">
      <section className="panel" aria-labelledby="committee-defence-title">
        <div className="panel-heading committee-defence-head">
          <div>
            <p className="panel-kicker" id="committee-defence-title">
              {t("tfe.committeeDefence.kicker")}
            </p>
            <p className="panel-note-copy">{t("tfe.committeeDefence.lede")}</p>
          </div>
          <span className="committee-defence-read-only">
            {t("tfe.committeeDefence.readOnly")}
          </span>
        </div>

        <ActionFeedback
          error={query.isError ? query.error : null}
          errorMessage={t("tfe.committeeDefence.loadFailed")}
          busy={query.isPending}
        />

        <div className="filter-row overview-filter-row committee-defence-filters">
          <label className="overview-filter-search">
            <span>{t("tfe.committeeDefence.search")}</span>
            <input
              type="search"
              value={filters.search}
              placeholder={t("tfe.committeeDefence.searchPlaceholder")}
              onChange={(event) =>
                setFilters({ ...filters, search: event.target.value })
              }
            />
          </label>
          <label className="overview-filter-degree">
            <span>{t("tfe.committeeDefence.degree")}</span>
            <select
              value={filters.degreeId}
              onChange={(event) =>
                setFilters({ ...filters, degreeId: event.target.value })
              }
            >
              <option value="">{t("tfe.committeeDefence.allDegrees")}</option>
              {degrees.map((degree) => (
                <option key={degree.degree_id} value={degree.degree_id}>
                  {degree.code}
                </option>
              ))}
            </select>
          </label>
          <label className="overview-filter-call-term">
            <span>{t("tfe.committeeDefence.callTerm")}</span>
            <select
              value={filters.callId}
              onChange={(event) =>
                setFilters({ ...filters, callId: event.target.value })
              }
            >
              <option value="">{t("tfe.committeeDefence.allCalls")}</option>
              {calls.map((call) => (
                <option key={call.call_id} value={call.call_id}>
                  {shortCall(call.call_kind, t)} · {call.term_code} ·{" "}
                  {call.academic_year_code}
                </option>
              ))}
            </select>
          </label>
          <label className="overview-filter-committee">
            <span>{t("tfe.committeeDefence.committee")}</span>
            <select
              value={filters.committee}
              onChange={(event) =>
                setFilters({
                  ...filters,
                  committee: event.target.value as CommitteeDefenceFilter,
                })
              }
            >
              <option value="ANY">{t("tfe.committeeDefence.allCommittees")}</option>
              <option value="ASSIGNED">{t("tfe.committeeDefence.assigned")}</option>
              <option value="NONE">{t("tfe.committeeDefence.notAssigned")}</option>
            </select>
          </label>
          <label className="overview-filter-appointment">
            <span>{t("tfe.committeeDefence.appointment")}</span>
            <select
              value={filters.appointment}
              onChange={(event) =>
                setFilters({
                  ...filters,
                  appointment: event.target.value as CommitteeDefenceAppointmentFilter,
                })
              }
            >
              <option value="ANY">{t("tfe.committeeDefence.allAppointments")}</option>
              <option value="CONFIRMED">{t("status.CONFIRMED")}</option>
              <option value="PROVISIONAL">{t("status.PROVISIONAL")}</option>
              <option value="CANCELLED">{t("status.CANCELLED")}</option>
              <option value="NONE">{t("tfe.committeeDefence.notScheduled")}</option>
            </select>
          </label>
        </div>

        {summary ? (
          <>
            <Summary summary={summary} t={t} />
            <p className="committee-defence-summary-note">
              {t("tfe.committeeDefence.summary.note")}
            </p>
          </>
        ) : null}

        {!query.isPending && rows.length === 0 ? (
          <p className="empty-state">
            {hasFilters
              ? t("tfe.committeeDefence.noResults")
              : t("tfe.committeeDefence.empty")}
          </p>
        ) : null}

        {rows.length > 0 && !mobile ? (
          <div className="overview-table-wrap">
            <table className="data-table committee-defence-table">
              <thead>
                <tr>
                  <th scope="col" className="committee-defence-thesis-cell">
                    {t("tfe.committeeDefence.thesis")}
                  </th>
                  <th scope="col" className="committee-defence-student-cell">
                    {t("tfe.committeeDefence.student")}
                  </th>
                  <th scope="col" className="committee-defence-call-cell">
                    {t("tfe.committeeDefence.call")}
                  </th>
                  <th scope="col" className="committee-defence-committee-cell">
                    {t("tfe.committeeDefence.committee")}
                  </th>
                  <th scope="col" className="committee-defence-defence-cell">
                    {t("tfe.committeeDefence.defence")}
                  </th>
                  <th scope="col" className="committee-defence-actions-cell">
                    <span className="visually-hidden">
                      {t("tfe.committeeDefence.actions")}
                    </span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.thesis_id}>
                    <td className="committee-defence-thesis-cell">
                      <span className="committee-defence-thesis-title" title={row.title}>
                        {row.title}
                      </span>
                      <span className="committee-defence-thesis-state">
                        {t(VISIBLE_STATE_KEYS[row.visible_state])}
                      </span>
                    </td>
                    <td className="committee-defence-student-cell">
                      <span className="committee-defence-cell-main">{row.student_short_name}</span>
                      <span className="committee-defence-cell-sub">
                        {row.primary_degree_code ?? "—"}
                      </span>
                    </td>
                    <td className="committee-defence-call-cell">
                      <span className="committee-defence-cell-main">
                        {shortCall(row.call_kind, t)} ({row.term_code})
                      </span>
                      <span className="committee-defence-cell-sub">
                        {row.academic_year_code}
                      </span>
                    </td>
                    <td className="committee-defence-committee-cell">
                      <CommitteeMembers row={row} t={t} />
                    </td>
                    <td className="committee-defence-defence-cell">
                      <AppointmentSummary row={row} locale={locale} t={t} />
                    </td>
                    <td className="committee-defence-actions-cell">
                      <RowActions
                        row={row}
                        onHistory={(event) => openHistory(row, event)}
                        t={t}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}

        {rows.length > 0 && mobile ? (
          <div className="committee-defence-cards">
            {rows.map((row) => (
              <article
                className={`committee-defence-card${isAttention(row) ? " is-attention" : ""}`}
                key={row.thesis_id}
              >
                <div className="committee-defence-card-head">
                  <div>
                    <strong className="committee-defence-card-title">{row.title}</strong>
                    <span className="committee-defence-thesis-state">
                      {t(VISIBLE_STATE_KEYS[row.visible_state])}
                    </span>
                  </div>
                  <span className="committee-defence-card-degree">
                    {row.primary_degree_code ?? "—"}
                  </span>
                </div>
                <div className="committee-defence-card-meta">
                  <div>
                    <span>{t("tfe.committeeDefence.student")}</span>
                    <strong>{row.student_short_name}</strong>
                  </div>
                  <div>
                    <span>{t("tfe.committeeDefence.call")}</span>
                    <strong>
                      {shortCall(row.call_kind, t)} · {row.term_code} · {row.academic_year_code}
                    </strong>
                  </div>
                </div>
                <span className="committee-defence-card-label">
                  {t("tfe.committeeDefence.committee")}
                </span>
                <CommitteeMembers row={row} t={t} />
                <span className="committee-defence-card-label">
                  {t("tfe.committeeDefence.defence")}
                </span>
                <AppointmentSummary row={row} locale={locale} t={t} />
                <RowActions
                  row={row}
                  onHistory={(event) => openHistory(row, event)}
                  t={t}
                />
              </article>
            ))}
          </div>
        ) : null}
        <LoadMore
          total={total}
          loaded={rows.length}
          busy={query.isFetchingNextPage}
          onLoadMore={() => void query.fetchNextPage()}
        />
      </section>

      {history ? (
        <Drawer
          titleId="committee-defence-history-title"
          kicker={t("tfe.committeeDefence.history")}
          title={history.title}
          description={`${history.student_short_name} · ${history.primary_degree_code ?? "—"} · ${shortCall(
            history.call_kind,
            t,
          )} · ${history.term_code} · ${history.academic_year_code}`}
          onClose={() => setHistory(null)}
          triggerRef={historyTriggerRef}
          wide
          side="right"
          bodyClassName="committee-defence-history-body"
          footer={
            <div className="committee-defence-history-footer">
              <span>{t("tfe.committeeDefence.readOnlyNote")}</span>
              <Link
                className="button button-secondary button-small"
                to={`/theses/${history.thesis_id}?from=committee-defence`}
              >
                {t("tfe.committeeDefence.openThesis")}
              </Link>
            </div>
          }
        >
          {historyQuery.isPending ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : historyQuery.isError ? (
            <ProblemAlert
              error={historyQuery.error}
              message={t("tfe.committeeDefence.historyLoadFailed")}
            />
          ) : historyQuery.data ? (
            <HistoryContent history={historyQuery.data} locale={locale} t={t} />
          ) : null}
        </Drawer>
      ) : null}
    </div>
  );
}

function HistoryContent({
  history,
  locale,
  t,
}: {
  history: History;
  locale: ReturnType<typeof useI18n>["locale"];
  t: ReturnType<typeof useI18n>["t"];
}) {
  return (
    <div className="committee-defence-history">
      <section>
        <h3>{t("tfe.committeeDefence.committeeHistory")}</h3>
        {history.committees.length === 0 ? (
          <p className="committee-defence-empty">
            {t("tfe.committeeDefence.noCommitteeHistory")}
          </p>
        ) : (
          <div className="committee-defence-history-list">
            {history.committees.map((committee) => (
              <article className="committee-defence-history-version" key={committee.id}>
                <div className="committee-defence-history-version-head">
                  <StatusBadge status={committee.status} />
                  <span>{formatSchoolDate(committee.created_at.slice(0, 10), locale)}</span>
                </div>
                <div className="committee-defence-members">
                  {committee.members.map((member) => (
                    <div
                      className="committee-defence-member"
                      key={`${member.role}-${member.teacher_id}`}
                      title={roleLabel(member, t)}
                    >
                      <span className="committee-defence-role">
                        {ROLE_ABBRS[member.role]}
                      </span>
                      <span className="committee-defence-member-name">
                        {member.display_name}
                      </span>
                    </div>
                  ))}
                </div>
              </article>
            ))}
          </div>
        )}

        {history.replacements.length > 0 ? (
          <>
            <h4>{t("tfe.committeeDefence.replacements")}</h4>
            <ol className="committee-defence-timeline">
              {history.replacements.map((replacement) => (
                <li key={replacement.id}>
                  <span className="committee-defence-timeline-date">
                    {formatSchoolDate(replacement.created_at.slice(0, 10), locale)}
                  </span>
                  <div>
                    <strong>{t("tfe.committeeDefence.replacement")}</strong>
                    <p>
                      {replacement.replaced_member_name ??
                        (replacement.replaced_member_role
                          ? t(ROLE_KEYS[replacement.replaced_member_role])
                          : "—")}
                      {replacement.requested_teacher_name
                        ? ` → ${replacement.requested_teacher_name}`
                        : ""}
                    </p>
                    <small className="readonly-text">{replacement.reason}</small>
                  </div>
                </li>
              ))}
            </ol>
          </>
        ) : null}
      </section>

      <section>
        <h3>{t("tfe.committeeDefence.appointmentHistory")}</h3>
        {history.appointments.length === 0 ? (
          <p className="committee-defence-empty">
            {t("tfe.committeeDefence.noAppointmentHistory")}
          </p>
        ) : (
          <ol className="committee-defence-timeline">
            {history.appointments.map((appointment) => (
              <li key={appointment.id}>
                <span className="committee-defence-timeline-date">
                  {formatSchoolDate(appointment.slot_date, locale)}
                </span>
                <div>
                  <strong>
                    {appointmentDate(appointment, locale)} · {appointment.room_code}
                  </strong>
                  <div className="committee-defence-timeline-status">
                    <StatusBadge status={appointment.state} />
                    <span>{appointment.call_code}</span>
                  </div>
                  {appointment.cancel_reason ? (
                    <small className="readonly-text">{appointment.cancel_reason}</small>
                  ) : null}
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
