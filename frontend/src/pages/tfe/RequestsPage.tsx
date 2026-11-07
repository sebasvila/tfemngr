import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { ResourceTable } from "../foundation/shared";

type TopicRequest = components["schemas"]["TopicRequestRead"];

function isTeacherRole(roles: string[]): boolean {
  return roles.includes("TEACHER");
}

export function RequestsPage() {
  const { session } = useAuth();
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const teacher = session ? isTeacherRole(session.user.roles) : false;

  const requestsQuery = useQuery({
    queryKey: ["tfe", "requests"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const requests = requestsQuery.data?.items ?? [];
  const studentHasActiveRequest = requests.some(
    (request) => request.status === "PENDING" || request.status === "ACCEPTED",
  );
  const canBrowseTopics = teacher || (requestsQuery.isSuccess && !studentHasActiveRequest);

  async function decide(request: TopicRequest, decision: "accept" | "reject") {
    setBusyId(request.id);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST(
          decision === "accept"
            ? "/api/v1/topic-requests/{request_id}/accept"
            : "/api/v1/topic-requests/{request_id}/reject",
          { params: { path: { request_id: request.id } } },
        ),
      );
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
      await unwrap(
        await api.POST("/api/v1/topic-requests/{request_id}/withdraw", {
          params: { path: { request_id: request.id } },
        }),
      );
      setNotice(t("tfe.requests.withdrawn"));
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
      await queryClient.invalidateQueries({ queryKey: ["home"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.requests.kicker")}</p>
            <h2>{teacher ? t("tfe.requests.teacherTitle") : t("tfe.requests.studentTitle")}</h2>
            <p className="panel-note-copy">
              {teacher ? t("tfe.requests.teacherLede") : t("tfe.requests.studentLede")}
            </p>
          </div>
          {canBrowseTopics ? (
            <Link className="button button-secondary" to="/topics">
              {t("tfe.requests.backToTopics")}
            </Link>
          ) : null}
        </div>
        {error ? <ProblemAlert error={error} message={t("tfe.requests.actionFailed")} /> : null}
        {requestsQuery.isError ? <ProblemAlert error={requestsQuery.error} /> : null}
        {notice ? <p className="form-success">{notice}</p> : null}
        {requestsQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!requestsQuery.isPending && requests.length === 0 ? (
          <p className="empty-state">{t("tfe.requests.empty")}</p>
        ) : null}
        {requests.length > 0 ? (
          <ResourceTable
            headers={[
              t("tfe.requests.topic"),
              ...(teacher ? [t("tfe.requests.student")] : []),
              t("tfe.requests.degree"),
              t("common.status"),
              t("common.actions"),
            ]}
          >
            {requests.map((request) => (
              <tr key={request.id}>
                <td data-label={t("tfe.requests.topic")}>
                  <strong>{request.topic_title}</strong>
                </td>
                {teacher ? (
                  <td data-label={t("tfe.requests.student")}>{request.student_name}</td>
                ) : null}
                <td data-label={t("tfe.requests.degree")}>{request.degree_code}</td>
                <td data-label={t("common.status")}>
                  <StatusBadge status={request.status} />
                  {request.status === "PENDING" && request.topic_status === "ASSIGNED" ? (
                    <span className="cell-subtitle">{t("tfe.requests.topicAssigned")}</span>
                  ) : null}
                  {request.thesis_status === "CANCELLED" ? (
                    <span className="cell-subtitle">
                      {t("tfe.requests.registrarRejected")}
                    </span>
                  ) : null}
                </td>
                <td data-label={t("common.actions")}>
                  <div className="row-actions">
                    {teacher && request.status === "PENDING" ? (
                      <>
                        {request.topic_status === "OPEN" ? (
                          <button
                            className="button button-small"
                            type="button"
                            disabled={busyId === request.id}
                            onClick={() => void decide(request, "accept")}
                          >
                            {t("tfe.action.accept")}
                          </button>
                        ) : null}
                        <button
                          className="button button-small button-danger"
                          type="button"
                          disabled={busyId === request.id}
                          onClick={() => void decide(request, "reject")}
                        >
                          {t("tfe.action.reject")}
                        </button>
                      </>
                    ) : null}
                    {!teacher && request.status === "PENDING" ? (
                      <button
                        className="button button-small button-secondary"
                        type="button"
                        disabled={busyId === request.id}
                        onClick={() => void withdraw(request)}
                      >
                        {t("tfe.requests.withdraw")}
                      </button>
                    ) : null}
                    {request.thesis_id ? (
                      <Link className="button button-small button-secondary" to={`/theses/${request.thesis_id}`}>
                        {request.thesis_status === "CANCELLED"
                          ? t("tfe.requests.viewRejectedThesis")
                          : t("tfe.student.openThesis")}
                      </Link>
                    ) : null}
                  </div>
                </td>
              </tr>
            ))}
          </ResourceTable>
        ) : null}
      </section>
    </div>
  );
}
