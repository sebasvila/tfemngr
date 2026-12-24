import { useQueryClient } from "@tanstack/react-query";
import { Fragment, useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { CountChip } from "../../components/CountChip";
import { ProblemAlert } from "../../components/ProblemAlert";
import { RowActions, type RowAction } from "../../components/RowActions";
import { StatusBadge } from "../../components/StatusBadge";
import { TopicDetailButton } from "../../components/TopicDetailButton";
import { LocalizedError } from "../../errors";
import {
  acceptTopicRequest,
  rejectTopicRequest,
  withdrawTopicRequest,
} from "../../features/tfe/api";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { useTopic, useTopicRequestsInfinite } from "../../features/tfe/queries";
import { AbstractDrawer } from "./topics/AbstractDrawer";
import { LoadMore, ResourceTable } from "../foundation/shared";

type TopicRequest = components["schemas"]["TopicRequestRead"];

const REQUEST_ORDER: Record<TopicRequest["status"], number> = {
  ACCEPTED: 0,
  PENDING: 1,
  REJECTED: 2,
  CANCELLED: 3,
};

type TopicGroup = {
  topicId: string;
  topicTitle: string;
  requests: TopicRequest[];
  latest: string;
  oldestPending: string | null;
};

function isTeacherRole(roles: string[]): boolean {
  return roles.includes("TEACHER");
}

function groupRequests(requests: TopicRequest[]): TopicGroup[] {
  const groups = new Map<string, TopicGroup>();
  for (const request of requests) {
    const existing = groups.get(request.topic_id);
    if (existing) {
      existing.requests.push(request);
      if (request.updated_at > existing.latest) {
        existing.latest = request.updated_at;
      }
      if (
        request.status === "PENDING" &&
        (existing.oldestPending === null || request.created_at < existing.oldestPending)
      ) {
        existing.oldestPending = request.created_at;
      }
    } else {
      groups.set(request.topic_id, {
        topicId: request.topic_id,
        topicTitle: request.topic_title,
        requests: [request],
        latest: request.updated_at,
        oldestPending: request.status === "PENDING" ? request.created_at : null,
      });
    }
  }
  return Array.from(groups.values())
    .map((group) => ({
      ...group,
      requests: [...group.requests].sort(
        (left, right) =>
          REQUEST_ORDER[left.status] - REQUEST_ORDER[right.status] ||
          right.updated_at.localeCompare(left.updated_at),
      ),
    }))
    .sort((left, right) => {
      const oldestLeft = left.oldestPending;
      const oldestRight = right.oldestPending;
      if (oldestLeft && oldestRight) return oldestLeft.localeCompare(oldestRight);
      if (oldestLeft) return -1;
      if (oldestRight) return 1;
      return right.latest.localeCompare(left.latest);
    });
}

function ThesisCell({
  request,
  studentView,
}: {
  request: TopicRequest;
  studentView: boolean;
}) {
  const { t } = useI18n();
  if (!request.thesis_id || !request.thesis_status) {
    if (request.status === "PENDING") {
      return <span className="muted">{t("tfe.requests.noThesis")}</span>;
    }
    return (
      <span className="status-badge status-badge-neutral">
        {t("tfe.requests.closedNoThesis")}
      </span>
    );
  }
  if (request.thesis_status === "DRAFT") {
    return (
      <>
        <span className="status-badge status-badge-pending">
          {studentView
            ? t("tfe.requests.thesisAwaitingYou")
            : t("tfe.requests.thesisAwaitingStudent")}
        </span>
        {studentView ? (
          <span className="cell-subtitle">{t("tfe.requests.thesisDraftReady")}</span>
        ) : null}
      </>
    );
  }
  if (request.thesis_registrar_rejection && studentView) {
    return (
      <>
        <span className="status-badge status-badge-error">
          {t("tfe.requests.thesisRejected")}
        </span>
        <span className="cell-subtitle">{t("tfe.requests.registrarRejected")}</span>
      </>
    );
  }
  if (request.thesis_registrar_rejection) {
    return (
      <span className="status-badge status-badge-error">
        {t("tfe.requests.thesisRejected")}
      </span>
    );
  }
  return <StatusBadge status={request.thesis_status} />;
}

export function RequestsPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(() =>
    (location.state as { notice?: string } | null)?.notice === "requestSent"
      ? t("tfe.student.requestSent")
      : null,
  );
  const [confirming, setConfirming] = useState<{
    kind: "reject" | "withdraw";
    request: TopicRequest;
  } | null>(null);
  const [topicDetailId, setTopicDetailId] = useState<string | null>(null);
  const roles = session?.user.roles ?? [];
  const ownEmail = session?.user.email.toLowerCase();
  const isTeacher = session ? isTeacherRole(roles) : false;
  const isStudent = roles.includes("STUDENT");
  const teacherView = isTeacher || !isStudent;
  const requestedTopic = new URLSearchParams(location.search).get("topic");
  const legacyHistory =
    location.pathname === "/requests" && Boolean(requestedTopic) && isTeacher;
  const historyMode =
    location.pathname === "/topics/assigned/requests" || legacyHistory;
  const topicFilter = historyMode ? requestedTopic : null;

  const requestsQuery = useTopicRequestsInfinite(
    isTeacher ? "TEACHER" : "STUDENT",
    {
      topicId: topicFilter ?? undefined,
      status: teacherView && !historyMode ? "PENDING" : undefined,
      topicStatus: teacherView && !historyMode ? "OPEN" : undefined,
      limit: 50,
    },
  );
  const topicQuery = useTopic(topicDetailId ?? "", {
    enabled: Boolean(topicDetailId),
  });
  const allRequests =
    requestsQuery.data?.pages.flatMap((page) => page.items) ?? [];
  const requestTotal = requestsQuery.data?.pages[0]?.total ?? 0;
  // The catalogue hands over its confirmation; drop it so a reload does not repeat it.
  useEffect(() => {
    if ((location.state as { notice?: string } | null)?.notice) {
      navigate(`${location.pathname}${location.search}`, { replace: true, state: null });
    }
  }, [location.pathname, location.search, location.state, navigate]);
  if (legacyHistory && requestedTopic) {
    return (
      <Navigate
        to={`/topics/assigned/requests?topic=${encodeURIComponent(requestedTopic)}`}
        replace
      />
    );
  }
  if (historyMode && !requestedTopic) {
    return <Navigate to="/topics?tab=assigned" replace />;
  }
  const pendingDecisions =
    teacherView && !historyMode
      ? requestTotal
      : allRequests.filter(
          (request) =>
            request.status === "PENDING" && request.topic_status === "OPEN",
        ).length;
  // The teacher inbox is a queue: decided requests belong to their assigned
  // topic and leave it. The nested history view is scoped to one topic by the
  // query and keeps every request, whatever its state.
  const requests = historyMode
    ? allRequests
    : teacherView
      ? allRequests.filter(
          (request) =>
            request.status === "PENDING" && request.topic_status === "OPEN",
        )
      : allRequests;
  const requestGroups = teacherView ? groupRequests(requests) : [];
  const headers = teacherView
    ? [
        t("tfe.requests.student"),
        t("tfe.requests.degree"),
        t("tfe.requests.request"),
        t("tfe.requests.requested"),
        t("common.actions"),
      ]
    : [
        t("tfe.requests.topic"),
        t("tfe.requests.degree"),
        t("tfe.requests.request"),
        t("tfe.requests.requested"),
        t("tfe.requests.thesis"),
        t("common.actions"),
      ];

  async function decide(request: TopicRequest, decision: "accept" | "reject") {
    setBusyId(request.id);
    setError(null);
    setNotice(null);
    try {
      if (decision === "accept") {
        await acceptTopicRequest(request.id);
      } else {
        await rejectTopicRequest(request.id);
      }
      setNotice(t(decision === "accept" ? "tfe.requests.accepted" : "tfe.requests.rejected"));
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
  }

  async function withdraw(request: TopicRequest) {
    setBusyId(request.id);
    setError(null);
    setNotice(null);
    try {
      await withdrawTopicRequest(request.id);
      setNotice(t("tfe.requests.withdrawn"));
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
  }

  function renderRequestRow(request: TopicRequest) {
    const assignedOther =
      request.status === "PENDING" && request.topic_status === "ASSIGNED";
    const closedThesis =
      request.thesis_status === "INSCRIBED" ||
      Boolean(request.thesis_registrar_rejection);
    if (teacherView && closedThesis && (assignedOther || request.status === "PENDING")) {
      return null;
    }
    const rowActions: RowAction[] = [];
    if (isTeacher && request.status === "PENDING" && request.topic_status === "OPEN") {
      rowActions.push({
        key: "accept",
        node: (
          <button
            className="button button-small button-secondary"
            type="button"
            disabled={busyId === request.id}
            onClick={() => void decide(request, "accept")}
          >
            {t("tfe.action.accept")}
          </button>
        ),
      });
    }
    if (isTeacher && request.status === "PENDING") {
      rowActions.push({
        key: "reject",
        node: (
          <button
            className="button button-small button-danger"
            type="button"
            disabled={busyId === request.id}
            onClick={() => setConfirming({ kind: "reject", request })}
          >
            {t("tfe.action.reject")}
          </button>
        ),
      });
    }
    if (!teacherView && request.status === "PENDING") {
      rowActions.push({
        key: "withdraw",
        node: (
          <button
            className="button button-small button-danger"
            type="button"
            disabled={busyId === request.id}
            onClick={() => setConfirming({ kind: "withdraw", request })}
          >
            {t("tfe.requests.withdraw")}
          </button>
        ),
      });
    }
    if (request.thesis_id && !(teacherView && historyMode)) {
      rowActions.push({
        key: "thesis",
        node: (
          <Link
            className="button button-small button-secondary"
            to={
              teacherView
                ? `/theses/${request.thesis_id}`
                : `/theses/${request.thesis_id}/workspace`
            }
          >
            {request.thesis_status === "DRAFT"
              ? t("tfe.requests.reviewThesis")
              : request.thesis_registrar_rejection
                ? t("tfe.requests.viewRejectedThesis")
                : teacherView
                  ? t("tfe.topic.openThesis")
                  : t("tfe.student.openThesis")}
          </Link>
        ),
      });
    }
    return (
      <tr key={request.id}>
        {teacherView ? (
          <td data-label={t("tfe.requests.student")}>
            <strong title={request.student_name}>
              {request.student_short_name}
            </strong>
            {request.student_email &&
            request.student_email.toLowerCase() !== ownEmail ? (
              <span className="cell-subtitle">
                <a href={`mailto:${request.student_email}`}>{request.student_email}</a>
              </span>
            ) : null}
          </td>
        ) : (
          <td data-label={t("tfe.requests.topic")}>
            <strong>{request.topic_title}</strong>
          </td>
        )}
        <td data-label={t("tfe.requests.degree")}>{request.degree_code}</td>
        <td data-label={t("tfe.requests.request")}>
          {request.closed_reason === "TOPIC_ASSIGNED_OTHER" ? (
            <>
              <span className="status-badge status-badge-neutral">
                {t("tfe.requests.closed")}
              </span>
              <span className="cell-subtitle">{t("tfe.requests.topicAssigned")}</span>
            </>
          ) : (
            <StatusBadge status={request.status} />
          )}
          {assignedOther ? (
            <span className="cell-subtitle">{t("tfe.requests.topicAssigned")}</span>
          ) : null}
        </td>
        <td data-label={t("tfe.requests.requested")}>
          <time dateTime={request.created_at}>
            {formatSchoolDateTime(request.created_at, locale)}
          </time>
        </td>
        {!teacherView ? (
          <td data-label={t("tfe.requests.thesis")}>
            <ThesisCell request={request} studentView />
          </td>
        ) : null}
        <td className="row-actions-cell" data-label={t("common.actions")}>
          <RowActions
            label={t("common.moreActionsFor", {
              name: teacherView ? request.student_name : request.topic_title,
            })}
            tooltip={t("common.moreActions")}
            actions={rowActions}
            inlineFrom={1000}
            trailing={
              !teacherView ? (
                <TopicDetailButton
                  label={t("tfe.topic.openDetails", {
                    title: request.topic_title,
                  })}
                  tooltip={t("tfe.topic.openDetailsTooltip")}
                  onClick={() => setTopicDetailId(request.topic_id)}
                />
              ) : undefined
            }
          />
        </td>
      </tr>
    );
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.requests.kicker")}</p>
            <p className="panel-note-copy">
              {topicFilter && allRequests.length > 0
                ? t("tfe.requests.topicFiltered", {
                    title:
                      allRequests.find((request) => request.topic_id === topicFilter)
                        ?.topic_title ?? "",
                  })
                : isTeacher
                  ? t("tfe.requests.teacherLede")
                  : t("tfe.requests.studentLede")}
            </p>
          </div>
          {historyMode ? (
            <div className="panel-heading-actions">
              <Link
                className="button button-small button-secondary"
                to="/topics?tab=assigned"
              >
                {t("tfe.requests.backAssigned")}
              </Link>
            </div>
          ) : null}
        </div>
        {error ? <ProblemAlert error={error} message={t("tfe.requests.actionFailed")} /> : null}
        {requestsQuery.isError ? <ProblemAlert error={requestsQuery.error} /> : null}
        {topicQuery.isError ? (
          <ProblemAlert
            error={topicQuery.error}
            message={t("tfe.requests.topicLoadFailed")}
          />
        ) : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {requestsQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!requestsQuery.isPending && requests.length === 0 ? (
          teacherView && !topicFilter ? (
            <div className="empty-state">
              <h3>{t("tfe.requests.inboxClearTitle")}</h3>
              <p>{t("tfe.requests.inboxClearBody")}</p>
            </div>
          ) : (
            <p className="empty-state">{t("tfe.requests.empty")}</p>
          )
        ) : null}
        {teacherView && !topicFilter && pendingDecisions > 0 ? (
          <p className="panel-note-copy">{t("tfe.requests.pendingHint")}</p>
        ) : null}
        {requests.length > 0 ? (
          <ResourceTable headers={headers} responsive>
            {teacherView
              ? requestGroups.map((group) => (
                  <Fragment key={group.topicId}>
                    <tr className="request-topic-row">
                      <th colSpan={headers.length} scope="colgroup">
                        <div className="request-topic-heading">
                          <strong>{group.topicTitle}</strong>
                          <CountChip count={group.requests.length} />
                        </div>
                      </th>
                    </tr>
                    {group.requests.map(renderRequestRow)}
                  </Fragment>
                ))
              : requests.map(renderRequestRow)}
          </ResourceTable>
        ) : null}
        <LoadMore
          total={requestTotal}
          loaded={allRequests.length}
          busy={requestsQuery.isFetchingNextPage}
          onLoadMore={() => void requestsQuery.fetchNextPage()}
        />
      </section>
      {confirming ? (
        <ConfirmDialog
          title={
            confirming.kind === "reject"
              ? t("tfe.requests.confirmRejectTitle", {
                  student: confirming.request.student_name,
                })
              : t("tfe.requests.confirmWithdrawTitle")
          }
          description={
            confirming.kind === "reject"
              ? t("tfe.requests.confirmRejectBody", {
                  student: confirming.request.student_name,
                  title: confirming.request.topic_title,
                })
              : t("tfe.requests.confirmWithdrawBody", {
                  title: confirming.request.topic_title,
                })
          }
          confirmLabel={
            confirming.kind === "reject"
              ? t("tfe.requests.confirmReject")
              : t("tfe.requests.withdraw")
          }
          busy={busyId === confirming.request.id}
          onCancel={() => setConfirming(null)}
          onConfirm={() => {
            const { kind, request } = confirming;
            void (kind === "reject" ? decide(request, "reject") : withdraw(request)).finally(
              () => setConfirming(null),
            );
          }}
        />
      ) : null}
      {topicQuery.data ? (
        <AbstractDrawer
          topic={topicQuery.data}
          onClose={() => setTopicDetailId(null)}
        />
      ) : null}
    </div>
  );
}
