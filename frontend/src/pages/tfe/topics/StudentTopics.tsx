import { useQueryClient } from "@tanstack/react-query";
import { lazy, useDeferredValue, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

import { ActionFeedback } from "../../../components/ActionFeedback";
import { ConfidentialityBadge } from "../../../components/ConfidentialityBadge";
import { ConfirmDialog } from "../../../components/ConfirmDialog";
import { markdownExcerpt } from "../../../components/markdown";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { StatusBadge } from "../../../components/StatusBadge";
import { LocalizedError } from "../../../errors";
import { requestTopic as requestTopicRequest } from "../../../features/tfe/api";
import {
  useStudentTopics,
  useTopicRequests,
} from "../../../features/tfe/queries";
import { useI18n } from "../../../i18n";
import { MODALITY_KEYS } from "../../../i18n/labels";
import { Pagination, ResourceTable } from "../../foundation/shared";
import { DrawerBoundary } from "./DrawerBoundary";
import {
  REQUEST_STATE_REASON,
  findActiveRequest,
  groupRequestsByTopic,
} from "./requestState";
import { TopicSupervisors } from "./TopicSupervisors";
import type { Topic, TopicRequest } from "./topicTypes";

const AbstractDrawer = lazy(() =>
  import("./AbstractDrawer").then((module) => ({
    default: module.AbstractDrawer,
  })),
);

export function StudentTopics() {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [abstractTopic, setAbstractTopic] = useState<Topic | null>(null);
  const [requestTarget, setRequestTarget] = useState<Topic | null>(null);
  const [requestSent, setRequestSent] = useState(false);
  const [searchInput, setSearchInput] = useState("");
  const [offset, setOffset] = useState(0);
  const search = useDeferredValue(searchInput.trim());

  useEffect(() => {
    setOffset(0);
  }, [search]);

  const requestsQuery = useTopicRequests("STUDENT");
  const requests: TopicRequest[] = requestsQuery.data?.items ?? [];
  const activeRequest = findActiveRequest(requests);
  const topicsQuery = useStudentTopics({
    enabled: requestsQuery.isSuccess && !activeRequest,
    search,
    limit: 25,
    offset,
  });
  const topics = topicsQuery.data?.items ?? [];
  const topicTotal = topicsQuery.data?.total ?? 0;
  const requestByTopic = groupRequestsByTopic(requests);

  async function requestTopic(topic: Topic) {
    setBusyId(topic.id);
    setError(null);
    setNotice(null);
    try {
      await requestTopicRequest(topic.id);
      setNotice(t("tfe.student.requestSent"));
      setRequestSent(true);
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.actionFailed")),
      );
    } finally {
      setBusyId(null);
    }
  }

  if (requestsQuery.isPending) {
    return (
      <div className="page-stack">
        <p className="loading-line">{t("common.loading")}</p>
      </div>
    );
  }
  if (requestsQuery.isError) {
    return (
      <div className="page-stack">
        <ProblemAlert
          error={requestsQuery.error}
          message={t("tfe.student.loadFailed")}
        />
      </div>
    );
  }
  if (activeRequest) {
    // A request sent from here hides the catalogue, so its confirmation is
    // shown on the requests page instead.
    return (
      <Navigate
        to={
          activeRequest.thesis_id
            ? `/theses/${activeRequest.thesis_id}/workspace`
            : "/requests"
        }
        replace
        state={requestSent ? { notice: "requestSent" } : undefined}
      />
    );
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.student.kicker")}</p>
            <p className="panel-note-copy">{t("tfe.student.lede")}</p>
          </div>
        </div>
        <div className="filter-row">
          <label>
            <span>{t("tfe.overview.search")}</span>
            <input
              type="search"
              value={searchInput}
              placeholder={t("tfe.student.searchPlaceholder")}
              onChange={(event) => setSearchInput(event.target.value)}
            />
          </label>
        </div>
        <ActionFeedback
          error={error}
          errorMessage={t("tfe.student.requestFailed")}
          notice={notice}
          busy={topicsQuery.isPending}
        />
        {!topicsQuery.isPending && topics.length === 0 ? (
          <p className="empty-state">
            {search
              ? t("tfe.student.noSearchResults")
              : t("tfe.student.empty")}
          </p>
        ) : null}
        {topics.length > 0 ? (
          <ResourceTable
            responsive
            headers={[
              t("tfe.column.topic"),
              t("tfe.column.modality"),
              t("tfe.column.degrees"),
              t("tfe.column.confidentiality"),
              t("common.actions"),
            ]}
          >
            {topics.map((topic) => {
              const previousRequest = requestByTopic.get(topic.id);
              return (
                <tr key={topic.id}>
                  <td data-label={t("tfe.column.topic")}>
                    <strong>{topic.title}</strong>
                    <TopicSupervisors topic={topic} compact />
                    <button
                      className="abstract-preview"
                      type="button"
                      aria-label={t("tfe.abstract.openNamed", {
                        title: topic.title,
                      })}
                      title={t("tfe.abstract.open")}
                      onClick={() => setAbstractTopic(topic)}
                    >
                      {markdownExcerpt(topic.abstract)}
                    </button>
                  </td>
                  <td data-label={t("tfe.column.modality")}>
                    {t(MODALITY_KEYS[topic.modality])}
                  </td>
                  <td data-label={t("tfe.column.degrees")}>
                    {topic.degrees.map((degree) => degree.code).join(" · ")}
                  </td>
                  <td data-label={t("tfe.column.confidentiality")}>
                    <ConfidentialityBadge
                      status={topic.confidentiality?.status ?? null}
                      months={topic.confidentiality?.window_months ?? null}
                    />
                  </td>
                  <td
                    className="row-actions-cell"
                    data-label={t("common.actions")}
                  >
                    {previousRequest ? (
                      <span className="status-cell">
                        {previousRequest.status === "CANCELLED" ? (
                          <span className="status-badge status-badge-neutral">
                            {t("tfe.student.requestWithdrawn")}
                          </span>
                        ) : (
                          <StatusBadge status={previousRequest.status} />
                        )}
                        <span className="cell-subtitle">
                          {t(REQUEST_STATE_REASON[previousRequest.status])}
                        </span>
                      </span>
                    ) : (
                      <div className="row-actions">
                        <button
                          className="button button-small button-secondary"
                          type="button"
                          disabled={busyId === topic.id}
                          onClick={() => setRequestTarget(topic)}
                        >
                          {busyId === topic.id
                            ? t("tfe.student.requesting")
                            : t("tfe.student.request")}
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </ResourceTable>
        ) : null}
        {topicTotal > 0 ? (
          <Pagination
            total={topicTotal}
            limit={25}
            offset={offset}
            onChange={setOffset}
          />
        ) : null}
      </section>
      {abstractTopic ? (
        <DrawerBoundary>
          <AbstractDrawer
            topic={abstractTopic}
            onClose={() => setAbstractTopic(null)}
          />
        </DrawerBoundary>
      ) : null}
      {requestTarget ? (
        <ConfirmDialog
          title={t("tfe.student.confirmRequestTitle", {
            title: requestTarget.title,
          })}
          description={t("tfe.student.confirmRequestBody")}
          confirmLabel={t("tfe.student.request")}
          tone="primary"
          busy={busyId === requestTarget.id}
          onCancel={() => setRequestTarget(null)}
          onConfirm={() => {
            void requestTopic(requestTarget).finally(() =>
              setRequestTarget(null),
            );
          }}
        />
      ) : null}
    </div>
  );
}
